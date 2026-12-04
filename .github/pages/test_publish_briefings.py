"""Regression checks for the handoff validation and exact-commit approval gate."""

import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SPEC = importlib.util.spec_from_file_location(
    "publish_briefings", Path(__file__).with_name("publish-briefings.py"),
)
publisher = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(publisher)


class BriefingHandoffTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.repo = Path(self.directory.name)
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.test")
        (self.repo / "docs").mkdir()
        self.write("docs/briefings.md", "History\n")
        self.write("docs/topic.md", "Initial\n")
        self.write("docs/index.json", '{"documents":[]}\n')
        self.base = self.commit("base")
        self.patcher = patch.object(publisher, "git", self.git)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def git(self, *args, cwd=None, binary=False):
        return subprocess.check_output(("git", *args), cwd=cwd or self.repo, text=not binary)

    def write(self, path, text):
        (self.repo / path).write_text(text, encoding="utf-8")

    def commit(self, title):
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", title)
        return self.git("rev-parse", "HEAD").strip()

    def draft(self):
        self.write("docs/briefings.md", "History\nNew publication\n")
        self.write("docs/topic.md", "Published draft\n")
        return self.commit("draft")

    def test_rejects_non_document_change_before_import(self):
        (self.repo / ".github").mkdir()
        self.write(".github/input.yml", "unexpected\n")
        head = self.commit("non-document change")
        with self.assertRaisesRegex(ValueError, "Disallowed briefing change"):
            publisher.changed_docs(self.base, head)

    def test_rejects_symbolic_link_even_with_markdown_name(self):
        (self.repo / "docs/alias.md").symlink_to("topic.md")
        head = self.commit("symbolic link")
        self.assertEqual(["docs/alias.md"], publisher.changed_docs(self.base, head))
        with self.assertRaisesRegex(ValueError, "Only ordinary"):
            publisher.blob(head, "docs/alias.md")

    def test_apply_and_skip_identical_batches(self):
        head = self.draft()
        paths = publisher.changed_docs(self.base, head)
        self.git("checkout", "--quiet", "--detach", self.base)
        with publisher.worktree(self.base) as candidate:
            self.assertCountEqual(paths, publisher.apply_docs(candidate, self.base, head, paths))
            self.assertEqual("Published draft\n", (candidate / "docs/topic.md").read_text())
        with publisher.worktree(head) as candidate:
            self.assertEqual([], publisher.apply_docs(candidate, head, head, paths))

    def test_rejects_concurrent_edit(self):
        head = self.draft()
        self.git("checkout", "--quiet", "--detach", self.base)
        self.write("docs/topic.md", "A different main edit\n")
        current = self.commit("main edit")
        with publisher.worktree(current) as candidate:
            with self.assertRaisesRegex(ValueError, "changed on main"):
                publisher.apply_docs(candidate, current, head, publisher.changed_docs(self.base, head))

    def test_requires_landing_history(self):
        self.write("docs/topic.md", "Published draft\n")
        head = self.commit("draft without history")
        self.git("checkout", "--quiet", "--detach", self.base)
        with publisher.worktree(self.base) as candidate:
            with self.assertRaisesRegex(ValueError, "docs/briefings.md"):
                publisher.apply_docs(candidate, self.base, head, publisher.changed_docs(self.base, head))

    def test_body_only_change_can_keep_identical_index(self):
        head = self.draft()
        self.assertNotIn("docs/index.json", publisher.changed_docs(self.base, head))
        self.git("checkout", "--quiet", "--detach", self.base)
        with patch.object(publisher, "validate") as validate:
            changed, index = publisher.check_candidate(self.base, head)
        self.assertCountEqual(["docs/topic.md", "docs/briefings.md"], changed)
        self.assertEqual({"documents": []}, index)
        validate.assert_called_once()


class ApprovalTest(unittest.TestCase):
    def test_only_owner_approval_for_exact_current_commit_counts(self):
        head = "a" * 40
        approval = {"user": {"login": "owner"}, "commit_id": head, "state": "APPROVED"}
        other_user = {**approval, "user": {"login": "contributor"}}
        dismissed = {**approval, "state": "DISMISSED"}
        self.assertTrue(publisher.owner_approved([approval], "OWNER", head))
        self.assertFalse(publisher.owner_approved([other_user], "owner", head))
        self.assertFalse(publisher.owner_approved([approval], "owner", "b" * 40))
        self.assertFalse(publisher.owner_approved([approval, dismissed], "owner", head))


if __name__ == "__main__":
    unittest.main()

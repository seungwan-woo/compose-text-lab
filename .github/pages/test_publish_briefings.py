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

    def test_consumed_inbox_stays_consumed_after_later_main_edit(self):
        head = self.draft()
        changes = publisher.changed_docs(self.base, head)
        self.git("checkout", "--quiet", "--detach", self.base)
        self.git("checkout", head, "--", *changes)
        self.commit("squash publication")
        self.write("docs/topic.md", "Later canonical research\n")
        current = self.commit("later edit")
        self.assertEqual(self.base, self.git("merge-base", current, head).strip())
        with publisher.worktree(current) as candidate:
            self.assertEqual([], publisher.apply_docs(candidate, current, head, changes))
            self.assertEqual("Later canonical research\n", (candidate / "docs/topic.md").read_text())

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


class IssueInboxTest(unittest.TestCase):
    repository = "owner/project"
    commit = "a" * 40

    def issue(self, **extra):
        return {
            "number": 23, "title": "[Briefing inbox] Diagrams", "body": "Provided notes",
            "state": "open", "user": {"login": "author"},
            **extra,
        }

    def metadata(self, title=None):
        issue = self.issue()
        if title is not None:
            issue["title"] = title
        return publisher.issue_metadata(self.repository, issue)

    def test_discovery_filters_prs_and_never_returns_issue_bodies(self):
        samples = [
            self.issue(),
            self.issue(number=24, body=None),
            self.issue(number=25, pull_request={}),
            self.issue(number=26, title="Unrelated request"),
        ]
        with patch.object(publisher, "api_pages", return_value=samples):
            entries = publisher.discover_inbox(self.repository)
        self.assertEqual([23, 24], [entry["number"] for entry in entries])
        self.assertTrue(entries[0]["source_text_present"])
        self.assertFalse(entries[1]["source_text_present"])
        self.assertNotIn("body", entries[0])
        self.assertEqual("author", entries[0]["author"])
        self.assertTrue(publisher.DIGEST.fullmatch(entries[0]["source_sha256"]))
        self.assertIsNone(entries[1]["source_sha256"])

    def test_pagination_accepts_adjacent_json_arrays(self):
        with patch.object(publisher, "run", return_value='[{"number":23}][{"number":24}]'):
            self.assertEqual([{"number": 23}, {"number": 24}], publisher.api_pages("ignored"))

    def test_issue_summary_escapes_untrusted_active_markdown(self):
        hostile = "</code>\n<img src=https://example.test> ::warning::"
        with patch.object(publisher, "discover_inbox", return_value=[self.metadata(hostile)]), \
                patch.object(publisher, "summary") as summary:
            publisher.report_issue_inbox(self.repository)
        rendered = summary.call_args.args[0]
        self.assertIn("&lt;img", rendered)
        self.assertNotIn("<img", rendered)
        self.assertNotIn("\n", rendered)

    def publication(self, **extra):
        return {
            "number": 23, "status": "published", "guides": ["oem"],
            "source_sha256": self.metadata()["source_sha256"],
            **extra,
        }

    def test_closure_requires_live_mapping_and_source_recheck(self):
        index = {"documents": [{"id": "oem", "url": "guide/oem.html"}]}
        with patch.object(publisher, "api") as api, \
                patch.object(publisher, "verified_issue_publication") as verify:
            api.side_effect = [self.issue(), self.issue(), self.issue(state="closed")]
            publisher.close_inbox_issue(self.repository, 23, self.commit, self.publication(), index)
        verify.assert_called_once_with(self.repository, self.commit, index, ["oem"])
        self.assertEqual(
            ("repos/owner/project/issues/23", "-X", "PATCH", "-f", "state=closed", "-f", "state_reason=completed"),
            api.call_args.args,
        )

    def test_closure_refuses_missing_original(self):
        with patch.object(publisher, "api") as api:
            with self.assertRaisesRegex(ValueError, "published"):
                publisher.close_inbox_issue(
                    self.repository, 23, self.commit, self.publication(status="missing-original"), {},
                )
        api.assert_not_called()

    def test_closure_refuses_changed_body_after_live_verification(self):
        with patch.object(publisher, "api", side_effect=[self.issue(), self.issue(body="Edited text")]) as api, \
                patch.object(publisher, "verified_issue_publication"):
            with self.assertRaisesRegex(ValueError, "body differs"):
                publisher.close_inbox_issue(self.repository, 23, self.commit, self.publication(), {})
        self.assertEqual(2, api.call_count)

    def test_closure_refuses_unverified_pages(self):
        with patch.object(publisher, "api", return_value=self.issue()) as api, \
                patch.object(publisher, "verified_issue_publication", side_effect=ValueError("Pages stale")):
            with self.assertRaisesRegex(ValueError, "Pages stale"):
                publisher.close_inbox_issue(self.repository, 23, self.commit, self.publication(), {})
        self.assertEqual(1, api.call_count)


if __name__ == "__main__":
    unittest.main()

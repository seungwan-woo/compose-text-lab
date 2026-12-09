import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("context.py")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


class ContextTest(unittest.TestCase):
    def test_refresh_pins_source_and_preserves_local_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            upstream = Path(tmp) / "upstream"
            clone = Path(tmp) / "clone"
            upstream.mkdir()
            git(upstream, "init", "--quiet", "--initial-branch=main")
            git(upstream, "config", "user.name", "Test")
            git(upstream, "config", "user.email", "test@example.com")
            (upstream / "docs").mkdir()
            (upstream / "docs/index.json").write_text(json.dumps({"documents": [
                {"id": "text-autosize", "title": "Text AutoSize", "category": "fontscale",
                 "keywords": ["TextAutoSize"], "source": "docs/text-autosize.md"},
            ]}))
            topic = upstream / "docs/text-autosize.md"
            topic.write_text("Version one\n")
            git(upstream, "add", "docs")
            git(upstream, "commit", "--quiet", "-m", "initial")
            subprocess.run(["git", "clone", "--quiet", str(upstream), str(clone)], check=True)

            def context(*args):
                output = subprocess.check_output(
                    [sys.executable, str(SCRIPT), "--repo", str(clone), *args], text=True,
                )
                return json.loads(output)

            local = clone / "docs/text-autosize.md"
            local.write_text("Uncommitted local notes\n")
            old_head = git(clone, "rev-parse", "HEAD")
            topic.write_text("Version two\n")
            git(upstream, "commit", "--quiet", "-am", "update upstream")
            result = context("--query", "TextAutoSize")
            new_head = git(upstream, "rev-parse", "HEAD")
            self.assertEqual(new_head, result["commit"])
            self.assertEqual("fresh", result["freshness"])
            self.assertEqual("text-autosize", result["matches"][0]["id"])
            self.assertEqual("Version two\n", context("--commit", new_head, "--id", "text-autosize")["markdown"])
            self.assertEqual(old_head, git(clone, "rev-parse", "HEAD"))
            self.assertEqual("Uncommitted local notes\n", local.read_text())

            git(clone, "remote", "set-url", "origin", str(upstream / "missing"))
            cached = context("--query", "TextAutoSize")
            self.assertEqual("cached", cached["freshness"])
            self.assertEqual(new_head, cached["commit"])


if __name__ == "__main__":
    unittest.main()

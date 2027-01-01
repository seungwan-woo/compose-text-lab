"""Close reviewed, unchanged inbox issues. Leave supplements for human review."""
from importlib import import_module
import json
import os
import subprocess

pub = import_module("publish-briefings")


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    sha = pub.git("rev-parse", "HEAD").strip()
    records = json.loads(pub.blob(sha, pub.ISSUE_REGISTRY))["issues"]
    by_number = {r["number"]: r for r in records}
    if len(records) != len(by_number):
        raise ValueError("Duplicate registry records")
    index = json.loads(pub.blob(sha, pub.INDEX))
    failed = []
    for issue in pub.discover_inbox(repo):
        number = issue["number"]
        record = by_number.get(number, {})
        status = record.get("status", "unregistered")
        if status != "published":
            pub.summary(f"Hold #{number}: {status}")
            continue
        if issue["source_sha256"] != record.get("source_sha256"):
            pub.summary(f"Hold #{number}: changed body")
            continue
        if pub.api_pages(f"repos/{repo}/issues/{number}/comments?per_page=100"):
            pub.summary(f"Hold #{number}: review comments manually")
            continue
        try:
            pub.close_inbox_issue(repo, number, sha, record, index, automatic=True)
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            pub.summary(f"Check #{number}: {type(exc).__name__}")
            failed.append(number)
    if failed:
        raise RuntimeError(f"Inspect closure or comment delivery: {failed}")


if __name__ == "__main__":
    main()

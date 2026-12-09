"""Search one pinned compose-text-lab documentation snapshot."""

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

REMOTE_REF = "refs/remotes/origin/main"
SHA = re.compile(r"[0-9a-f]{40}")
TERM = re.compile(r"[^\W_]+", re.UNICODE)


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True,
        encoding="utf-8", timeout=30,
    )


def commit_at(repo, ref):
    result = git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}")
    return result.stdout.strip() if result.returncode == 0 else None


def snapshot(repo, pinned=None):
    if pinned:
        commit = commit_at(repo, pinned)
        if commit != pinned:
            raise ValueError("Pinned commit is not available in this clone.")
        return commit, "pinned"
    try:
        refreshed = git(repo, "fetch", "--no-tags", "origin", f"+refs/heads/main:{REMOTE_REF}")
        status = "fresh" if refreshed.returncode == 0 else "cached"
    except subprocess.TimeoutExpired:
        status = "cached"
    commit = commit_at(repo, REMOTE_REF)
    if not commit:
        raise ValueError("No origin/main snapshot. Clone or fetch the repository first.")
    return commit, status


def read(repo, commit, path):
    result = git(repo, "show", f"{commit}:{path}")
    if result.returncode:
        raise ValueError(f"{path} is unavailable at {commit}.")
    return result.stdout


def terms(value):
    return TERM.findall(unicodedata.normalize("NFKC", value).casefold())


def rank(docs, query):
    wanted = set(terms(query))

    def score(doc):
        metadata = " ".join([doc["id"], doc["title"], doc["category"], *doc.get("keywords", [])])
        fields = set(terms(metadata))
        summary = set(terms(doc.get("summary", "")))
        return 3 * len(wanted & fields) + len(wanted & summary)

    return sorted(((score(doc), doc) for doc in docs),
                  key=lambda match: (-match[0], match[1]["id"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--query", help="API names, title words, keywords or category")
    mode.add_argument("--id", help="canonical document ID")
    parser.add_argument("--commit", help="reuse a previously reported full commit SHA")
    args = parser.parse_args()
    if args.commit and not SHA.fullmatch(args.commit):
        parser.error("--commit must be a full SHA")
    try:
        commit, freshness = snapshot(args.repo, args.commit)
        docs = json.loads(read(args.repo, commit, "docs/index.json"))["documents"]
        output = {"commit": commit, "freshness": freshness}
        if args.id is not None:
            doc = next((doc for doc in docs if doc["id"] == args.id), None)
            if not doc or not re.fullmatch(r"docs/[a-z0-9-]+\.md", doc["source"]):
                raise ValueError(f"Unknown document ID: {args.id}")
            output.update(document=doc, markdown=read(args.repo, commit, doc["source"]))
        else:
            output["matches"] = [doc for score, doc in rank(docs, args.query) if score][:8]
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

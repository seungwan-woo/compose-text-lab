"""Stage reviewed Markdown and verify publication from the trusted main branch."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[2]
DRAFT_REF = "refs/heads/briefing/inbox"
DRAFT_LOCAL = "refs/remotes/origin/briefing/inbox"
HISTORY = "docs/briefings.md"
INDEX = "docs/index.json"
ISSUE_REGISTRY = "docs/issue-inbox.json"
ISSUE_PREFIX = "[Briefing inbox] "
DOC = re.compile(r"docs/[a-z0-9]+(?:-[a-z0-9]+)*\.md")
STAGE = re.compile(r"codex/briefing-[a-f0-9]{12}-[a-f0-9]{12}")
SHA = re.compile(r"[a-f0-9]{40}")
DIGEST = re.compile(r"[a-f0-9]{64}")
NUMBER = re.compile(r"[1-9][0-9]*")
GUIDE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
REPOSITORY = re.compile(r"[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+")


def run(*args, cwd=ROOT, binary=False):
    return subprocess.check_output(args, cwd=cwd, text=not binary, timeout=120)


def git(*args, cwd=ROOT, binary=False):
    return run("git", *args, cwd=cwd, binary=binary)


def api(endpoint, *args):
    return json.loads(run("gh", "api", endpoint, *args))


def api_pages(endpoint):
    raw = run("gh", "api", endpoint, "--paginate").strip()
    decoder = json.JSONDecoder()
    entries = []
    while raw:
        page, length = decoder.raw_decode(raw)
        if not isinstance(page, list):
            raise ValueError("Expected a paginated GitHub list")
        entries.extend(page)
        raw = raw[length:].lstrip()
    return entries


def summary(line):
    print(line, flush=True)
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a", encoding="utf-8") as stream:
            stream.write(f"- {line}\n")


def issue_metadata(repository, issue):
    body = issue.get("body") or ""
    source_text_present = bool(body.strip())
    return {
        "number": issue["number"],
        "title": issue["title"],
        "author": (issue.get("user") or {}).get("login"),
        "url": f"https://github.com/{repository}/issues/{issue['number']}",
        "source_text_present": source_text_present,
        "source_sha256": hashlib.sha256(body.encode()).hexdigest() if source_text_present else None,
    }


def discover_inbox(repository):
    entries = [
        issue_metadata(repository, issue)
        for issue in api_pages(f"repos/{repository}/issues?state=open&per_page=100")
        if "pull_request" not in issue and issue["title"].startswith(ISSUE_PREFIX)
    ]
    return sorted(entries, key=lambda entry: entry["number"])


def escaped_metadata(value):
    return escape("".join(character for character in str(value) if character.isprintable())[:200])


def report_issue_inbox(repository):
    entries = discover_inbox(repository)
    summary(f"{len(entries)} open Issue inbox entries. Issue bodies remain source material for editorial review.")
    for entry in entries:
        title = escaped_metadata(entry["title"])
        author = escaped_metadata(entry["author"] or "unknown author")
        present = "issue body supplied" if entry["source_text_present"] else "no issue body"
        summary(f"[#{entry['number']}]({entry['url']}) <code>{title}</code> by <code>{author}</code> ({present}).")


def changed_docs(base, head, allow_index=False):
    parts = git("diff", "--no-renames", "--name-status", "-z", base, head).rstrip("\0").split("\0")
    if parts == [""]:
        return []
    paths = []
    for status, path in zip(parts[::2], parts[1::2], strict=True):
        if status not in {"A", "M"} or not (DOC.fullmatch(path) or (allow_index and path == INDEX)):
            raise ValueError(f"Disallowed briefing change: {status} {path!r}")
        paths.append(path)
    return paths


def blob(commit, path):
    entry = git("ls-tree", commit, "--", path).strip()
    if not entry:
        return None
    mode, kind, _ = entry.split("\t", 1)[0].split()
    if mode != "100644" or kind != "blob":
        raise ValueError(f"Only ordinary Markdown files may be handed off: {path}")
    contents = git("show", f"{commit}:{path}", binary=True)
    if len(contents) > 128 * 1024:
        raise ValueError(f"Briefing file exceeds 128 KiB: {path}")
    contents.decode("utf-8")
    return contents


@contextmanager
def worktree(base):
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "candidate"
        git("worktree", "add", "--detach", path, base)
        try:
            yield path
        finally:
            git("worktree", "remove", "--force", path)


def apply_docs(working_tree, base, head, changes):
    ancestor = git("merge-base", base, head).strip()
    updated = {}
    for path in changes:
        before = blob(ancestor, path)
        current = blob(base, path)
        draft = blob(head, path)
        if draft is None:
            raise ValueError(f"Missing draft: {path}")
        if draft == current:
            continue
        if before != current:
            # A squash merge records the content without making the inbox commit
            # an ancestor. Later editorial updates must not reopen that batch.
            if HISTORY in changes and any(
                not git("diff", "--name-only", revision, head, "--", *changes).strip()
                for revision in git("log", "--first-parent", "--format=%H",
                                    f"{ancestor}..{base}", "--", HISTORY).splitlines()
            ):
                return []
            raise ValueError(f"{path} changed on main; rebase and reconcile the briefing handoff")
        updated[path] = draft
    if updated and (HISTORY not in updated or len(updated) < 2):
        raise ValueError(f"Include {HISTORY} and at least one technical guide for every new batch")
    for path, draft in updated.items():
        (working_tree / path).write_bytes(draft)
    return list(updated)


def validate(working_tree):
    with tempfile.TemporaryDirectory() as output:
        run(sys.executable, str(working_tree / ".github/pages/portal.py"),
            "--output", output, "--write-index", cwd=working_tree)


def owner_approved(reviews, owner, head):
    decisions = [
        review for review in reviews if review.get("user") and
        review["user"]["login"].casefold() == owner.casefold() and
        review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}
    ]
    return bool(decisions and decisions[-1]["state"] == "APPROVED" and decisions[-1]["commit_id"] == head)


def latest_main():
    git("fetch", "origin", "+refs/heads/main:refs/remotes/origin/main")
    return git("rev-parse", "origin/main").strip()


def pending_pr(repository):
    matches = [
        pr for pr in api_pages(f"repos/{repository}/pulls?state=open&base=main&per_page=100")
        if pr["head"]["repo"] and pr["head"]["repo"]["full_name"] == repository
        and STAGE.fullmatch(pr["head"]["ref"])
    ]
    if len(matches) > 1:
        raise ValueError("Multiple pending briefing PRs found; close superseded PRs before publishing")
    return matches[0] if matches else None


def prepare(repository, base):
    lookup = git("ls-remote", "origin", DRAFT_REF).strip()
    if not lookup:
        summary("No briefing/inbox branch. No new handoff to publish.")
        return

    git("fetch", "origin", f"+{DRAFT_REF}:{DRAFT_LOCAL}")
    inbox = git("rev-parse", DRAFT_LOCAL).strip()
    ancestor = git("merge-base", base, inbox).strip()
    changes = changed_docs(ancestor, inbox)
    with worktree(base) as candidate:
        updated = apply_docs(candidate, base, inbox, changes)
        if not updated:
            summary(f"No unpublished briefing content in inbox {inbox}.")
            return
        validate(candidate)
        git("add", "--", *updated, INDEX, cwd=candidate)
        tree = git("write-tree", cwd=candidate).strip()
        branch = f"codex/briefing-{tree[:12]}-{base[:12]}"
        remote = git("ls-remote", "origin", f"refs/heads/{branch}").strip()
        if remote:
            git("fetch", "origin", f"refs/heads/{branch}")
            if git("show", "-s", "--format=%T %P", "FETCH_HEAD").strip() != f"{tree} {base}":
                raise ValueError(f"Existing publication branch has unexpected content: {branch}")
        else:
            git("-c", "user.name=github-actions[bot]", "-c",
                "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                "commit", "-m", "Publish reviewed Android text briefing updates",
                "-m", f"Briefing inbox: {inbox}", cwd=candidate)
            git("push", "origin", f"HEAD:refs/heads/{branch}", cwd=candidate)

    body = f"공개 원고 인계 커밋 `{inbox}`에서 작성한 문서 전용 PR입니다.\n\n"
    body += "변경 문서를 검토한 후 이 PR의 현재 커밋을 승인하면 다음 발행 실행에서 검증과 병합을 진행합니다.\n\n"
    body += "\n".join(f"- `{path}`" for path in updated)
    try:
        pr = api(f"repos/{repository}/pulls", "-X", "POST", "-f", f"head={branch}",
                 "-f", "base=main", "-f", "title=Publish Android Text Engineering briefings", "-f", f"body={body}")
    except subprocess.CalledProcessError:
        summary(f"GitHub rejected PR creation. Validated branch remains available at `{branch}`.")
        summary(f"Create its PR through https://github.com/{repository}/compare/main...{branch}?expand=1")
        raise
    summary(f"Validated briefing PR awaiting owner approval: {pr['html_url']}")


def fetch_pr_head(repository, pr):
    if (not pr["head"]["repo"] or pr["head"]["repo"]["full_name"] != repository or
            pr["base"]["ref"] != "main" or not STAGE.fullmatch(pr["head"]["ref"]) or pr["draft"]):
        raise ValueError("Only an open, non-draft, same-repository briefing publication PR is supported")
    head = pr["head"]["sha"]
    if not SHA.fullmatch(head):
        raise ValueError("Invalid PR head")
    git("fetch", "origin", f"refs/heads/{pr['head']['ref']}")
    if git("rev-parse", "FETCH_HEAD").strip() != head:
        raise ValueError("PR head changed; obtain approval for the new commit")
    return head


def check_candidate(base, head):
    ancestor = git("merge-base", base, head).strip()
    paths = changed_docs(ancestor, head, allow_index=True)
    with worktree(base) as candidate:
        updated = apply_docs(candidate, base, head, [path for path in paths if path != INDEX])
        if not updated:
            raise ValueError("No unpublished briefing content in the PR")
        validate(candidate)
        index = (candidate / INDEX).read_bytes()
        if index != blob(head, INDEX):
            raise ValueError("PR index differs from trusted validation on current main; restage the PR")
    return updated, json.loads(index)


def response(url, sha):
    request = Request(f"{url}?revision={sha}", headers={"Cache-Control": "no-cache", "User-Agent": "compose-text-lab-publication"})
    with urlopen(request, timeout=15) as stream:
        return stream.read()


def pages_url(repository):
    owner, project = repository.split("/")
    return (os.getenv("PUBLISHED_PAGES_URL") or f"https://{owner}.github.io/{project}/").rstrip("/")


def verified_issue_publication(repository, commit, index, guides):
    base = pages_url(repository)
    routes = {item["id"]: item["url"] for item in index["documents"]}
    if any(routes.get(guide) != f"guide/{guide}.html" for guide in guides):
        raise ValueError("The reviewed issue mapping names a guide absent from the trusted index")
    run(sys.executable, str(ROOT / ".github/pages/verify-publication.py"), base, commit,
        "--attempts", "1")
    if json.loads(response(f"{base}/index.json", commit)) != index:
        raise ValueError("Published index differs from the trusted issue mapping")
    for guide in guides:
        summary(f"Verified mapped guide: {base}/{routes[guide]}")


def close_inbox_issue(repository, number, publication, record, index, *, automatic=False):
    if record.get("status") != "published":
        raise ValueError("Issue must have a published disposition in the reviewed registry")
    checksum = record.get("source_sha256")
    guides = record.get("guides")
    if (not isinstance(guides, list) or not guides or
            any(not isinstance(guide, str) or not GUIDE.fullmatch(guide) for guide in guides) or
            len(guides) != len(set(guides)) or not isinstance(checksum, str) or not DIGEST.fullmatch(checksum)):
        raise ValueError("Issue closure requires reviewed guides and the exact source body digest")
    endpoint = f"repos/{repository}/issues/{number}"

    def check_issue():
        issue = api(endpoint)
        if ("pull_request" in issue or issue.get("number") != number or issue["state"] != "open" or
                not issue["title"].startswith(ISSUE_PREFIX)):
            raise ValueError("Issue must be an open briefing inbox Issue")
        if issue_metadata(repository, issue)["source_sha256"] != checksum:
            raise ValueError("Issue body differs from the reviewed source digest")

    check_issue()
    verified_issue_publication(repository, publication, index, guides)
    check_issue()
    if automatic:
        if latest_main() != publication:
            raise ValueError("Main moved during verification")
        if api_pages(endpoint + "/comments?per_page=100"):
            raise ValueError("Follow-up comments require manual review")
        check_issue()
    closed = api(endpoint, "-X", "PATCH", "-f", "state=closed", "-f", "state_reason=completed")
    if closed.get("state") != "closed" or issue_metadata(repository, closed)["source_sha256"] != checksum:
        raise ValueError("Issue closure did not return the expected reviewed source; inspect the Issue")
    if automatic:
        links = "\n".join(f"- {pages_url(repository)}/guide/{guide}.html" for guide in guides)
        api(endpoint + "/comments", "-f", f"body=원고 해시와 Pages 배포 커밋 `{publication}`을 확인해 마감했습니다.\n\n{links}")
    summary(f"Closed reviewed Issue #{number} after verifying Pages revision `{publication}`.")


def verify_pages(repository, commit, changed, index):
    base = pages_url(repository)
    changed_guides = [doc for doc in index["documents"] if doc["source"] in changed]
    started = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    run("gh", "workflow", "run", "pages.yml", "--repo", repository, "--ref", "main")
    summary("Dispatched the Knowledge portal Pages workflow after merge.")
    deadline = time.monotonic() + 900
    last_issue = "waiting for Pages"
    while time.monotonic() < deadline:
        try:
            manifest = json.loads(response(f"{base}/publication.json", commit))
            if manifest["source_commit"] == commit:
                published_index = json.loads(response(f"{base}/index.json", commit))
                if published_index != index:
                    raise ValueError("Deployed index does not match the approved publication")
                for doc in changed_guides:
                    html = response(f"{base}/{doc['url']}", commit).decode("utf-8")
                    if f"/blob/{commit}/{doc['source']}" not in html:
                        raise ValueError(f"Deployed article still references another revision: {doc['url']}")
                summary(f"Verified public Pages revision `{commit}`: {base}/")
                for doc in changed_guides:
                    summary(f"{base}/{doc['url']}")
                return
            last_issue = f"Pages currently serves {manifest.get('source_commit')}"
        except (URLError, ValueError, KeyError) as exc:
            last_issue = str(exc)
        runs = api(f"repos/{repository}/actions/workflows/pages.yml/runs?branch=main&event=workflow_dispatch&per_page=10")["workflow_runs"]
        for item in runs:
            if (item["head_sha"] == commit and item["created_at"] >= started and
                    item["status"] == "completed" and item["conclusion"] not in {"success", "cancelled"}):
                raise ValueError(f"Pages workflow failed: {item['html_url']}")
        time.sleep(15)
    raise ValueError(f"Timed out checking Pages revision {commit}: {last_issue}")


def publish(repository, base, pr, explicit):
    head = fetch_pr_head(repository, pr)
    number = pr["number"]
    if not explicit:
        reviews = api_pages(f"repos/{repository}/pulls/{number}/reviews?per_page=100")
        if not owner_approved(reviews, repository.split("/")[0], head):
            summary(f"Awaiting repository owner approval for {pr['html_url']} at `{head}`.")
            return

    updated, index = check_candidate(base, head)
    if latest_main() != base:
        raise ValueError("main moved during validation; retry on its current revision")
    merged = api(f"repos/{repository}/pulls/{number}/merge", "-X", "PUT", "-f", f"sha={head}",
                 "-f", "merge_method=squash")
    if not merged.get("merged") or not SHA.fullmatch(merged.get("sha", "")):
        raise ValueError(f"GitHub did not merge {pr['html_url']}: {merged.get('message')}")
    commit = merged["sha"]
    summary(f"Merged reviewed briefing PR {pr['html_url']} at `{commit}`.")
    verify_pages(repository, commit, updated, index)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list-inbox", action="store_true", help="list Issue metadata without publishing")
    parser.add_argument("--repository", help="owner/repository for local read-only discovery")
    args = parser.parse_args()
    if args.repository and not args.list_inbox:
        parser.error("--repository is only allowed with --list-inbox")
    repository = args.repository or os.getenv("GITHUB_REPOSITORY")
    if args.list_inbox and repository is None:
        repository = run("gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner").strip()
    if repository is None or not REPOSITORY.fullmatch(repository):
        raise ValueError("A valid GitHub owner/repository is required")
    if args.list_inbox:
        print(json.dumps(discover_inbox(repository), ensure_ascii=False, indent=2))
        return

    base = latest_main()
    if os.getenv("GITHUB_REF") != "refs/heads/main" or git("rev-parse", "HEAD").strip() != base:
        raise ValueError("Publisher must run from current trusted main")
    is_owner_dispatch = (os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch" and
                         os.getenv("GITHUB_ACTOR", "").casefold() == repository.split("/")[0].casefold())
    close_issue = os.getenv("BRIEFING_CLOSE_ISSUE", "")
    publication = os.getenv("BRIEFING_PUBLICATION_SHA", "")
    number = os.getenv("BRIEFING_PR", "")
    head = os.getenv("BRIEFING_HEAD", "")
    if close_issue or publication:
        if number or head or not is_owner_dispatch or not NUMBER.fullmatch(close_issue) or publication != base:
            raise ValueError("Issue closure requires owner dispatch with an Issue number and exact current main SHA")
        raw_registry = blob(base, ISSUE_REGISTRY)
        if raw_registry is None:
            raise ValueError("No reviewed Issue registry on main")
        issue_number = int(close_issue)
        records = [record for record in json.loads(raw_registry)["issues"]
                   if type(record["number"]) is int and record["number"] == issue_number]
        if len(records) != 1:
            raise ValueError(f"Expected exactly one reviewed record for Issue #{issue_number}")
        close_inbox_issue(repository, issue_number, base, records[0], json.loads(blob(base, INDEX)))
        return

    report_issue_inbox(repository)
    if number or head:
        if not is_owner_dispatch or not NUMBER.fullmatch(number) or not SHA.fullmatch(head):
            raise ValueError("Explicit publication requires owner dispatch with the exact PR number and head SHA")
        pr = api(f"repos/{repository}/pulls/{number}")
        if pr["head"]["sha"] != head:
            raise ValueError("Dispatch head must match the PR head")
        if pr["state"] == "open":
            publish(repository, base, pr, explicit=True)
        elif (pr.get("merged") and pr["merge_commit_sha"] == base and pr["head"]["repo"] and
              pr["head"]["repo"]["full_name"] == repository and pr["base"]["ref"] == "main" and
              STAGE.fullmatch(pr["head"]["ref"])):
            paths = changed_docs(f"{base}^", base, allow_index=True)
            summary(f"Retrying Pages for already merged PR {pr['html_url']}.")
            verify_pages(repository, base, paths, json.loads(blob(base, INDEX)))
        else:
            raise ValueError("PR is closed or its merged commit is no longer the current main revision")
    elif pr := pending_pr(repository):
        publish(repository, base, pr, explicit=False)
    else:
        prepare(repository, base)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.SubprocessError, OSError) as error:
        raise SystemExit(str(error)) from error

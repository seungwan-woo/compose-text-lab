"""Stage reviewed Markdown and verify publication from the trusted main branch."""

from contextlib import contextmanager
from datetime import datetime, timezone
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
DOC = re.compile(r"docs/[a-z0-9]+(?:-[a-z0-9]+)*\.md")
STAGE = re.compile(r"codex/briefing-[a-f0-9]{12}-[a-f0-9]{12}")
SHA = re.compile(r"[a-f0-9]{40}")


def run(*args, cwd=ROOT, binary=False):
    return subprocess.check_output(args, cwd=cwd, text=not binary, timeout=120)


def git(*args, cwd=ROOT, binary=False):
    return run("git", *args, cwd=cwd, binary=binary)


def api(endpoint, *args):
    return json.loads(run("gh", "api", endpoint, *args))


def summary(line):
    print(line, flush=True)
    if path := os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a", encoding="utf-8") as stream:
            stream.write(f"- {line}\n")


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
    updated = []
    for path in changes:
        before = blob(ancestor, path)
        current = blob(base, path)
        draft = blob(head, path)
        if draft is None:
            raise ValueError(f"Missing draft: {path}")
        if draft == current:
            continue
        if before != current:
            raise ValueError(f"{path} changed on main; rebase and reconcile the briefing handoff")
        (working_tree / path).write_bytes(draft)
        updated.append(path)
    if updated and (HISTORY not in updated or len(updated) < 2):
        raise ValueError(f"Include {HISTORY} and at least one technical guide for every new batch")
    return updated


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
    batches = api(f"repos/{repository}/pulls?state=open&base=main&per_page=100", "--paginate", "--slurp")
    matches = [
        pr for pr in (item for batch in batches for item in batch)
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


def verify_pages(repository, commit, changed, index):
    owner, project = repository.split("/")
    base = (os.getenv("PUBLISHED_PAGES_URL") or f"https://{owner}.github.io/{project}/").rstrip("/")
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
        batches = api(f"repos/{repository}/pulls/{number}/reviews?per_page=100", "--paginate", "--slurp")
        if not owner_approved([item for batch in batches for item in batch], repository.split("/")[0], head):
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
    repository = os.environ["GITHUB_REPOSITORY"]
    base = latest_main()
    if os.getenv("GITHUB_REF") != "refs/heads/main" or git("rev-parse", "HEAD").strip() != base:
        raise ValueError("Publisher must run from current trusted main")
    number = os.getenv("BRIEFING_PR", "")
    head = os.getenv("BRIEFING_HEAD", "")
    if number or head:
        if (os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch" or
                os.getenv("GITHUB_ACTOR", "").casefold() != repository.split("/")[0].casefold() or
                not re.fullmatch(r"[1-9][0-9]*", number) or not SHA.fullmatch(head)):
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

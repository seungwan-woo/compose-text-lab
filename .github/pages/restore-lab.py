"""Restore a verified Android gallery alongside the knowledge portal."""

import argparse
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.request import urlopen
from zipfile import is_zipfile


ASSET = re.compile(r"(?:screenshots/[a-z0-9-]+\.png|[a-z0-9-]+\.json)")
RUN_ID = re.compile(r"[1-9][0-9]*")
COMMIT = re.compile(r"[0-9a-f]{40}")
PORTAL_LINK_ID = 'id="knowledge-portal-link"'


class Gallery(HTMLParser):
    def __init__(self, index: str):
        super().__init__()
        self.links: set[str] = set()
        self.feed(index)

    def handle_starttag(self, tag, attrs):
        attr = {"a": "href", "img": "src"}.get(tag)
        for key, value in attrs:
            if key == attr and value:
                self.links.add(value)

    @property
    def assets(self) -> set[str]:
        return {link for link in self.links if ASSET.fullmatch(link)}


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_url(url: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(url, timeout=20) as response, path.open("wb") as output:
        shutil.copyfileobj(response, output)


def finish_snapshot(path: Path, repository_url: str) -> dict:
    gallery = Gallery((path / "index.html").read_text(encoding="utf-8"))
    run_ids = {
        url.removeprefix(f"{repository_url}/actions/runs/")
        for url in gallery.links if url.startswith(f"{repository_url}/actions/runs/")
    }
    commits = {
        url.removeprefix(f"{repository_url}/commit/")
        for url in gallery.links if url.startswith(f"{repository_url}/commit/")
    }
    run_ids = {run_id for run_id in run_ids if RUN_ID.fullmatch(run_id)}
    commits = {commit for commit in commits if COMMIT.fullmatch(commit)}
    if len(run_ids) != 1 or len(commits) != 1:
        raise ValueError("Android gallery must identify exactly one verified run and commit")
    if not any(link.startswith("screenshots/") for link in gallery.assets):
        raise ValueError("Android gallery is missing local captures")
    files = {"index.html", "runtime.txt"} | gallery.assets
    if not (path / "runtime.txt").read_text(encoding="utf-8").strip():
        raise ValueError("Android emulator runtime information is missing")
    for asset in gallery.assets:
        asset_path = path / asset
        if asset.endswith(".png"):
            with asset_path.open("rb") as file:
                if file.read(8) != b"\x89PNG\r\n\x1a\n":
                    raise ValueError(f"Invalid Android screenshot: {asset}")
        else:
            json.loads(asset_path.read_text(encoding="utf-8"))
    apk = path / "app-debug.apk"
    if apk.is_file():
        if not is_zipfile(apk):
            raise ValueError("Android APK is not a valid ZIP archive")
        files.add(apk.name)

    run_id = run_ids.pop()
    return {
        "run_id": int(run_id),
        "commit": commits.pop(),
        "run_url": f"{repository_url}/actions/runs/{run_id}",
        "files": {name: digest(path / name) for name in sorted(files)},
    }


def from_actions(repository: str, repository_url: str, path: Path) -> dict:
    runs = json.loads(subprocess.check_output([
        "gh", "api",
        f"repos/{repository}/actions/workflows/android.yml/runs?branch=main&status=success&per_page=1",
    ], text=True, timeout=30))["workflow_runs"]
    if not runs:
        raise ValueError("No successful Android run on main")
    run = runs[0]
    run_id = str(run["id"])
    commit = run["head_sha"]
    if not RUN_ID.fullmatch(run_id) or not COMMIT.fullmatch(commit):
        raise ValueError("Invalid Android run provenance")
    subprocess.run([
        "gh", "run", "download", run_id, "--repo", repository,
        "--name", "android-results-page", "--dir", str(path),
    ], check=True, timeout=90)
    with tempfile.TemporaryDirectory() as apk_dir:
        subprocess.run([
            "gh", "run", "download", run_id, "--repo", repository,
            "--name", f"compose-text-lab-debug-{commit}", "--dir", apk_dir,
        ], check=True, timeout=90)
        shutil.copyfile(Path(apk_dir) / "app-debug.apk", path / "app-debug.apk")

    metadata = finish_snapshot(path, repository_url)
    if metadata["commit"] != commit or metadata["run_id"] != run["id"]:
        raise ValueError("Android artifacts do not identify their producing workflow run")
    return metadata


def from_published(pages_url: str, repository_url: str, path: Path) -> dict:
    base = f"{pages_url.rstrip('/')}/lab/"
    with urlopen(f"{base}manifest.json", timeout=20) as response:
        published = json.load(response)
    files = published["files"]
    for asset in files:
        if asset not in {"index.html", "runtime.txt", "app-debug.apk"} and not ASSET.fullmatch(asset):
            raise ValueError(f"Invalid published Android asset name: {asset!r}")
        read_url(f"{base}{asset}", path / asset)
        if digest(path / asset) != files[asset]:
            raise ValueError(f"Published Android asset checksum mismatch: {asset}")
    metadata = finish_snapshot(path, repository_url)
    if metadata != published:
        raise ValueError("Published Android snapshot and its manifest disagree")
    return metadata


def from_legacy(pages_url: str, repository_url: str, path: Path) -> dict:
    # The original gallery was deployed at the site root, before snapshot manifests.
    base = f"{pages_url.rstrip('/')}/"
    read_url(f"{base}index.html", path / "index.html")
    gallery = Gallery((path / "index.html").read_text(encoding="utf-8"))
    if not any(link.startswith("screenshots/") for link in gallery.assets):
        raise ValueError("Legacy Android gallery was not found")
    for name in sorted(gallery.assets | {"runtime.txt"}):
        read_url(f"{base}{name}", path / name)
    return finish_snapshot(path, repository_url)


def add_portal_link(path: Path, metadata: dict) -> None:
    index = path / "index.html"
    html = index.read_text(encoding="utf-8")
    if PORTAL_LINK_ID not in html:
        html, replacements = re.subn(
            r"<main\b[^>]*>",
            lambda match: f'{match.group()}\n  <a {PORTAL_LINK_ID} href="../">기술 문서 포털</a>',
            html,
            count=1,
        )
        if replacements != 1:
            raise ValueError("Android gallery is missing its main landmark")
        index.write_text(html, encoding="utf-8")
        metadata["files"]["index.html"] = digest(index)


def restore(output: Path, repository: str, server: str, pages_url: str) -> None:
    repository_url = f"{server}/{repository}"
    output.mkdir(parents=True, exist_ok=True)
    sources = [
        ("Android Actions artifacts", lambda path: from_actions(repository, repository_url, path)),
        ("published Android snapshot", lambda path: from_published(pages_url, repository_url, path)),
        ("legacy published Android gallery", lambda path: from_legacy(pages_url, repository_url, path)),
    ]
    errors = []
    for label, source in sources:
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory)
            try:
                metadata = source(candidate)
                add_portal_link(candidate, metadata)
            except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
                errors.append(f"{label}: {exc}")
                continue

            lab = output / "lab"
            lab.mkdir()
            for name in metadata["files"]:
                path = lab / name
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(candidate / name, path)
                # Keep stable URLs for captures and JSON shared before the portal.
                if name == "runtime.txt" or ASSET.fullmatch(name):
                    previous_url = output / name
                    previous_url.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, previous_url)
            manifest = lab / "manifest.json"
            manifest.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
            print(f"Restored Android run {metadata['run_id']} from {label}")
            return
    raise SystemExit("No verified Android snapshot could be restored.\n" + "\n".join(errors))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="site output without a lab directory")
    args = parser.parse_args()
    repository = os.environ["GITHUB_REPOSITORY"]
    owner, name = repository.split("/")
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    pages_url = os.environ.get("PUBLISHED_PAGES_URL") or f"https://{owner}.github.io/{name}/"
    restore(args.output, repository, server, pages_url)


if __name__ == "__main__":
    main()

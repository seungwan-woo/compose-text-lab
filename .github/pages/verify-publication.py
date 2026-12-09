"""Verify the deployed portal commit, guide links and Android download."""

import argparse
import hashlib
import json
import re
import sys
from time import sleep, time_ns
from urllib.request import Request, urlopen


def verify(base: str, commit: str) -> int:
    def read(path, *, limit=None):
        request = Request(f"{base.rstrip('/')}/{path}?verify={time_ns()}",
                          headers={"Cache-Control": "no-cache"})
        with urlopen(request, timeout=10) as response:
            return response.read() if limit is None else response.read(limit)

    release = json.loads(read("publication.json"))
    if release.get("source_commit") != commit:
        raise ValueError(f"Pages serves {release.get('source_commit')}, expected {commit}")
    index = read("index.json")
    if hashlib.sha256(index).hexdigest() != release.get("index_sha256"):
        raise ValueError("Live document index does not match the release")
    docs = json.loads(index)["documents"]
    if not docs:
        raise ValueError("Published document index is empty")
    for doc in docs:
        page = doc["url"]
        if not re.fullmatch(r"guide/[a-z0-9-]+\.html", page):
            raise ValueError(f"Invalid guide route {page}")
        if f"/blob/{commit}/".encode() not in read(page):
            raise ValueError(f"Guide does not link to its published commit: {page}")
    for path, digest in release.get("visuals", {}).items():
        if not re.fullmatch(r"visuals/issue-[0-9]+(?:-[a-z0-9]+)*\.(mmd|drawio|svg|png)", path):
            raise ValueError(f"Invalid visual asset route {path}")
        if hashlib.sha256(read(path)).hexdigest() != digest:
            raise ValueError(f"Published visual asset does not match: {path}")
    manifest = json.loads(read("lab/manifest.json"))
    for path in ("index.html", "app-debug.apk"):
        if path not in manifest["files"]:
            raise ValueError(f"Android snapshot does not contain {path}")
    if read("lab/app-debug.apk", limit=4) != b"PK\x03\x04":
        raise ValueError("Published APK is not a ZIP file")
    return len(docs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("commit")
    parser.add_argument("--attempts", type=int, default=18)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.commit):
        parser.error("commit must be a full SHA")
    if args.attempts < 1:
        parser.error("attempts must be positive")
    for i in range(args.attempts):
        try:
            count = verify(args.url, args.commit)
        except (OSError, ValueError, KeyError) as exc:
            print(f"Verification attempt {i + 1} failed: {exc}", file=sys.stderr)
            if i + 1 == args.attempts:
                sys.exit(1)
            sleep(5)
        else:
            print(f"Verified {count} guides and Android APK at {args.url} ({args.commit})")
            return


if __name__ == "__main__":
    main()

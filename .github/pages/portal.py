"""Publish searchable Korean guides from their Markdown sources."""

import argparse
from collections import Counter
from datetime import date
import hashlib
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
from urllib.parse import quote, unquote, urlsplit
from xml.etree import ElementTree

from markdown_it import MarkdownIt
import yaml

ROOT = Path(__file__).resolve().parents[2]
CATEGORIES = {
    "rendering": "텍스트 렌더링", "measurement": "측정과 기준선",
    "typography": "Typography", "font": "글꼴", "fontscale": "FontScale",
    "rich-text": "Rich Text", "input": "입력", "ime": "IME",
    "selection": "선택", "toolbar": "선택 툴바", "accessibility": "접근성",
    "unicode": "Unicode · ICU", "line-breaking": "줄바꿈 · BiDi",
    "autofill": "Autofill", "effects": "텍스트 효과", "performance": "성능",
    "adaptive-ui": "반응형 UI", "oem": "OEM 호환성", "migration": "마이그레이션",
    "debugging": "디버깅", "validation": "검증 이력", "briefings": "발행 이력",
}
STATUS = {
    "source": "공식 소스", "build": "빌드", "emulator": "에뮬레이터",
    "device": "실기기", "samsung_device": "Samsung · One UI",
}
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
REPO = os.getenv("GITHUB_REPOSITORY", "seungwan-woo/compose-text-lab")
REF = os.getenv("PORTAL_SOURCE_REF", os.getenv("GITHUB_SHA", "main"))
SOURCE = f"https://github.com/{REPO}/blob/{REF}/"
MARKDOWN = MarkdownIt("commonmark", {"html": False}).enable("table")


def fail(path, message):
    raise ValueError(f"{path.relative_to(ROOT)}: {message}")


def articles():
    entries = []
    for path in sorted((ROOT / "docs").glob("*.md")):
        chunks = path.read_text(encoding="utf-8").split("\n---\n", 1)
        if len(chunks) != 2 or not chunks[0].startswith("---\n"):
            fail(path, "YAML front matter required")
        meta = yaml.safe_load(chunks[0][4:])
        if not isinstance(meta, dict):
            fail(path, "front matter must be a mapping")
        for field in ("id", "title", "category", "language"):
            if not isinstance(meta.get(field), str) or not meta[field].strip():
                fail(path, f"missing {field}")
        if not SLUG.fullmatch(meta["id"]) or meta["category"] not in CATEGORIES or meta["language"] != "ko":
            fail(path, "invalid id, category, or language")
        for field in ("created", "last_verified"):
            if meta.get(field) is not None:
                meta[field] = str(meta[field])
                try:
                    date.fromisoformat(meta[field])
                except ValueError:
                    fail(path, f"{field} must use YYYY-MM-DD")
        for field in ("keywords", "related"):
            meta.setdefault(field, [])
            if not isinstance(meta[field], list) or not all(isinstance(item, str) and item.strip() for item in meta[field]):
                fail(path, f"{field} must be a list of nonempty strings")
            if len(meta[field]) != len(set(meta[field])):
                fail(path, f"duplicate {field}")
        flags = meta.get("verification")
        if not isinstance(flags, dict) or not set(flags) <= STATUS.keys() or any(type(v) is not bool for v in flags.values()):
            fail(path, "verification requires known boolean flags")
        entries.append((path, {**meta, "source": f"docs/{path.name}", "url": f"guide/{meta['id']}.html"}, chunks[1]))
    counts = Counter(meta["id"] for _, meta, _ in entries)
    for path, meta, _ in entries:
        if counts[meta["id"]] != 1:
            fail(path, f"duplicate id {meta['id']}")
        if meta["id"] in meta["related"] or any(related not in counts for related in meta["related"]):
            fail(path, "related must reference other published ids")
    if not entries:
        raise ValueError("No public Markdown articles found")
    return entries


def slug(text):
    return re.sub(r"[^\w -]", "", text.lower()).replace(" ", "-")


def visit(tokens, path, paths, headings):
    for n, token in enumerate(tokens):
        if token.type == "heading_open":
            base = slug(tokens[n + 1].content)
            index = headings[base]
            headings[base] += 1
            anchor = f"{base}-{index}" if index else base
            token.attrSet("id", anchor)
        attribute = {"link_open": "href", "image": "src"}.get(token.type)
        if attribute:
            url = token.attrGet(attribute)
            parts = urlsplit(url)
            if not parts.scheme and not parts.netloc and parts.path:
                target = (path.parent / unquote(parts.path)).resolve()
                if not target.is_relative_to(ROOT) or not target.exists():
                    fail(path, f"broken repository link {url}")
                to = "../" + paths[target] if target in paths else SOURCE + quote(target.relative_to(ROOT).as_posix())
                token.attrSet(attribute, to + ("?" + parts.query if parts.query else "") + ("#" + parts.fragment if parts.fragment else ""))
        if token.children:
            visit(token.children, path, paths, headings)


def render_fence(tokens, idx, options, env):
    token = tokens[idx]
    code = escape(token.content)
    lang = token.info.split()[0] if token.info.strip() else ""
    if lang == "mermaid":
        return f'<div class="diagram"><pre class="mermaid">{code}</pre></div>\n'
    if lang == "briefing-labs":
        return Path(__file__).with_name("briefing-labs.html").read_text(encoding="utf-8")
    if lang == "issue-22-labs":
        return Path(__file__).with_name("issue-22-labs.html").read_text(encoding="utf-8")
    if lang == "phone-offset-demo":
        return """<section class="offset-demo" data-offset>
<h3>전화번호의 커서 위치</h3>
<label>숫자 <input inputmode="numeric" maxlength="11" value="01012345678"></label>
<label>원문 오프셋 <input type="range" min="0" max="11" value="7"></label>
<output aria-live="polite"></output></section>"""
    lang_class = f' class="language-{escape(lang)}"' if lang else ""
    return f'<div class="code"><button type="button" data-copy>코드 복사</button><pre><code{lang_class}>{code}</code></pre></div>\n'


MARKDOWN.renderer.rules["fence"] = render_fence


def shell(title, body, articles_nav, prefix="", search=""):
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<title>{escape(title)} · Android Text Engineering</title>
<link rel="stylesheet" href="{prefix}portal.css">
<script type="module" src="{prefix}portal.js"></script>
<script type="module" src="{prefix}briefing-labs.js"></script></head><body>
<a class="skip" href="#main">본문으로 건너뛰기</a>
<header class="top"><a class="brand" href="{prefix}index.html"><span class="mark" aria-hidden="true">Aa</span> Android Text Engineering</a>
<form method="get" action="{prefix}index.html" role="search"><input type="search" name="q" placeholder="API, 클래스, 주제 검색" aria-label="문서 검색" value="{escape(search)}"><button type="submit" aria-label="검색">검색</button></form>
<a class="repo" href="https://github.com/{REPO}">GitHub ↗</a></header>
<div class="layout"><nav class="sidebar" aria-label="포털 메뉴">{articles_nav}</nav>
<main id="main" tabindex="-1">{body}</main></div></body></html>"""


def link(meta, prefix="", current=None):
    active = ' aria-current="page"' if meta["id"] == current else ""
    return f'<a href="{prefix}{meta["url"]}"{active}>{escape(meta["title"])}</a>'


def navigation(entries, lab, prefix="", current=None):
    output = [f'<a class="nav-home" href="{prefix}index.html">기술 가이드</a>']
    for category, label in CATEGORIES.items():
        group = [meta for _, meta, _ in entries if meta["category"] == category]
        if group:
            output.append(f'<section><h2>{label}</h2>' + "".join(link(meta, prefix, current) for meta in group) + "</section>")
    if lab:
        output.append(f'<section><h2>Text Lab</h2><a href="{prefix}lab/index.html">실험 결과와 스크린샷</a>')
        if (lab / "app-debug.apk").is_file():
            output.append(f'<a download href="{prefix}lab/app-debug.apk">디버그 APK</a>')
        output.append("</section>")
    return "".join(output)


def verified_labels(meta):
    flags = meta["verification"]
    return "".join(f'<span class="tag">{label}</span>' for field, label in STATUS.items() if flags.get(field)) or '<span class="tag">개념 · 제안</span>'


class PageLinks(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, _tag, attrs):
        fields = dict(attrs)
        if fields.get("id"):
            self.ids.add(fields["id"])
        self.links.extend(value for name, value in attrs if name in ("href", "src") and value)


def check_links(output, entries):
    for source in [output / "index.html", *(output / meta["url"] for _, meta, _ in entries)]:
        for link_url in PageLinks(source).links:
            parts = urlsplit(link_url)
            if parts.scheme or parts.netloc:
                continue
            target = (source.parent / unquote(parts.path)).resolve() if parts.path else source.resolve()
            if not target.is_relative_to(output.resolve()) or not target.is_file():
                raise ValueError(f"{source.name}: broken site link {link_url}")
            if parts.fragment and target.suffix == ".html" and unquote(parts.fragment) not in PageLinks(target).ids:
                raise ValueError(f"{source.name}: broken site anchor {link_url}")


VISUAL_NAME = re.compile(r"issue-[1-9][0-9]*(?:-[a-z0-9]+)*\.(mmd|drawio|svg|png)")


def validate_visual(name, content):
    if len(content) > 3 * 1024 * 1024:
        raise ValueError(f"Visual too large: {name}")
    if name.endswith(".png"):
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Invalid PNG: {name}")
    elif name.endswith((".drawio", ".svg")):
        if re.search(br"<!DOCTYPE|<!ENTITY|<\?xml-stylesheet", content, re.I):
            raise ValueError(f"Unsafe XML declarations: {name}")
        tree = ElementTree.fromstring(content)
        if name.endswith(".svg"):
            if tree.tag != "{http://www.w3.org/2000/svg}svg":
                raise ValueError(f"Invalid SVG: {name}")
            for node in tree.iter():
                tag = node.tag.rsplit("}", 1)[-1].lower()
                if tag in {"script", "foreignobject", "iframe", "style", "animate", "set", "image"} or tag.startswith("animate"):
                    raise ValueError(f"Active SVG node {tag}: {name}")
                for key, value in node.attrib.items():
                    attr = key.rsplit("}", 1)[-1].lower()
                    if attr == "base" or attr.startswith("on") or (attr in {"href", "src"} and not value.startswith("#")):
                        raise ValueError(f"External or active SVG attribute: {name}")
                    if "\\" in value or re.search(r"url\s*\(", value, re.I) and not re.fullmatch(r"url\(#[\w.-]+\)", value):
                        raise ValueError(f"Unsafe SVG reference: {name}")
        elif tree.tag != "mxfile" or not list(tree.iter("mxCell")):
            raise ValueError(f"Expected editable Draw.io XML: {name}")
    else:
        content.decode("utf-8")


def publish_visuals(output):
    files = {}
    for source in sorted((ROOT / "docs/visuals").glob("*")):
        if source.is_symlink() or not source.is_file() or not VISUAL_NAME.fullmatch(source.name):
            raise ValueError(f"Unapproved visual asset: {source.name}")
        data = source.read_bytes()
        validate_visual(source.name, data)
        route = f"visuals/{source.name}"
        target = output / route
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
        files[source] = route
    return files


def build(output, entries):
    output.mkdir(parents=True, exist_ok=True)
    (output / "guide").mkdir(exist_ok=True)
    for name in ("portal.css", "portal.js", "briefing-labs.js", "issue-22-labs.js"):
        (output / name).write_bytes(Path(__file__).with_name(name).read_bytes())
    for source_name, target in (
        ("app/src/main/res/font/lab_roboto_variable.ttf", "briefing-roboto.ttf"),
        ("app/src/main/assets/licenses/roboto-OFL.txt", "briefing-roboto-OFL.txt"),
    ):
        (output / target).write_bytes((ROOT / source_name).read_bytes())
    lab = output / "lab" if (output / "lab/index.html").is_file() else None
    visuals = publish_visuals(output)
    paths = {**visuals, **{path: meta["url"] for path, meta, _ in entries}}
    by_id = {meta["id"]: meta for _, meta, _ in entries}
    for path, meta, markdown in entries:
        tokens = MARKDOWN.parse(markdown)
        visit(tokens, path, paths, Counter())
        # Move the Markdown title into the page header once.
        if tokens and tokens[0].tag == "h1":
            tokens = tokens[3:]
        content = MARKDOWN.renderer.render(tokens, MARKDOWN.options, {})
        related = "".join(f"<li>{link(by_id[item], '../')}</li>" for item in meta["related"])
        if related:
            related = f'<nav class="related" aria-label="관련 문서"><h2>관련 문서</h2><ul>{related}</ul></nav>'
        last = meta.get("last_verified")
        proof = f" · 마지막 검증 {escape(last)}" if last else ""
        article = (f'<article class="prose"><p class="eyebrow">{CATEGORIES[meta["category"]]}</p>'
                   f'<h1>{escape(meta["title"])}</h1><div class="tags">{verified_labels(meta)}</div>'
                   f'<p class="article-meta"><a href="{SOURCE}{meta["source"]}">Markdown 원본 ↗</a>{proof}</p>'
                   f'{content}{related}</article>')
        (output / meta["url"]).write_text(shell(meta["title"], article, navigation(entries, lab, "../", meta["id"]), "../"), encoding="utf-8")

    manifest = json.loads((lab / "manifest.json").read_text()) if lab and (lab / "manifest.json").is_file() else {}
    lab_links = ""
    if lab:
        lab_links = '<a class="primary" href="lab/index.html">실험 결과 보기 <span aria-hidden="true">↗</span></a>'
        if (lab / "app-debug.apk").is_file():
            lab_links += '<a class="secondary" download href="lab/app-debug.apk">APK 다운로드</a>'
        if manifest.get("commit"):
            lab_links += f'<small>Android 검증 커밋 <code>{escape(manifest["commit"][:7])}</code></small>'
    cards = []
    for _, meta, markdown in sorted(entries, key=lambda entry: entry[1].get("last_verified") or "", reverse=True):
        summary = meta.get("summary", "")
        if not summary:
            summary = next((line.strip() for line in markdown.splitlines() if line.strip() and not line.startswith(("#", "|", "`", "-"))), "")
        url = meta["url"]
        query = escape(" ".join([meta["title"], CATEGORIES[meta["category"]], *meta["keywords"], markdown]))
        terms = " · ".join(meta["keywords"][:4])
        cards.append(f'<article class="card" data-search="{query}"><p class="eyebrow">{CATEGORIES[meta["category"]]}</p>'
                     f'<h3><a href="{url}">{escape(meta["title"])} <span aria-hidden="true">↗</span></a></h3>'
                     f'<p>{escape(summary[:160])}</p><p class="terms">{escape(terms)}</p>'
                     f'<div class="tags">{verified_labels(meta)}</div></article>')
    body = f"""<section class="hero"><p class="eyebrow">Compose · Android View · OEM</p>
<h1>Android Text<br>Engineering</h1><p>렌더링부터 입력, 선택, OEM 호환성까지. 두 툴킷의 API와 실제 검증 결과를 함께 살펴보세요.</p>
<div class="actions">{lab_links}</div></section>
<section aria-labelledby="guides" class="guides"><div class="section-title"><h2 id="guides">기술 문서</h2>
<p id="search-status" aria-live="polite"></p></div><div class="cards">{"".join(cards)}</div></section>"""
    (output / "index.html").write_text(shell("기술 가이드", body, navigation(entries, lab)), encoding="utf-8")
    check_links(output, entries)
    return {route: hashlib.sha256((output / route).read_bytes()).hexdigest() for route in visuals.values()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--write-index", action="store_true", help="refresh docs/index.json")
    args = parser.parse_args()
    entries = articles()
    index = json.dumps({"schema_version": 1, "documents": [meta for _, meta, _ in entries]}, ensure_ascii=False, indent=2) + "\n"
    path = ROOT / "docs/index.json"
    if args.write_index:
        path.write_text(index, encoding="utf-8")
    elif not path.is_file() or path.read_text(encoding="utf-8") != index:
        raise ValueError("Refresh docs/index.json with portal.py --write-index")
    visuals = build(args.output, entries)
    (args.output / "index.json").write_text(index, encoding="utf-8")
    publication = {
        "schema_version": 1,
        "source_commit": REF,
        "index_sha256": hashlib.sha256(index.encode("utf-8")).hexdigest(),
        "visuals": visuals,
    }
    (args.output / "publication.json").write_text(json.dumps(publication) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

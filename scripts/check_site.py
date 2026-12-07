"""Quality gate for pull requests and CI deployments.

Checks:
  1. Valid JSON & schema for contributors/authors.json, contributors/github.json, content/manifest.json
  2. Every chapter in chapters/*/ (excluding _*) has required metadata, unique id/num, valid authorId
  3. All local images, covers, avatars, and relative links exist on disk
  4. Rendered HTML has balanced $$ math blocks and non-empty headings
  5. Zero leaked tokens/secrets in tracked files
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERRORS: list[str] = []


def err(msg: str) -> None:
    ERRORS.append(msg)
    print(f"[FAIL] {msg}")


def check_local_path(rel: str, context: str) -> None:
    if not rel or rel.startswith(("http://", "https://", "#", "mailto:")):
        return
    clean = rel.split("?", 1)[0].split("#", 1)[0]
    if not (ROOT / clean).exists():
        err(f"Missing local asset {clean!r} referenced in {context}")


def main() -> int:
    # 1. Contributors
    authors_path = ROOT / "contributors" / "authors.json"
    gh_path = ROOT / "contributors" / "github.json"
    if not authors_path.exists():
        err("contributors/authors.json is missing")
        return 1
    authors = json.loads(authors_path.read_text(encoding="utf-8"))
    author_ids = set()
    for a in authors:
        for req in ("id", "name", "role", "affiliation", "avatar"):
            if not a.get(req):
                err(f"contributors/authors.json entry missing {req!r}: {a}")
        author_ids.add(a.get("id"))
        check_local_path(a.get("avatar", ""), f"authors.json:{a.get('id')}")

    if gh_path.exists():
        gh_data = json.loads(gh_path.read_text(encoding="utf-8"))
        for c in gh_data.get("contributors", []):
            if c.get("avatar"):
                check_local_path(c["avatar"], f"github.json:{c.get('login')}")

    # 2. Manifest & Chapter Sources
    manifest = json.loads((ROOT / "content" / "manifest.json").read_text(encoding="utf-8"))
    seen_ids, seen_nums = set(), set()
    for ch in manifest.get("chapters", []):
        cid = ch.get("id", "")
        num = ch.get("num", "")
        if cid in seen_ids:
            err(f"Duplicate chapter id: {cid}")
        if num in seen_nums:
            err(f"Duplicate chapter num: {num}")
        seen_ids.add(cid)
        seen_nums.add(num)

        for req in ("id", "num", "part", "title", "author", "cover", "galleryUrl", "file"):
            if not ch.get(req):
                err(f"Chapter {cid} missing required field {req!r}")
        if ch.get("authorId") and ch["authorId"] not in author_ids:
            err(f"Chapter {cid} authorId={ch['authorId']!r} not found in contributors/authors.json")

        check_local_path(ch.get("cover", ""), f"manifest:{cid}:cover")
        check_local_path(ch.get("file", ""), f"manifest:{cid}:file")

        # Validate rendered HTML
        html_path = ROOT / ch["file"]
        if html_path.exists():
            txt = html_path.read_text(encoding="utf-8")
            for src in re.findall(r'<img[^>]+src="([^"]+)"', txt):
                check_local_path(src, f"{ch['file']} img")
            for href in re.findall(r'<a[^>]+href="([^"]+)"', txt):
                check_local_path(href, f"{ch['file']} href")
            if txt.count("$$") % 2 != 0:
                err(f"Unbalanced $$ display math delimiter in {ch['file']}")
            if not ch.get("headings"):
                err(f"No headings extracted for {cid}")

    # 3. Search index sanity
    search = json.loads((ROOT / "content" / "search-index.json").read_text(encoding="utf-8"))
    if len(search) < len(manifest.get("chapters", [])):
        err("search-index.json appears incomplete")

    # 4. Brand & core static assets
    for core in (
        "index.html",
        "app.py",
        "Dockerfile",
        "requirements.txt",
        "assets/style.css",
        "assets/app.js",
        ".agents/skills/tashan-cookbook-contribute/SKILL.md",
        "assets/brand/tashan-logo.png",
        "assets/brand/tashan-mark.png",
        "assets/fonts/NotoSerifSC-Regular.woff2",
        "assets/fonts/NotoSerifSC-SemiBold.woff2",
        "assets/fonts/Newsreader-Regular.woff2",
        "assets/fonts/Newsreader-SemiBold.woff2",
        "assets/fonts/Newsreader-Italic.woff2",
        "assets/katex/katex.min.css",
        "assets/katex/katex.min.js",
        "assets/katex/auto-render.min.js",
    ):
        check_local_path(core, "core assets")

    # 5. Secret leak guard
    secret_re = re.compile(r"ms-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|ghp_[A-Za-z0-9]{30,}")
    for p in ROOT.rglob("*"):
        if ".git" in p.parts or "katex" in p.parts or ".data" in p.parts or ".venv" in p.parts or ".pytest_cache" in p.parts:
            continue
        if p.is_file() and p.suffix in (".html", ".js", ".css", ".json", ".py", ".md", ".yml", ".yaml"):
            content = p.read_text(encoding="utf-8", errors="ignore")
            if secret_re.search(content):
                err(f"Potential credential/token found in {p.relative_to(ROOT)}")

    if ERRORS:
        print(f"\nSite verification FAILED with {len(ERRORS)} error(s).")
        return 1
    print(
        f"[PASS] Verified {len(manifest['chapters'])} chapters, "
        f"{len(authors)} authors, {len(search)} search entries, 0 broken assets, 0 secret leaks."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Build Tashan Agent4S Cookbook from self-contained chapters/*/ folders.

Zero hard-coded external paths — runs identically on Windows, macOS, Linux, and GitHub Actions.

Reads:
  - chapters/<slug>/meta.json + (content.md | notebook.ipynb | source.txt)
    (directories starting with '_' such as chapters/_template/ are skipped)
  - contributors/authors.json & contributors/github.json

Writes:
  - content/rendered/<chapter-id>.html
  - chapters/02-harbor-eval/content.md (GitHub-readable Markdown mirror)
  - content/manifest.json
  - content/search-index.json
  - Updates content-hash ?v=<hash> in index.html & BUILD_VER in assets/app.js
"""
from __future__ import annotations

import ast
import base64
import hashlib
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHAPTERS_DIR = ROOT / "chapters"
CONTRIB_DIR = ROOT / "contributors"
CONTENT_DIR = ROOT / "content"
RENDERED_DIR = CONTENT_DIR / "rendered"

GITHUB_REPO = "TashanGKD/tashan-agent4s-cookbook"
GITHUB_BRANCH = "main"
GITHUB_URL = f"https://github.com/{GITHUB_REPO}"
MODELSCOPE_ORG_URL = "https://modelscope.cn/organization/Tashanworld"
STUDIO_URL = "https://www.modelscope.cn/studios/Tashanworld/tashan-agent4s-cookbook"


def escape_attr(text: str) -> str:
    return html.escape(text, quote=True)


def resolve_site_rel(raw_path: str, chapter_dir: Path) -> str:
    """Resolve a chapter-relative or repo-relative asset path to a repo-root URL path."""
    s = raw_path.strip()
    if not s or s.startswith(("http://", "https://", "#", "mailto:")):
        return s
    # Already repo-root relative?
    if (ROOT / s.lstrip("./")).exists():
        return s.lstrip("./").replace("\\", "/")
    # Resolve relative to chapter_dir
    resolved = (chapter_dir / s).resolve()
    try:
        return resolved.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return s.replace("\\", "/")


def render_inline(text: str, chapter_dir: Path | None = None) -> str:
    """Convert inline Markdown to HTML while keeping inline $...$ math and `code` intact."""
    tokens: list[str] = []

    def stash(rendered: str) -> str:
        idx = len(tokens)
        tokens.append(rendered)
        return f"\x00TOK{idx}\x00"

    def repl_code(m: re.Match) -> str:
        return stash(f"<code>{html.escape(m.group(1))}</code>")

    text = re.sub(r"`([^`\n]+)`", repl_code, text)

    def repl_math(m: re.Match) -> str:
        return stash(f'<span class="math-inline">${html.escape(m.group(1))}$</span>')

    text = re.sub(r"(?<!\\)\$(?!\$)([^$\n]+?)(?<!\\)\$", repl_math, text)

    def repl_img(m: re.Match) -> str:
        alt, src = m.group(1), m.group(2)
        if chapter_dir is not None:
            src = resolve_site_rel(src, chapter_dir)
        return stash(f'<img src="{escape_attr(src)}" alt="{escape_attr(alt)}" loading="lazy" />')

    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl_img, text)

    def repl_link(m: re.Match) -> str:
        label_raw, url = m.group(1), m.group(2)
        if chapter_dir is not None and not url.startswith(("http://", "https://", "#", "mailto:")):
            url = resolve_site_rel(url, chapter_dir)
        label_html = html.escape(label_raw)
        label_html = re.sub(r"\*\*([^*]+?)\*\*", r"<strong>\1</strong>", label_html)
        label_html = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<em>\1</em>", label_html)
        ext = (
            ' target="_blank" rel="noopener noreferrer"'
            if url.startswith(("http://", "https://", "media/", "chapters/"))
            else ""
        )
        return stash(f'<a href="{escape_attr(url)}"{ext}>{label_html}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, text)

    text = html.escape(text)
    text = re.sub(r"\*\*([^*]+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"~~([^~]+?)~~", r"<del>\1</del>", text)

    for _ in range(3):
        if "\x00TOK" not in text:
            break
        text = re.sub(r"\x00TOK(\d+)\x00", lambda m: tokens[int(m.group(1))], text)
    return text


def render_code_block(code_text: str, lang: str = "", label: str = "", foldable: bool = False) -> str:
    lang_clean = re.sub(r"[^a-zA-Z0-9_+-]", "", lang or "text")
    n_lines = len(code_text.splitlines())
    badge = html.escape(label or lang_clean.upper())
    inner = (
        f'<div class="code-card">'
        f'<div class="code-head">'
        f'<span class="code-lang">{badge}</span>'
        f'<div class="code-actions">'
        f'<span class="code-lines">{n_lines} 行</span>'
        f'<button type="button" class="copy-btn" data-copy>复制代码</button>'
        f"</div></div>"
        f'<pre><code class="language-{escape_attr(lang_clean)}">{html.escape(code_text)}</code></pre>'
        f"</div>"
    )
    if foldable:
        summary = html.escape(f"展开查看完整代码：{label or lang_clean}（{n_lines} 行）")
        return f'<details class="code-fold"><summary>{summary}</summary>{inner}</details>'
    return inner


def markdown_to_html(md_text: str, chapter_dir: Path) -> tuple[str, list[dict]]:
    """Convert Markdown text into clean editorial HTML and extract H2/H3 outline."""
    lines = md_text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    headings: list[dict] = []
    h_idx = 0
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if re.match(r"^-{3,}$|^\*{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        fence_m = re.match(r"^```([a-zA-Z0-9_+-]*)\s*$", stripped)
        if fence_m:
            lang = fence_m.group(1) or "text"
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append(render_code_block("\n".join(code_lines), lang=lang))
            continue

        if stripped.startswith("$$"):
            math_lines: list[str] = []
            if stripped != "$$" and stripped.endswith("$$") and len(stripped) > 4:
                math_body = stripped[2:-2].strip()
                i += 1
            else:
                if len(stripped) > 2:
                    math_lines.append(stripped[2:])
                i += 1
                while i < n and not lines[i].strip().endswith("$$"):
                    math_lines.append(lines[i])
                    i += 1
                if i < n:
                    tail = lines[i].strip()[:-2]
                    if tail:
                        math_lines.append(tail)
                    i += 1
                math_body = "\n".join(math_lines).strip()
            out.append(f'<div class="math-block">$${html.escape(math_body)}$$</div>')
            continue

        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            raw_title = hm.group(2).strip()
            h_idx += 1
            hid = f"sec-{h_idx}"
            if lvl in (2, 3):
                headings.append({"id": hid, "level": lvl, "title": re.sub(r"[`*]", "", raw_title)})
            tag = f"h{min(max(lvl, 2), 4)}"
            out.append(f'<{tag} id="{hid}">{render_inline(raw_title, chapter_dir)}</{tag}>')
            i += 1
            continue

        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", stripped)
        if im:
            alt, raw_src = im.group(1), im.group(2)
            src = resolve_site_rel(raw_src, chapter_dir)
            caption_html = ""
            j = i + 1
            while j < n and not lines[j].strip():
                j += 1
            if j < n and re.match(r"^\*(?!\*).+\*$", lines[j].strip()):
                cap_txt = lines[j].strip()[1:-1].strip()
                caption_html = f"<figcaption>{render_inline(cap_txt, chapter_dir)}</figcaption>"
                i = j + 1
            else:
                if alt:
                    caption_html = f"<figcaption>{html.escape(alt)}</figcaption>"
                i += 1
            out.append(
                f'<figure class="article-figure">'
                f'<img src="{escape_attr(src)}" alt="{escape_attr(alt)}" loading="lazy" data-zoom />'
                f"{caption_html}</figure>"
            )
            continue

        if stripped.startswith(">"):
            bq_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            bq_html, _ = markdown_to_html("\n".join(bq_lines), chapter_dir)
            cls = "callout callout-try" if "动手试试" in "\n".join(bq_lines) else "callout"
            out.append(f'<blockquote class="{cls}">{bq_html}</blockquote>')
            continue

        if "|" in stripped and i + 1 < n and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1].strip()):
            def split_row(r: str) -> list[str]:
                r = r.strip()
                if r.startswith("|"):
                    r = r[1:]
                if r.endswith("|"):
                    r = r[:-1]
                return [c.strip() for c in r.split("|")]

            hdr = split_row(lines[i])
            sep = split_row(lines[i + 1])
            aligns = []
            for s in sep:
                if s.startswith(":") and s.endswith(":"):
                    aligns.append("center")
                elif s.endswith(":"):
                    aligns.append("right")
                else:
                    aligns.append("left")
            i += 2
            rows = []
            while i < n and "|" in lines[i] and lines[i].strip():
                rows.append(split_row(lines[i]))
                i += 1
            th_html = "".join(
                f'<th style="text-align:{aligns[c] if c < len(aligns) else "left"}">{render_inline(cell, chapter_dir)}</th>'
                for c, cell in enumerate(hdr)
            )
            tr_html = []
            for row in rows:
                tds = "".join(
                    f'<td style="text-align:{aligns[c] if c < len(aligns) else "left"}">{render_inline(cell, chapter_dir)}</td>'
                    for c, cell in enumerate(row)
                )
                tr_html.append(f"<tr>{tds}</tr>")
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead>'
                f'<tbody>{"".join(tr_html)}</tbody></table></div>'
            )
            continue

        if re.match(r"^([-*]|\d+\.)\s+", line):
            m_ord = re.match(r"^(\d+)\.\s+", line)
            ordered = bool(m_ord)
            start_attr = f' start="{m_ord.group(1)}"' if (m_ord and m_ord.group(1) != "1") else ""
            tag = "ol" if ordered else "ul"
            items: list[str] = []
            while i < n and lines[i].strip():
                l_cur = lines[i]
                m_top = re.match(r"^(?:[-*]|\d+\.)\s+(.+)$", l_cur)
                if m_top:
                    item_parts = [render_inline(m_top.group(1).strip(), chapter_dir)]
                    i += 1
                    sub_items: list[str] = []
                    while i < n and lines[i].strip():
                        m_sub = re.match(r"^(\s{2,})(?:[-*]|[a-zA-Z0-9]+\.)\s+(.+)$", lines[i])
                        if m_sub:
                            sub_items.append(f"<li>{render_inline(m_sub.group(2).strip(), chapter_dir)}</li>")
                            i += 1
                        elif re.match(r"^\s{2,}\S", lines[i]) and not lines[i].strip().startswith(">"):
                            item_parts.append(render_inline(lines[i].strip(), chapter_dir))
                            i += 1
                        else:
                            break
                    if sub_items:
                        item_parts.append(f"<ul>{''.join(sub_items)}</ul>")
                    items.append(f"<li>{''.join(item_parts)}</li>")
                else:
                    break
            out.append(f"<{tag}{start_attr}>{''.join(items)}</{tag}>")
            continue

        if re.match(r"^\*表\s*\d+.+\*$", stripped):
            out.append(f'<p class="table-caption">{render_inline(stripped[1:-1], chapter_dir)}</p>')
            i += 1
            continue

        if re.match(r"^\*(?!\*).+\*$", stripped):
            out.append(f'<p class="note-italic">{render_inline(stripped[1:-1], chapter_dir)}</p>')
            i += 1
            continue

        p_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith(("#", "```", "$$", ">", "![", "---", "***"))
                or re.match(r"^([-*]|\d+\.)\s+", lines[i])
                or ("|" in nxt and i + 1 < n and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1].strip()))
            ):
                break
            p_lines.append(nxt)
            i += 1
        para = " ".join(p_lines)
        if para.startswith("**动手试试**"):
            out.append(f'<blockquote class="callout callout-try"><p>{render_inline(para, chapter_dir)}</p></blockquote>')
        else:
            out.append(f"<p>{render_inline(para, chapter_dir)}</p>")

    return "\n".join(out), headings


def build_markdown_chapter(ch_dir: Path, meta: dict) -> tuple[str, list[dict], str]:
    raw = (ch_dir / meta["sourceFile"]).read_text(encoding="utf-8")
    body_md = raw
    if meta.get("stripBeforeHeading"):
        idx = body_md.find(meta["stripBeforeHeading"])
        if idx != -1:
            body_md = body_md[idx:]
    elif meta.get("stripFirstH1"):
        body_md = re.sub(r"^#\s+.*\n+", "", body_md, count=1)

    prefix_parts: list[str] = []
    if meta.get("attributionBannerHtml"):
        prefix_parts.append(meta["attributionBannerHtml"])
    if meta.get("articleCover"):
        cov = resolve_site_rel(meta["articleCover"], ch_dir)
        prefix_parts.append(
            f'<figure class="article-figure article-cover">'
            f'<img src="{escape_attr(cov)}" alt="{escape_attr(meta["shortTitle"])}" decoding="async" data-zoom />'
            f"</figure>"
        )

    body_html, headings = markdown_to_html(body_md, ch_dir)
    full_html = "\n".join(prefix_parts + [body_html])
    plain = re.sub(r"<[^>]+>", " ", full_html)
    return full_html, headings, plain


def build_notebook_chapter(ch_dir: Path, meta: dict) -> tuple[str, list[dict], str]:
    """Native Jupyter .ipynb builder for contributors who submit notebooks directly."""
    nb = json.loads((ch_dir / meta["sourceFile"]).read_text(encoding="utf-8"))
    out_media = ch_dir / "media" / "_nb_outputs"
    html_parts: list[str] = []
    headings: list[dict] = []
    h_offset = 0
    cell_idx = 0

    if meta.get("attributionBannerHtml"):
        html_parts.append(meta["attributionBannerHtml"])

    for cell in nb.get("cells", []):
        ctype = cell.get("cell_type")
        src = "".join(cell.get("source", []))
        if not src.strip():
            continue
        if ctype == "markdown":
            part_html, part_h = markdown_to_html(src, ch_dir)
            # Re-number heading ids uniquely across cells
            for h in part_h:
                h_offset += 1
                old_id = h["id"]
                new_id = f"sec-{h_offset}"
                part_html = part_html.replace(f'id="{old_id}"', f'id="{new_id}"', 1)
                h["id"] = new_id
                headings.append(h)
            html_parts.append(part_html)
        elif ctype == "code":
            cell_idx += 1
            foldable = len(src.splitlines()) > 45
            html_parts.append(render_code_block(src.rstrip(), lang="python", label=f"In [{cell_idx}]", foldable=foldable))
            text_outs: list[str] = []
            for out_idx, out in enumerate(cell.get("outputs", []), 1):
                otype = out.get("output_type")
                if otype == "stream":
                    text_outs.append("".join(out.get("text", [])))
                elif otype in ("execute_result", "display_data"):
                    data = out.get("data", {})
                    if "image/png" in data:
                        out_media.mkdir(parents=True, exist_ok=True)
                        b64 = "".join(data["image/png"]) if isinstance(data["image/png"], list) else data["image/png"]
                        img_file = out_media / f"cell{cell_idx}_out{out_idx}.png"
                        img_file.write_bytes(base64.b64decode(b64))
                        rel = img_file.resolve().relative_to(ROOT.resolve()).as_posix()
                        html_parts.append(
                            f'<figure class="article-figure"><img src="{escape_attr(rel)}" alt="Cell {cell_idx} output" loading="lazy" data-zoom /></figure>'
                        )
                    elif "text/plain" in data:
                        text_outs.append("".join(data["text/plain"]))
            merged_txt = "\n".join(t.strip() for t in text_outs if t.strip()).strip()
            if merged_txt:
                html_parts.append(
                    f'<div class="output-card"><div class="output-head">运行输出（Out [{cell_idx}]）</div>'
                    f"<pre><code>{html.escape(merged_txt)}</code></pre></div>"
                )

    full_html = "\n".join(html_parts)
    plain = re.sub(r"<[^>]+>", " ", full_html)
    return full_html, headings, plain


def build_harbor_transcript_chapter(ch_dir: Path, meta: dict) -> tuple[str, list[dict], str]:
    """Build Chapter 2 (Harbor Eval / Rainbow Optics) + emit clean GitHub-readable content.md."""
    raw_lines = (ch_dir / meta["sourceFile"]).read_text(encoding="utf-8").splitlines()
    in_lines = [i for i, l in enumerate(raw_lines) if re.match(r"^In \[\d+\]:$", l)]
    prose_starts_1b = [68, 560, 633, 760, 932, 1170, 1287, 1354, 1455]

    math_fixes = {
        "直观演示  误差坍缩": "直观演示 $(1 - p)^n$ 误差坍缩",
        "一、从  到 Harbor 标准任务骨架": "一、从 $(1 - p)^n$ 到 Harbor 标准任务骨架",
        "出错概率只有 （准确率 99%），没有验证器时连续走  步全对的概率为 ：":
            "出错概率只有 $p = 0.01$（准确率 99%），没有验证器时连续走 $n$ 步全对的概率为 $(1 - p)^n$：",
        "算一遍  坍缩": "算一遍 $(1 - p)^n$ 坍缩",
        "偏振分辨 Fresnel 系数 、环形截面面积权重 、球带立体角归一化 ）以及 CIE 1931 色度学 sRGB 转换，同时模拟  主虹（虹）与  副虹（霓）；":
            "偏振分辨 Fresnel 系数 $R_s, R_p, T_s, T_p$、环形截面面积权重 $d(b^2)$、球带立体角归一化 $1/\\sin\\theta$）以及 CIE 1931 色度学 sRGB 转换，同时模拟 $p=1$ 主虹（虹）与 $p=2$ 副虹（霓）；",
        "钠 D 线 589.3 nm 相对折射率精度（）；":
            "钠 D 线 589.3 nm 相对折射率精度（$|n - n_{\\text{ref}}| < 3\\times 10^{-4}$）；",
        "矢量 Snell 定律与 Fresnel 能量守恒（）；":
            "矢量 Snell 定律与 Fresnel 能量守恒（$R + T = 1$，残差 $< 10^{-10}$）；",
        "单色光 Descartes 焦散角精确度（656.3 nm 红光主虹  / 副虹 ；405.0 nm 紫光主虹  / 副虹 ）；":
            "单色光 Descartes 焦散角精确度（656.3 nm 红光主虹 $\\approx 42.3^\\circ$ / 副虹 $\\approx 50.6^\\circ$；405.0 nm 紫光主虹 $\\approx 40.2^\\circ$ / 副虹 $\\approx 54.4^\\circ$）；",
        "主虹（）与副虹（$R":
            "主虹（$R > G > B$）与副虹（$R < G < B$）色序反转、亚历山大暗带（$44^\\circ\\text{–}49^\\circ$）与主虹内侧亮区（$34^\\circ\\text{–}36^\\circ$）能量比例校验。",
        "缺失真实水滴光线追踪在  产生的物理内侧亮区":
            "缺失真实水滴光线追踪在 $34^\\circ\\text{–}36^\\circ$ 产生的物理内侧亮区",
        "画成与主虹同向（）→":
            "画成与主虹同向（$R > G > B$）→",
        "（本例先实现  主虹 + 暗带）":
            "（本例先实现 $p=1$ 主虹 + 暗带）",
    }

    def fix_prose(s: str) -> str:
        for old, new in math_fixes.items():
            s = s.replace(old, new)
        return s

    cells: dict[int, tuple[str, str]] = {}
    for k, (in_i, next_p) in enumerate(zip(in_lines, prose_starts_1b), 1):
        block = raw_lines[in_i + 1 : next_p - 1]
        best = 0
        for n_l in range(len(block), 0, -1):
            last_line = block[n_l - 1].strip()
            if not last_line or (" | " in last_line and not last_line.startswith(("print", "#", '"', "'", 'f"', "f'"))):
                continue
            try:
                ast.parse("\n".join(block[:n_l]))
                best = n_l
                break
            except SyntaxError:
                continue
        cells[k] = ("\n".join(block[:best]).rstrip(), "\n".join(block[best:]).strip())

    html_parts: list[str] = []
    md_parts: list[str] = [
        f"# {meta['title']}\n",
        f"> **作者**：{meta['author']}（{meta['affiliation']}） · [魔搭灵感流在线运行]({meta['galleryUrl']})\n",
    ]
    headings: list[dict] = []
    h_idx = 0

    def add_heading(lvl: int, title: str):
        nonlocal h_idx
        h_idx += 1
        hid = f"sec-{h_idx}"
        headings.append({"id": hid, "level": lvl, "title": re.sub(r"\$[^$]+\$", "(1-p)^n", title)})
        html_parts.append(f'<h{lvl} id="{hid}">{render_inline(title, ch_dir)}</h{lvl}>')
        md_parts.append(f"{'#' * lvl} {title}\n")

    def add_prose_lines(start_1b: int, end_1b: int):
        slice_lines = [fix_prose(raw_lines[idx]) for idx in range(start_1b - 1, end_1b - 1)]
        idx = 0
        while idx < len(slice_lines):
            s = slice_lines[idx].strip()
            if not s:
                idx += 1
                continue
            if s.startswith("rainbow-optics-sim/"):
                tree = [s]
                idx += 1
                while idx < len(slice_lines) and slice_lines[idx].strip().startswith(("├", "└", "│")):
                    tree.append(slice_lines[idx].rstrip())
                    idx += 1
                tree_txt = "\n".join(tree)
                html_parts.append(render_code_block(tree_txt, lang="text", label="Harbor 标准任务目录"))
                md_parts.append(f"```text\n{tree_txt}\n```\n")
                continue
            if re.match(r"^[一二三四五六]、|^附：", s):
                add_heading(2, s)
                idx += 1
                continue
            if re.match(r"^\d+\.\d+\s+", s):
                add_heading(3, s)
                idx += 1
                continue
            if s.startswith((
                "验证直觉", "跨学科独立验证器", "四项出题自检", "自研 Harness", "轨迹（ATIF）", "评测反哺",
                "公开输入：", "核心挑战：", "五重物理硬核校验", "钠 D 线", "矢量 Snell", "单色光", "主虹（",
                "化学结构读图：", "生物单细胞", "能做出来", "做不出时", "空输出", "Mutant A", "Mutant B",
                "不止一种做法", "物理可视化核验：", "HonestPhysicsHarness：", "ShortcutHackerHarness：",
            )):
                lis = []
                md_lis = []
                while idx < len(slice_lines):
                    cur = slice_lines[idx].strip()
                    if not cur:
                        idx += 1
                        continue
                    if re.match(r"^[一二三四五六]、|^附：|^\d+\.\d+\s+|^下面|^先检查|^在本地|^rainbow-optics-sim/", cur):
                        break
                    if "：" in cur:
                        head, tail = cur.split("：", 1)
                        lis.append(f"<li><strong>{render_inline(head, ch_dir)}</strong>：{render_inline(tail, ch_dir)}</li>")
                        md_lis.append(f"- **{head}**：{tail}")
                    else:
                        lis.append(f"<li>{render_inline(cur, ch_dir)}</li>")
                        md_lis.append(f"- {cur}")
                    idx += 1
                html_parts.append(f"<ul>{''.join(lis)}</ul>")
                md_parts.append("\n".join(md_lis) + "\n")
                continue
            if s.startswith("请一步一步和我交互"):
                prompt_lines = [s]
                idx += 1
                while idx < len(slice_lines):
                    if slice_lines[idx].strip():
                        prompt_lines.append(slice_lines[idx].strip())
                    idx += 1
                p_txt = "\n".join(prompt_lines)
                html_parts.append(render_code_block(p_txt, lang="text", label="Coding Agent 交互式出题 Prompt"))
                md_parts.append(f"```text\n{p_txt}\n```\n")
                continue
            html_parts.append(f"<p>{render_inline(s, ch_dir)}</p>")
            md_parts.append(f"{s}\n")
            idx += 1

    def add_cell(k: int, cell_title: str, fold_threshold: int = 42, svgs_after: list[tuple[str, str]] | None = None):
        code_txt, out_txt = cells[k]
        foldable = len(code_txt.splitlines()) > fold_threshold
        html_parts.append(render_code_block(code_txt, lang="python", label=f"In [{k}] · {cell_title}", foldable=foldable))
        md_parts.append(f"**In [{k}] · {cell_title}**\n\n```python\n{code_txt}\n```\n")
        if out_txt:
            html_parts.append(
                f'<div class="output-card">'
                f'<div class="output-head">实测运行输出（Out [{k}]）</div>'
                f"<pre><code>{html.escape(out_txt)}</code></pre>"
                f"</div>"
            )
            md_parts.append(f"<details><summary>实测运行输出（Out [{k}]）</summary>\n\n```text\n{out_txt}\n```\n\n</details>\n")
        if svgs_after:
            for svg_path, cap in svgs_after:
                html_parts.append(
                    f'<figure class="article-figure svg-figure">'
                    f'<img src="{escape_attr(svg_path)}" alt="{escape_attr(cap)}" data-zoom />'
                    f"<figcaption>{html.escape(cap)}</figcaption>"
                    f"</figure>"
                )
                md_parts.append(f"![{cap}](../../{svg_path})\n\n*{cap}*\n")

    add_prose_lines(2, 32)
    add_cell(1, "环境自检与 (1-p)^n 坍缩演示")
    add_prose_lines(68, 89)
    add_cell(2, "生成 rainbow-optics-sim 五件套任务")
    add_prose_lines(560, 563)
    add_cell(3, "离线 harbor_preflight_check 静态合规与防泄漏检查")
    add_prose_lines(633, 644)
    add_cell(4, "跨学科独立验证器：化学规范构型比对 + 单细胞 9:1 拆分")
    add_prose_lines(760, 781)
    add_cell(
        5,
        "四项出题自检与 Mutant 反测 + 原生 SVG 光谱渲染",
        svgs_after=[
            (
                "media/ch2/rainbow_spectrum.svg",
                "图 1　Oracle 实测彩虹角分布 RGB 光谱曲线（30°–60°：主虹内侧亮区 → 主虹 ~42° → 亚历山大暗带 → 副虹 ~51°）",
            )
        ],
    )
    add_prose_lines(932, 943)
    add_cell(6, "Harbor BaseAgent 本地异步接入：诚实物理建模 vs 取巧 Harness")
    add_prose_lines(1170, 1185)
    add_cell(7, "ATIF 轨迹解析与确定性过程审计器")
    add_cell(
        8,
        "过程审计与反馈预算权衡可视化",
        svgs_after=[
            (
                "media/ch2/audit_comparison.svg",
                "图 2　答案分 vs 轨迹审计后最终分（双层验证精准拦截隐藏目录探测与 seed-42 重建作弊）",
            ),
            (
                "media/ch2/budget_tradeoff.svg",
                "图 3　反馈预算对任务成功率与验证器探测行为的权衡示意",
            ),
        ],
    )
    add_prose_lines(1354, 1361)
    add_cell(9, "失败轨迹自动生成语料需求单 + 一键 Harbor 任务脚手架")
    add_prose_lines(1455, len(raw_lines) + 1)

    # Emit clean GitHub-readable Markdown mirror
    (ch_dir / "content.md").write_text("\n".join(md_parts), encoding="utf-8")

    body_html = "\n".join(html_parts)
    plain = re.sub(r"<[^>]+>", " ", body_html)
    return body_html, headings, plain


def count_cjk_words(text: str) -> int:
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin = len(re.findall(r"[A-Za-z0-9_]+", text))
    return cjk + latin


def compute_asset_hash() -> str:
    h = hashlib.sha256()
    targets = [
        ROOT / "assets" / "style.css",
        ROOT / "assets" / "app.js",
        CONTENT_DIR / "manifest.json",
        CONTENT_DIR / "search-index.json",
        CONTRIB_DIR / "authors.json",
        CONTRIB_DIR / "github.json",
    ]
    for p in targets:
        if p.exists():
            data = p.read_bytes()
            # Ignore BUILD_VER line itself when hashing app.js so hash stays deterministic
            if p.name == "app.js":
                txt = re.sub(r'const BUILD_VER = "[^"]+";', 'const BUILD_VER = "";', data.decode("utf-8"))
                data = txt.encode("utf-8")
            h.update(data)
    return h.hexdigest()[:10]


def stamp_cache_version(ver: str) -> None:
    app_js = ROOT / "assets" / "app.js"
    if app_js.exists():
        txt = app_js.read_text(encoding="utf-8")
        new_txt = re.sub(r'const BUILD_VER = "[^"]+";', f'const BUILD_VER = "{ver}";', txt, count=1)
        if new_txt != txt:
            app_js.write_text(new_txt, encoding="utf-8")

    idx = ROOT / "index.html"
    if idx.exists():
        txt = idx.read_text(encoding="utf-8")
        new_txt = re.sub(r'(\.(?:css|js|png|svg|webp))\?v=[A-Za-z0-9_-]+', rf"\1?v={ver}", txt)
        if new_txt != txt:
            idx.write_text(new_txt, encoding="utf-8")


def main() -> None:
    RENDERED_DIR.mkdir(parents=True, exist_ok=True)

    # Discover all non-template chapter directories
    chapter_dirs = sorted(
        [d for d in CHAPTERS_DIR.iterdir() if d.is_dir() and not d.name.startswith("_") and (d / "meta.json").exists()]
    )
    loaded = []
    for ch_dir in chapter_dirs:
        meta = json.loads((ch_dir / "meta.json").read_text(encoding="utf-8"))
        loaded.append((meta.get("order", 999), ch_dir, meta))
    loaded.sort(key=lambda x: (x[0], x[1].name))

    manifest_chapters: list[dict] = []
    search_items: list[dict] = []

    for _order, ch_dir, meta in loaded:
        stype = meta.get("sourceType", "markdown")
        if stype == "markdown":
            html_body, headings, plain = build_markdown_chapter(ch_dir, meta)
        elif stype == "notebook":
            html_body, headings, plain = build_notebook_chapter(ch_dir, meta)
        elif stype == "notebook-transcript":
            html_body, headings, plain = build_harbor_transcript_chapter(ch_dir, meta)
        else:
            raise ValueError(f"Unsupported sourceType {stype!r} in {ch_dir}")

        out_file = RENDERED_DIR / f"{meta['id']}.html"
        out_file.write_text(html_body, encoding="utf-8")
        rel_html = out_file.relative_to(ROOT).as_posix()

        gh_file = meta.get("githubViewFile") or meta["sourceFile"]
        rel_src = f"chapters/{ch_dir.name}/{gh_file}"
        gh_view_url = f"{GITHUB_URL}/blob/{GITHUB_BRANCH}/{rel_src}"
        gh_edit_url = f"{GITHUB_URL}/edit/{GITHUB_BRANCH}/{rel_src}"

        words = count_cjk_words(plain)
        read_minutes = max(8, round(words / 420))
        cover_rel = resolve_site_rel(meta["cover"], ch_dir)

        entry = {
            "id": meta["id"],
            "slug": ch_dir.name,
            "num": meta["num"],
            "group": meta.get("group", "其他"),
            "part": meta["part"],
            "title": meta["title"],
            "shortTitle": meta["shortTitle"],
            "cardTitle": meta.get("cardTitle", meta["title"]),
            "cardSummary": meta.get("cardSummary", meta["subtitle"]),
            "subtitle": meta["subtitle"],
            "authorId": meta.get("authorId", ""),
            "author": meta["author"],
            "affiliation": meta.get("affiliation", ""),
            "externalContributor": bool(meta.get("externalContributor", False)),
            "cover": cover_rel,
            "galleryUrl": meta["galleryUrl"],
            "signalLabel": meta.get("signalLabel", ""),
            "signalMetric": meta.get("signalMetric", ""),
            "githubSourceUrl": gh_view_url,
            "githubEditUrl": gh_edit_url,
            "file": rel_html,
            "words": words,
            "readMinutes": read_minutes,
            "tags": meta.get("tags", []),
            "links": meta.get("links", []),
            "headings": headings,
        }
        manifest_chapters.append(entry)

        author_label = f"{entry['author']}（{entry['affiliation']}）" if entry["affiliation"] else entry["author"]
        search_items.append({
            "chapterId": entry["id"],
            "chapterNum": entry["num"],
            "chapterTitle": entry["shortTitle"],
            "author": author_label,
            "anchor": "",
            "heading": entry["title"],
            "snippet": entry["subtitle"],
        })
        parts = re.split(r'(<h[23]\s+id="[^"]+">.*?</h[23]>)', html_body, flags=re.S)
        for k in range(1, len(parts), 2):
            hm = re.match(r'<h[23]\s+id="([^"]+)">(.*?)</h[23]>', parts[k], flags=re.S)
            if not hm:
                continue
            aid = hm.group(1)
            htxt = html.unescape(re.sub(r"<[^>]+>", "", hm.group(2))).strip()
            sec_body = parts[k + 1] if k + 1 < len(parts) else ""
            sec_prose = re.sub(r"<pre>.*?</pre>", " ", sec_body, flags=re.S)
            sec_clean = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sec_prose))).strip()
            search_items.append({
                "chapterId": entry["id"],
                "chapterNum": entry["num"],
                "chapterTitle": entry["shortTitle"],
                "author": author_label,
                "anchor": aid,
                "heading": htxt,
                "snippet": sec_clean[:260],
            })

        print(
            f"Built {entry['id']} ({entry['author']} · {entry['affiliation']}): "
            f"{out_file.stat().st_size/1024:.1f} KB, {words} words, {len(headings)} headings"
        )

    manifest = {
        "book": {
            "title": "他山绿皮书",
            "tagline": "科学智能实战手册",
            "englishTitle": "Tashan Agent4S Cookbook",
            "subtitle": "由他山科学智能社区编写，整合不同科研领域的实操源码、实验记录和魔搭 Notebook。",
            "orgName": "他山科学智能社区",
            "orgUrl": MODELSCOPE_ORG_URL,
            "studioUrl": STUDIO_URL,
            "repo": GITHUB_REPO,
            "repoUrl": GITHUB_URL,
            "homeUrl": "https://tashan.ac.cn/homepage/",
            "updated": date.today().isoformat(),
        },
        "chapters": manifest_chapters,
    }

    CONTENT_DIR.mkdir(parents=True, exist_ok=True)
    (CONTENT_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (CONTENT_DIR / "search-index.json").write_text(
        json.dumps(search_items, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    ver = compute_asset_hash()
    stamp_cache_version(ver)
    print(f"Search index entries: {len(search_items)} | Asset version hash: {ver}")


if __name__ == "__main__":
    main()

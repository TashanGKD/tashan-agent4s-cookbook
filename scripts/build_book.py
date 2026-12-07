"""Build the 3-chapter Tashan AI4S Cookbook static Studio site.

Generates:
  - media/ch1/*.png, media/ch3/*.png + best_3d_comparison.html (media/ch2/*.svg already generated)
  - chapters/chapter-01.html  (Sci-nanoGPT, AstroYuYang)
  - chapters/chapter-02.html  (Harbor Eval / Rainbow Optics, Oscope)
  - chapters/chapter-03.html  (MolOpt-RL, 林泽毅 / SwanLab)
  - content/manifest.json
  - content/search-index.json
"""
from __future__ import annotations

import ast
import html
import json
import re
import shutil
from pathlib import Path

PROJ = Path(r"D:\教程\tashan-ai4s-cookbook")
CH1_SRC = Path(r"D:\科研\nanoSciGPT-classroom-final\docs\wechat\article.md")
CH1_MEDIA_SRC = Path(r"D:\科研\nanoSciGPT-classroom-final\docs\wechat")
CH2_RAW = Path(r"C:\Users\16571\.gemini\antigravity\brain\3e96f719-5c34-4593-a087-31080d5d7470\scratch\chapter2_raw.txt")
CH3_SRC = Path(r"C:\Users\16571\.gemini\antigravity\brain\3e96f719-5c34-4593-a087-31080d5d7470\scratch\molopt-ref\docs\tutorial.md")
CH3_MEDIA_SRC = Path(r"C:\Users\16571\.gemini\antigravity\brain\3e96f719-5c34-4593-a087-31080d5d7470\scratch\molopt-ref\docs\images")


# ---------------------------------------------------------------------------
# Math-safe Markdown -> HTML converter (zero external deps, preserves KaTeX)
# ---------------------------------------------------------------------------
def escape_attr(text: str) -> str:
    return html.escape(text, quote=True)


def render_inline(text: str) -> str:
    """Convert inline Markdown to HTML while keeping inline $...$ math and `code` intact."""
    tokens: list[str] = []

    def stash(rendered: str) -> str:
        idx = len(tokens)
        tokens.append(rendered)
        return f"\x00TOK{idx}\x00"

    # 1. Inline code spans (`...`)
    def repl_code(m: re.Match) -> str:
        return stash(f"<code>{html.escape(m.group(1))}</code>")

    text = re.sub(r"`([^`\n]+)`", repl_code, text)

    # 2. Inline math ($...$) — avoid escaped \$ and currency like ¥13.52
    def repl_math(m: re.Match) -> str:
        return stash(f'<span class="math-inline">${html.escape(m.group(1))}$</span>')

    text = re.sub(r"(?<!\\)\$(?!\$)([^$\n]+?)(?<!\\)\$", repl_math, text)

    # 3. Inline images ![alt](src)
    def repl_img(m: re.Match) -> str:
        alt, src = m.group(1), m.group(2)
        return stash(f'<img src="{escape_attr(src)}" alt="{escape_attr(alt)}" loading="lazy" />')

    text = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl_img, text)

    # 4. Links [label](url)
    def repl_link(m: re.Match) -> str:
        label_raw, url = m.group(1), m.group(2)
        # Apply safe inline emphasis without disturbing outer stashed tokens
        label_html = html.escape(label_raw)
        label_html = re.sub(r"\*\*([^*]+?)\*\*", r"<strong>\1</strong>", label_html)
        label_html = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<em>\1</em>", label_html)
        ext = ' target="_blank" rel="noopener noreferrer"' if url.startswith(("http://", "https://", "media/")) else ""
        return stash(f'<a href="{escape_attr(url)}"{ext}>{label_html}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", repl_link, text)

    # 5. Escape raw HTML in remaining text
    text = html.escape(text)

    # 6. Bold (**...**), Italic (*...*), Strikethrough (~~...~~)
    text = re.sub(r"\*\*([^*]+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"~~([^~]+?)~~", r"<del>\1</del>", text)

    # Restore tokens (handles nested tokens if any)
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
        f'</div></div>'
        f'<pre><code class="language-{escape_attr(lang_clean)}">{html.escape(code_text)}</code></pre>'
        f'</div>'
    )
    if foldable:
        summary = html.escape(f"展开查看完整代码：{label or lang_clean}（{n_lines} 行）")
        return f'<details class="code-fold"><summary>{summary}</summary>{inner}</details>'
    return inner


def markdown_to_html(md_text: str, img_prefix: str = "") -> tuple[str, list[dict]]:
    """Convert Markdown text into clean editorial HTML and extract H2/H3 outline."""
    lines = md_text.replace("\r\n", "\n").split("\n")
    out: list[str] = []
    headings: list[dict] = []
    h_idx = 0
    i = 0
    n = len(lines)

    def rewrite_img(src: str) -> str:
        src = src.strip()
        if src.startswith(("http://", "https://", "media/")):
            return src
        if src.startswith("./images/"):
            return img_prefix + src[len("./images/"):]
        if src.startswith("images/"):
            return img_prefix + src[len("images/"):]
        return img_prefix + Path(src).name

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Blank line
        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$|^\*{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Fenced code block
        fence_m = re.match(r"^```([a-zA-Z0-9_+-]*)\s*$", stripped)
        if fence_m:
            lang = fence_m.group(1) or "text"
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # consume closing ```
            out.append(render_code_block("\n".join(code_lines), lang=lang))
            continue

        # Display math block $$...$$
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

        # Headings (# .. ####)
        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            raw_title = hm.group(2).strip()
            h_idx += 1
            hid = f"sec-{h_idx}"
            if lvl in (2, 3):
                headings.append({"id": hid, "level": lvl, "title": re.sub(r"[`*]", "", raw_title)})
            tag = f"h{min(max(lvl, 2), 4)}"
            out.append(f'<{tag} id="{hid}">{render_inline(raw_title)}</{tag}>')
            i += 1
            continue

        # Standalone image (possibly followed by italic caption *图 X ...* or *...*)
        im = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", stripped)
        if im:
            alt, raw_src = im.group(1), im.group(2)
            src = rewrite_img(raw_src)
            caption_html = ""
            # Peek next non-empty line for italic caption
            j = i + 1
            while j < n and not lines[j].strip():
                j += 1
            if j < n and re.match(r"^\*(?!\*).+\*$", lines[j].strip()):
                cap_txt = lines[j].strip()[1:-1].strip()
                caption_html = f"<figcaption>{render_inline(cap_txt)}</figcaption>"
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

        # Blockquote (> ...)
        if stripped.startswith(">"):
            bq_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            bq_html, _ = markdown_to_html("\n".join(bq_lines), img_prefix=img_prefix)
            cls = "callout callout-try" if "动手试试" in "\n".join(bq_lines) else "callout"
            out.append(f'<blockquote class="{cls}">{bq_html}</blockquote>')
            continue

        # GFM Table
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
                f'<th style="text-align:{aligns[c] if c < len(aligns) else "left"}">{render_inline(cell)}</th>'
                for c, cell in enumerate(hdr)
            )
            tr_html = []
            for row in rows:
                tds = "".join(
                    f'<td style="text-align:{aligns[c] if c < len(aligns) else "left"}">{render_inline(cell)}</td>'
                    for c, cell in enumerate(row)
                )
                tr_html.append(f"<tr>{tds}</tr>")
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead>'
                f'<tbody>{"".join(tr_html)}</tbody></table></div>'
            )
            continue

        # Unordered / Ordered list (supports 1-level nested sub-bullets & custom start number)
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
                    item_parts = [render_inline(m_top.group(1).strip())]
                    i += 1
                    sub_items: list[str] = []
                    while i < n and lines[i].strip():
                        m_sub = re.match(r"^(\s{2,})(?:[-*]|[a-zA-Z0-9]+\.)\s+(.+)$", lines[i])
                        if m_sub:
                            sub_items.append(f"<li>{render_inline(m_sub.group(2).strip())}</li>")
                            i += 1
                        elif re.match(r"^\s{2,}\S", lines[i]) and not lines[i].strip().startswith(">"):
                            item_parts.append(render_inline(lines[i].strip()))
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

        # Table caption line *表 X ...* right before a table
        if re.match(r"^\*表\s*\d+.+\*$", stripped):
            out.append(f'<p class="table-caption">{render_inline(stripped[1:-1])}</p>')
            i += 1
            continue

        # Italic note paragraph
        if re.match(r"^\*(?!\*).+\*$", stripped):
            out.append(f'<p class="note-italic">{render_inline(stripped[1:-1])}</p>')
            i += 1
            continue

        # Plain paragraph (collect consecutive prose lines)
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
        # Convert bare bold **动手试试** paragraphs into styled callout boxes
        if para.startswith("**动手试试**"):
            out.append(f'<blockquote class="callout callout-try"><p>{render_inline(para)}</p></blockquote>')
        else:
            out.append(f"<p>{render_inline(para)}</p>")

    return "\n".join(out), headings


# ---------------------------------------------------------------------------
# Chapter 1 Builder: Sci-nanoGPT (AstroYuYang)
# ---------------------------------------------------------------------------
def build_chapter_1() -> tuple[str, list[dict], str]:
    ch1_imgs = [
        "cover.png", "pretrain_downstream.png", "transit_demo.png", "fields.png",
        "curves.png", "tess_physics.png", "autoresearch_rsi_loop.png",
        "transit_mechanism.png", "transit_shapes.png", "tess_rsi.png",
    ]
    dst_media = PROJ / "media" / "ch1"
    dst_media.mkdir(parents=True, exist_ok=True)
    for fn in ch1_imgs:
        shutil.copy2(CH1_MEDIA_SRC / fn, dst_media / fn)

    raw = CH1_SRC.read_text(encoding="utf-8")
    # Strip top H1 + subtitle metadata blockquote (rendered cleanly by the SPA Chapter Hero)
    idx = raw.find("## 01 ")
    body_md = raw[idx:] if idx != -1 else raw
    # Prepend clean cover banner figure
    banner = (
        '<figure class="article-figure article-cover">'
        '<img src="media/ch1/cover.png" alt="科学数据也是一种语言" data-zoom />'
        "</figure>\n"
    )
    body_html, headings = markdown_to_html(body_md, img_prefix="media/ch1/")
    plain = re.sub(r"<[^>]+>", " ", body_html)
    return banner + body_html, headings, plain


# ---------------------------------------------------------------------------
# Chapter 2 Builder: Harbor Eval / Rainbow Optics (Oscope)
# ---------------------------------------------------------------------------
def build_chapter_2() -> tuple[str, list[dict], str]:
    raw_lines = CH2_RAW.read_text(encoding="utf-8").splitlines()
    in_lines = [i for i, l in enumerate(raw_lines) if re.match(r"^In \[\d+\]:$", l)]
    prose_starts_1b = [68, 560, 633, 760, 932, 1170, 1287, 1354, 1455]

    # Exact restored math strings for the 8 lines where browser innerText omitted MathJax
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

    # Extract cells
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

    # Assemble structured HTML sections alternating prose + code + stdout + native SVGs
    html_parts: list[str] = []
    headings: list[dict] = []
    h_idx = 0

    def add_heading(lvl: int, title: str):
        nonlocal h_idx
        h_idx += 1
        hid = f"sec-{h_idx}"
        headings.append({"id": hid, "level": lvl, "title": re.sub(r"\$[^$]+\$", "(1-p)^n", title)})
        tag = f"h{lvl}"
        html_parts.append(f'<{tag} id="{hid}">{render_inline(title)}</{tag}>')

    def add_prose_lines(start_1b: int, end_1b: int, is_intro: bool = False):
        """Render a slice of prose lines (1-based inclusive..exclusive) into clean paragraphs/lists/tree."""
        slice_lines = [fix_prose(raw_lines[idx]) for idx in range(start_1b - 1, end_1b - 1)]
        idx = 0
        while idx < len(slice_lines):
            s = slice_lines[idx].strip()
            if not s:
                idx += 1
                continue
            # Directory tree block
            if s.startswith("rainbow-optics-sim/"):
                tree = [s]
                idx += 1
                while idx < len(slice_lines) and (
                    slice_lines[idx].strip().startswith(("├", "└", "│"))
                ):
                    tree.append(slice_lines[idx].rstrip())
                    idx += 1
                html_parts.append(render_code_block("\n".join(tree), lang="text", label="Harbor 标准任务目录"))
                continue
            # Heading patterns
            if re.match(r"^[一二三四五六]、|^附：", s):
                add_heading(2, s)
                idx += 1
                continue
            if re.match(r"^\d+\.\d+\s+", s):
                add_heading(3, s)
                idx += 1
                continue
            # Bullet-like colon-lead items in intro or section bullets
            if (
                s.startswith(("验证直觉", "跨学科独立验证器", "四项出题自检", "自研 Harness", "轨迹（ATIF）", "评测反哺",
                              "公开输入：", "核心挑战：", "五重物理硬核校验", "钠 D 线", "矢量 Snell", "单色光", "主虹（",
                              "化学结构读图：", "生物单细胞", "能做出来", "做不出时", "空输出", "Mutant A", "Mutant B",
                              "不止一种做法", "物理可视化核验：", "HonestPhysicsHarness：", "ShortcutHackerHarness："))
            ):
                lis = []
                while idx < len(slice_lines):
                    cur = slice_lines[idx].strip()
                    if not cur:
                        idx += 1
                        continue
                    if re.match(r"^[一二三四五六]、|^附：|^\d+\.\d+\s+|^下面|^先检查|^在本地|^rainbow-optics-sim/", cur):
                        break
                    # Bold lead phrase before fullwidth colon
                    if "：" in cur:
                        head, tail = cur.split("：", 1)
                        lis.append(f"<li><strong>{render_inline(head)}</strong>：{render_inline(tail)}</li>")
                    else:
                        lis.append(f"<li>{render_inline(cur)}</li>")
                    idx += 1
                html_parts.append(f"<ul>{''.join(lis)}</ul>")
                continue
            # Numbered prompt block at the end
            if s.startswith("请一步一步和我交互"):
                prompt_lines = [s]
                idx += 1
                while idx < len(slice_lines):
                    if slice_lines[idx].strip():
                        prompt_lines.append(slice_lines[idx].strip())
                    idx += 1
                html_parts.append(render_code_block("\n".join(prompt_lines), lang="text", label="Coding Agent 交互式出题 Prompt"))
                continue
            html_parts.append(f"<p>{render_inline(s)}</p>")
            idx += 1

    def add_cell(k: int, cell_title: str, fold_threshold: int = 42, svgs_after: list[tuple[str, str]] | None = None):
        code_txt, out_txt = cells[k]
        foldable = len(code_txt.splitlines()) > fold_threshold
        html_parts.append(render_code_block(code_txt, lang="python", label=f"In [{k}] · {cell_title}", foldable=foldable))
        if out_txt:
            html_parts.append(
                f'<div class="output-card">'
                f'<div class="output-head">实测运行输出（Out [{k}]）</div>'
                f'<pre><code>{html.escape(out_txt)}</code></pre>'
                f'</div>'
            )
        if svgs_after:
            for svg_path, cap in svgs_after:
                html_parts.append(
                    f'<figure class="article-figure svg-figure">'
                    f'<img src="{escape_attr(svg_path)}" alt="{escape_attr(cap)}" data-zoom />'
                    f'<figcaption>{html.escape(cap)}</figcaption>'
                    f'</figure>'
                )

    # Walk the exact 9 segments (skip line 1 which is the Chapter H1 title rendered in hero)
    add_prose_lines(2, 32, is_intro=True)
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

    body_html = "\n".join(html_parts)
    plain = re.sub(r"<[^>]+>", " ", body_html)
    return body_html, headings, plain


# ---------------------------------------------------------------------------
# Chapter 3 Builder: MolOpt-RL (林泽毅 / SwanLab)
# ---------------------------------------------------------------------------
def build_chapter_3() -> tuple[str, list[dict], str]:
    dst_media = PROJ / "media" / "ch3"
    dst_media.mkdir(parents=True, exist_ok=True)
    for item in CH3_MEDIA_SRC.iterdir():
        if item.is_file():
            shutil.copy2(item, dst_media / item.name)

    raw = CH3_SRC.read_text(encoding="utf-8")
    # Strip top H1 title (rendered in Chapter Hero)
    lines = raw.replace("\r\n", "\n").splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    md_text = "\n".join(lines).lstrip("\n")

    # Sync minor links & interactive 3D viewer link
    md_text = md_text.replace(
        "`docs/images/best_3d_comparison.html`",
        "[打开 3Dmol.js 交互式三维构象对比页（支持鼠标拖拽旋转）](media/ch3/best_3d_comparison.html)",
    )
    # Wrap long Reward display formula into clean 3-line aligned equation (fits <= 560px with zero overflow)
    md_text = md_text.replace(
        r"$$R = g_{\text{sim}} \cdot \min\Big(1.0,\; 0.85 \cdot \big(0.45\,r_{\text{QED}} + 0.20\,r_{\text{LogP}} + 0.20\,r_{\text{SA}} + 0.15\,r_{\text{Alert}}\big) + 0.15 \cdot \mathbb{I}_{\text{allpass}}\Big)$$",
        "$$\n\\begin{aligned}\n"
        r"R = g_{\text{sim}} \cdot \min\Big(1.0,\;& 0.85 \cdot \big(0.45\,r_{\text{QED}} + 0.20\,r_{\text{LogP}} \\" + "\n"
        r"& \quad + 0.20\,r_{\text{SA}} + 0.15\,r_{\text{Alert}}\big) \\" + "\n"
        r"& + 0.15 \cdot \mathbb{I}_{\text{allpass}}\Big)" + "\n"
        "\\end{aligned}\n$$",
    )
    # Add Feishu Wiki link into the top resource quote
    md_text = md_text.replace(
        "> - **完整代码**：",
        "> - **作者与出处**：**林泽毅（SwanLab）** · [查看飞书原文](https://rcnpx636fedp.feishu.cn/wiki/KuJmwYYogipSqxki7tqcS8NHnff)\n> - **完整代码**：",
    )

    body_html, headings = markdown_to_html(md_text, img_prefix="media/ch3/")
    # Prominent attribution notice required by user
    attr_banner = (
        '<div class="author-attribution">'
        '<div class="attr-badge">原作者署名说明</div>'
        '<p>本章内容由 <strong>林泽毅（SwanLab）</strong> 原创撰写并开源发布于'
        '<a href="https://rcnpx636fedp.feishu.cn/wiki/KuJmwYYogipSqxki7tqcS8NHnff" target="_blank" rel="noopener noreferrer">飞书文档</a>'
        '与 <a href="https://github.com/Zeyi-Lin/Agentic-RL-RDKit-PyTRIO" target="_blank" rel="noopener noreferrer">GitHub 仓库</a>。'
        '本创空间由「他山科学智能社区（Tashanworld）」管理员账号统一合辑上线以便读者一站式连读，全部学术贡献、实验结果与版权归原作者及 SwanLab 团队所有。</p>'
        '</div>\n'
    )
    plain = re.sub(r"<[^>]+>", " ", body_html)
    return attr_banner + body_html, headings, plain


def count_cjk_words(plain: str) -> int:
    cjk = len(re.findall(r"[\u4e00-\u9fff]", plain))
    eng = len(re.findall(r"[A-Za-z0-9_]+", plain))
    return cjk + eng


def main():
    ch1_html, ch1_h, ch1_txt = build_chapter_1()
    ch2_html, ch2_h, ch2_txt = build_chapter_2()
    ch3_html, ch3_h, ch3_txt = build_chapter_3()

    chapters_dir = PROJ / "chapters"
    chapters_dir.mkdir(parents=True, exist_ok=True)
    (chapters_dir / "chapter-01.html").write_text(ch1_html, encoding="utf-8")
    (chapters_dir / "chapter-02.html").write_text(ch2_html, encoding="utf-8")
    (chapters_dir / "chapter-03.html").write_text(ch3_html, encoding="utf-8")

    manifest = {
        "book": {
            "title": "他山科学智能实战手册",
            "englishTitle": "TASHAN AI4S COOKBOOK",
            "subtitle": "从科学基座模型、第一性原理科学评测，到 Agentic RL 自主药物分子优化",
            "orgName": "他山科学智能社区",
            "orgUrl": "https://modelscope.cn/organization/Tashanworld",
            "homeUrl": "https://tashan.ac.cn/homepage/",
            "updated": "2026-12-07",
        },
        "chapters": [
            {
                "id": "chapter-1",
                "num": "01",
                "part": "第一篇 · 科学基座与 AI Scientist",
                "title": "科学数据也是一种语言：从 Sci-nanoGPT 到 AI Scientist 的开源实操",
                "shortTitle": "科学数据也是一种语言（Sci-nanoGPT）",
                "subtitle": "用同一个 2 层 nanoGPT 主干跑通 10 个科学方向与真实 NASA TESS 寻星、AutoResearch 调参及物理反演 RSI 闭环",
                "author": "AstroYuYang",
                "affiliation": "他山科学智能社区",
                "cover": "media/ch1/cover.png",
                "file": "chapters/chapter-01.html",
                "words": count_cjk_words(ch1_txt),
                "readMinutes": max(8, round(count_cjk_words(ch1_txt) / 420)),
                "tags": ["科学基座模型", "NASA TESS", "nanoGPT", "AI Scientist", "RSI"],
                "highlights": [
                    "10 个科学方向共享同一 2 层 nanoGPT 主干，零 GPU 免费 CPU 2 分钟跑通",
                    "NASA TESS 253 颗真实恒星：凌星筛查 68.9% → 85.4%，同主干反演时长与半径比",
                    "AutoResearch 12 轮自动调参与 2 分钟 Mandel-Agol 物理反演经验自我改进（RSI）",
                ],
                "links": [
                    {"label": "在魔搭灵感流运行 Notebook", "url": "https://modelscope.cn/gallery/Tashanworld/Sci-nanoGPT", "primary": True},
                    {"label": "魔搭开源仓库", "url": "https://www.modelscope.cn/models/AstroYuYang/Sci-nanoGPT", "primary": False},
                ],
                "headings": ch1_h,
            },
            {
                "id": "chapter-2",
                "num": "02",
                "part": "第二篇 · 科学评测与过程审计",
                "title": "创建自己的科学评测任务：从“造个彩虹”到 Harbor 纯本地闭环",
                "shortTitle": "创建自己的科学评测任务（Harbor 纯本地闭环）",
                "subtitle": "从第一性原理物理光学光线追踪到五重防作弊独立验证器、BaseAgent 接入与 ATIF 轨迹过程审计",
                "author": "Oscope",
                "affiliation": "他山 × 魔搭 AI for Research",
                "cover": "media/ch2/rainbow_spectrum.svg",
                "file": "chapters/chapter-02.html",
                "words": count_cjk_words(ch2_txt),
                "readMinutes": max(10, round(count_cjk_words(ch2_txt) / 420)),
                "tags": ["科学评测", "Harbor", "物理验证器", "过程审计", "ATIF"],
                "highlights": [
                    "纯本地 Python + NumPy 搭建标准 Harbor 5 件套物理光学评测任务 rainbow-optics-sim",
                    "五重物理不变量精准拦截“硬编码假高斯弧”与色序反转 Mutant",
                    "答案分 × 轨迹系数双层审计，拦截隐藏目录探测与 seed-42 留出集重建作弊",
                ],
                "links": [
                    {"label": "打开原版魔搭灵感流", "url": "https://www.modelscope.cn/gallery/Oscope/tashan-ai4r-course", "primary": True},
                ],
                "headings": ch2_h,
            },
            {
                "id": "chapter-3",
                "num": "03",
                "part": "第三篇 · Agentic RL 与药物发现",
                "title": "MolOpt-RL：一杯瑞幸，用 Agentic RL 训练一个药物分子优化 Agent",
                "shortTitle": "MolOpt-RL：药物分子优化 Agentic RL",
                "subtitle": "零显卡、20 步 PPO、总开销 ¥13.52：结合 PyTRIO 与本地 RDKit 训出多轮药物先导化合物优化智能体",
                "author": "林泽毅",
                "affiliation": "SwanLab",
                "attributionNote": "作者：林泽毅（SwanLab），由他山社区管理员代为整理合辑",
                "cover": "media/ch3/cover_molopt_rl.png",
                "file": "chapters/chapter-03.html",
                "words": count_cjk_words(ch3_txt),
                "readMinutes": max(10, round(count_cjk_words(ch3_txt) / 420)),
                "tags": ["Agentic RL", "药物分子优化", "RDKit", "PyTRIO", "SwanLab"],
                "highlights": [
                    "40 个未见 ZINC-250k 盲测分子：有效修改率 5.0% → 90.0%，5 项严苛约束全达标率提升 6 倍",
                    "四道防 Reward Hacking 门控 + 2D MCS 分子进化与 3D 构象范德华表面可视化",
                    "完整复现配置、SwanLab 训练曲线与真实 ¥13.52 账单拆解",
                ],
                "links": [
                    {"label": "查看飞书原文（林泽毅 / SwanLab）", "url": "https://rcnpx636fedp.feishu.cn/wiki/KuJmwYYogipSqxki7tqcS8NHnff", "primary": True},
                    {"label": "GitHub 源码", "url": "https://github.com/Zeyi-Lin/Agentic-RL-RDKit-PyTRIO", "primary": False},
                    {"label": "SwanLab 实验曲线", "url": "https://swanlab.cn/@ZeyiLin/pytrio-molopt-agent/runs/7sdd2nl8", "primary": False},
                    {"label": "3D 交互构象对比", "url": "media/ch3/best_3d_comparison.html", "primary": False},
                ],
                "headings": ch3_h,
            },
        ],
        "paths": [
            {
                "id": "fullstack",
                "name": "科学智能全闭环路径（推荐）",
                "desc": "顺着「建基座模型 → 造可靠尺子 → 训强化学习智能体」完整走通 AI for Science 核心方法论。",
                "steps": [
                    {"chapterId": "chapter-1", "goal": "理解科学数据 Token 化、跨学科预训练规模律与 AI Scientist 自进化循环"},
                    {"chapterId": "chapter-2", "goal": "学会为自己的科研问题设计防作弊独立验证器与过程审计轨迹协议"},
                    {"chapterId": "chapter-3", "goal": "把科学计算工具接入多轮 Agentic RL，以极低算力成本训出领域优化智能体"},
                ],
            },
            {
                "id": "hands-on",
                "name": "纯 CPU 零显卡动手路径",
                "desc": "三篇全部无需本地 GPU：笔记本电脑或魔搭免费 CPU 即可跑通完整代码与可视化。",
                "steps": [
                    {"chapterId": "chapter-1", "goal": "打开魔搭灵感流 Sci-nanoGPT，2 分钟跑完 11 个实操代码格"},
                    {"chapterId": "chapter-2", "goal": "本地 Python + NumPy 跑通 Harbor 物理光学任务与 6 组 Mutant 反测"},
                    {"chapterId": "chapter-3", "goal": "本地 RDKit 跑通 2D/3D 分子可视化，按需接入 PyTRIO 云端 API 跑 20 步 PPO"},
                ],
            },
        ],
    }

    content_dir = PROJ / "content"
    content_dir.mkdir(parents=True, exist_ok=True)
    (content_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Build lightweight full-text search index (chapter titles + section headings + paragraph snippets)
    search_items: list[dict] = []
    for ch, html_body in zip(manifest["chapters"], (ch1_html, ch2_html, ch3_html)):
        search_items.append({
            "chapterId": ch["id"],
            "chapterNum": ch["num"],
            "chapterTitle": ch["shortTitle"],
            "author": f"{ch['author']}（{ch['affiliation']}）",
            "anchor": "",
            "heading": ch["title"],
            "snippet": ch["subtitle"],
        })
        # Split by h2/h3 sections for granular search
        parts = re.split(r'(<h[23]\s+id="[^"]+">.*?</h[23]>)', html_body, flags=re.S)
        for k in range(1, len(parts), 2):
            hm = re.match(r'<h[23]\s+id="([^"]+)">(.*?)</h[23]>', parts[k], flags=re.S)
            if not hm:
                continue
            aid = hm.group(1)
            htxt = html.unescape(re.sub(r"<[^>]+>", "", hm.group(2))).strip()
            sec_body = parts[k + 1] if k + 1 < len(parts) else ""
            # Drop code blocks from search snippet to keep index tight and readable
            sec_prose = re.sub(r"<pre>.*?</pre>", " ", sec_body, flags=re.S)
            sec_clean = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sec_prose))).strip()
            search_items.append({
                "chapterId": ch["id"],
                "chapterNum": ch["num"],
                "chapterTitle": ch["shortTitle"],
                "author": f"{ch['author']}（{ch['affiliation']}）",
                "anchor": aid,
                "heading": htxt,
                "snippet": sec_clean[:260],
            })

    (content_dir / "search-index.json").write_text(
        json.dumps(search_items, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )

    for ch in manifest["chapters"]:
        p = PROJ / ch["file"]
        print(
            f"Built {ch['id']} ({ch['author']} / {ch['affiliation']}): "
            f"{p.stat().st_size/1024:.1f} KB, {ch['words']} words, {len(ch['headings'])} headings"
        )
    print(f"Search index entries: {len(search_items)}")


if __name__ == "__main__":
    main()

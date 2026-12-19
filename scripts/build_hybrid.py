#!/usr/bin/env python3
"""通用混合讲义构建器（v4 Hybrid：Markdown 真源底稿 + 响应式现代书刊壳子 + 4 重 MathML Core 编译净化）。

融合老版 Markdown 真源的高效写作/严格核验（五大语义色块、覆盖表、format_check、SymPy 验算）
与新版响应式前端（iPad mini 8 + 桌面端、三档折叠展开、柔光锚点、聚光导读、3x 图片灯箱、
Aa 防漂移缩放、书刊三层标题、自动公式防裁切）。

用法：
  # 方式一（推荐）：直接传课程构建配置 JSON（零硬编码，自动读取标题、字体、目录与输出路径）
  python3 build_hybrid.py pipeline/configs/偏微构建配置.json [可选输出路径.html]

  # 方式二：直接传底稿 HTML 与输出路径
  python3 build_hybrid.py "pipeline/.build/drafts/06 偏微分方程.html" "06 偏微分方程.html" \
      [--title "..."] [--course "偏微分方程"] [--cjkfont "资源/偏微字体/SourceHanSerifCN-Subset.woff2"]
"""
import argparse
import html
import json
import os
import re
import sys
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
DEFAULT_SHELL = SKILL_ROOT / "assets" / "hybrid-shell.html"

HYBRID_EXTRA_CSS_TEMPLATE = r"""
/* =====================================================================
   v4 Hybrid：五大语义大色块框 + 醒目徽标 + 书刊三层标题 + MathML 防裁切
   ===================================================================== */
{{CJK_FONT_FACE}}
:root {
  --serif: "Anthropic Serif", {{CJK_FONT_STACK}}"Songti SC", "Noto Serif SC", Georgia, serif;
  --purple: #6e4a9c;
  --blue: #126d9b;
  --green: #17815a;
  --orange: #a85013;
  --rose: #b2324c;
  --amber: #b06d09;
}

/* 顶部醒目课程眉标与五色图例条 */
.kicker {
  font-family: var(--sans);
  font-size: 0.72em;
  color: var(--purple);
  letter-spacing: 0.14em;
  font-weight: 700;
  margin-bottom: 8px;
}
.course-lead-line {
  font-family: var(--sans);
  font-size: 0.92em;
  color: var(--ink-2);
  margin: 0 0 14px;
}
.legend {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 14px;
  margin: 18px 0 24px;
  padding: 12px 14px;
  background: var(--bg);
  border: 1px solid var(--line);
  border-radius: 9px;
  font-family: var(--sans);
  font-size: 0.78em;
  font-weight: 600;
  color: var(--ink-2);
}
.legend span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px 3px 8px;
  border-radius: 6px;
  background: var(--wash);
  border: 1px solid var(--edge);
  color: var(--tone);
}
.legend span::before {
  content: "";
  display: inline-block;
  width: 5px;
  height: 13px;
  border-radius: 2px;
  background: var(--tone);
}

/* 五大语义大色块框（绿/紫/蓝/暖棕/玫瑰红 + 琥珀练习卡） */
.definition { --tone: var(--green);  --wash: #edf7f2; --edge: #bfe0cf; --tag-bg: #17815a; }
.theorem    { --tone: var(--purple); --wash: #f2eef9; --edge: #d3c2e9; --tag-bg: #6e4a9c; }
.result,
.question   { --tone: var(--blue);   --wash: #edf6fb; --edge: #bedced; --tag-bg: #126d9b; }
.example    { --tone: var(--orange); --wash: #fdf3ea; --edge: #ebd0b6; --tag-bg: #a85013; }
.warning    { --tone: var(--rose);   --wash: #fdf0f3; --edge: #ecc3ce; --tag-bg: #b2324c; }
.example.practice-card {
  --tone: var(--amber);
  --wash: #fef9ef;
  --edge: #e9d4ad;
  --tag-bg: #b06d09;
}

.block {
  margin: 22px 0;
  padding: 18px 22px 20px;
  background: var(--wash);
  border: 1.5px solid var(--edge);
  border-left: 5px solid var(--tone);
  border-radius: 0 10px 10px 0;
  box-shadow: 0 2px 8px rgba(24, 30, 42, 0.035);
  min-width: 0;
  max-width: 100%;
}
.block li, .block p, .det-inner, .det-inner li, .det-inner p {
  min-width: 0;
  max-width: 100%;
}
.block-title {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
  font-family: var(--sans);
  color: var(--tone);
  font-size: 0.94em;
  font-weight: 750;
  line-height: 1.48;
  margin-bottom: 12px;
  padding-bottom: 8px;
  border-bottom: 1px dashed var(--edge);
}
.blk-tag {
  display: inline-block;
  background: var(--tag-bg);
  color: #ffffff;
  font-size: 0.80em;
  font-weight: 700;
  letter-spacing: 0.02em;
  padding: 2px 9px;
  border-radius: 5px;
  line-height: 1.45;
  flex-shrink: 0;
}
.blk-name {
  color: var(--tone);
  flex: 1 1 200px;
}
.block > :last-child { margin-bottom: 0; }
.block p { margin: 0.68em 0; }
.block p:first-of-type { margin-top: 0; }
.block > p > em:only-child {
  display: inline-block;
  font-style: normal;
  font-family: var(--sans);
  font-size: 0.80em;
  color: var(--ink-2);
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid var(--edge);
  border-radius: 5px;
  padding: 2px 9px;
  margin-bottom: 4px;
}

/* 例题与解析内部的醒目步骤胶囊（思路 / 解 / 证明 / 检验 / 得分步骤 / 评分要点 / 考点） */
.step-tag {
  display: inline-block;
  font-family: var(--sans);
  font-size: 0.80em;
  font-weight: 700;
  padding: 1px 8px;
  border-radius: 4px;
  margin-right: 6px;
  vertical-align: 0.04em;
  line-height: 1.5;
}
.step-tag.tag-idea  { background: #e1f1fb; color: #0f5c87; border: 1px solid #b6daf0; }
.step-tag.tag-sol   { background: #fbe8d6; color: #92400e; border: 1px solid #e7c29e; }
.step-tag.tag-proof { background: #ece4f8; color: #5b3a87; border: 1px solid #d1bee9; }
.step-tag.tag-chk   { background: #dcf3e7; color: #146c49; border: 1px solid #b0dec6; }
.step-tag.tag-score { background: #fce6ec; color: #9f2640; border: 1px solid #eab8c5; }

/* 锚点高亮与五大色块框和谐共存 */
html[data-anchor="tint"] .page p strong:not(.step-tag),
html[data-anchor="tint"] .page li strong:not(.step-tag) {
  background: linear-gradient(transparent 56%, rgba(245, 193, 66, 0.36) 56%);
  padding: 0 2px;
  border-radius: 2px;
  -webkit-box-decoration-break: clone;
  box-decoration-break: clone;
}
html[data-anchor="tint"] .block.warning strong:not(.step-tag) {
  background: linear-gradient(transparent 58%, rgba(225, 100, 125, 0.22) 58%);
  color: #7c182f;
}
html[data-anchor="tint"] .block.definition strong:not(.step-tag) {
  background: linear-gradient(transparent 58%, rgba(23, 129, 90, 0.18) 58%);
  color: #0e4f37;
}
html[data-anchor="tint"] .block.theorem strong:not(.step-tag) {
  background: linear-gradient(transparent 58%, rgba(110, 74, 156, 0.18) 58%);
  color: #422668;
}
html[data-anchor="tint"] .block.result strong:not(.step-tag) {
  background: linear-gradient(transparent 58%, rgba(18, 109, 155, 0.18) 58%);
  color: #0b4a6c;
}
html[data-anchor="tint"] .page p.course-lead-line strong,
html[data-anchor="tint"] .page .block-title strong,
html[data-anchor="tint"] h1 strong,
html[data-anchor="tint"] h2 strong,
html[data-anchor="tint"] h3 strong,
html[data-anchor="tint"] h4 strong {
  background: none !important;
  padding: 0;
}

/* 书刊级三层排版标题体系 */
.page h2 {
  font-size: 1.46em;
  line-height: 1.34;
  margin: 0 0 20px;
  padding: 0 0 14px;
  border-top: 0;
  border-bottom: 1px solid var(--line);
  color: #111827;
  font-weight: 760;
  letter-spacing: -0.015em;
  position: relative;
}
.page article.chapter:first-of-type { margin-top: 34px; }
.page h2::after {
  content: "";
  position: absolute;
  left: 0;
  bottom: -1px;
  width: 44px;
  height: 2.5px;
  background: #1e232b;
  border-radius: 2px;
}
.page h2 .u-kicker {
  display: block;
  font-family: var(--sans);
  font-size: 0.46em;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--purple);
  margin-bottom: 6px;
}
.page article.chapter:first-of-type h2 { margin-top: 28px; }
.page h3 {
  display: flex;
  align-items: baseline;
  gap: 10px;
  font-size: 1.18em;
  line-height: 1.44;
  margin: 40px 0 16px;
  padding: 0 0 9px;
  border-bottom: 1px solid var(--line);
  color: #141a24;
  font-weight: 730;
  letter-spacing: -0.01em;
  position: relative;
}
.page h3::after {
  content: "";
  position: absolute;
  left: 0;
  bottom: -1px;
  width: 28px;
  height: 2px;
  background: var(--purple);
  border-radius: 2px;
}
.page h3 .sec-num {
  font-family: var(--sans);
  font-variant-numeric: tabular-nums;
  font-size: 0.84em;
  font-weight: 750;
  color: var(--purple);
  letter-spacing: 0.01em;
  flex-shrink: 0;
}
.page h3 .sec-txt { min-width: 0; }
.page h4 {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 8px;
  font-size: 0.98em;
  line-height: 1.5;
  margin: 30px 0 10px;
  padding: 0;
  font-family: var(--sans);
  font-weight: 700;
  color: #1e232b;
}
.page h4 .ex-num {
  display: inline-block;
  font-family: var(--sans);
  font-variant-numeric: tabular-nums;
  font-size: 0.82em;
  font-weight: 700;
  color: #9a5314;
  background: #ffffff;
  border: 1.5px solid #dfbe95;
  padding: 1px 9px;
  border-radius: 999px;
  flex-shrink: 0;
}
.page h4 .ex-txt { color: #1e232b; }
.page hr {
  border: 0;
  border-top: 1.5px dashed var(--line-2);
  margin: 28px 0;
}
.page blockquote {
  margin: 18px 0;
  padding: 10px 18px;
  background: var(--bg);
  border-left: 3.5px solid #9aa8bc;
  border-radius: 0 8px 8px 0;
  color: var(--ink-2);
  font-size: 0.94em;
}

/* 展示型公式与 MathML（自动矢量适配宽度防裁切，极宽式保留触控横滑与右缘渐隐） */
.display.math {
  position: relative;
  display: block;
  max-width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior-x: contain;
  margin: 16px 0;
  padding: 8px 6px;
  scrollbar-width: thin;
}
.block .display.math {
  margin: 12px 0;
  padding: 6px 4px;
}
.display.math.is-scrollable {
  -webkit-mask-image: linear-gradient(90deg, #000 0%, #000 calc(100% - 26px), transparent 100%);
  mask-image: linear-gradient(90deg, #000 0%, #000 calc(100% - 26px), transparent 100%);
}
.display.math.is-scrollable.scrolled-end {
  -webkit-mask-image: none;
  mask-image: none;
}
math[display="block"] {
  font-size: 1.07em;
  margin: 0 auto;
  width: max-content;
  min-width: 0;
  max-width: none;
}

/* 表格（包裹在 .tbl-wrap 内触控横滑，清晰底色表头） */
.tbl-wrap {
  width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
  overscroll-behavior-x: contain;
  margin: 16px 0 20px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #ffffff;
}
.block .tbl-wrap { border-color: var(--edge); }
table.clean {
  width: 100%;
  border-collapse: collapse;
  margin: 0;
  font-family: var(--sans);
  font-size: 0.84em;
}
table.clean th,
table.clean td {
  min-width: 3.4em;
  padding: 9px 11px;
}
table.clean th {
  background: #eef2f7;
  color: #1f2937;
  font-weight: 700;
  border-bottom: 1.5px solid var(--line-2);
}
.block.result table.clean th { background: #dfeff8; color: #0c4b6e; }
.block.definition table.clean th { background: #dff1e8; color: #11583d; }
.block.theorem table.clean th { background: #e8e0f4; color: #4c2d73; }
.block.example table.clean th { background: #f8e6d5; color: #7c3a0d; }
table.clean td:first-child { font-weight: 600; color: var(--ink); }
table.clean tr:last-child td { border-bottom: 0; }

/* 原图卡片与点击放大 */
.page figure {
  margin: 24px 0;
  padding: 18px 20px;
  background: #ffffff;
  border: 1.5px solid var(--line);
  border-radius: 10px;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 200px;
  align-items: center;
  gap: 20px;
}
.page .block figure { border-color: var(--edge); }
.figure-open {
  display: block;
  padding: 0;
  border: 0;
  background: #ffffff;
  width: 100%;
  cursor: zoom-in;
  line-height: 0;
}
.figure-open img,
.page figure img {
  max-width: 100%;
  width: auto;
  max-height: 360px;
  height: auto;
  display: block;
  margin: auto;
  cursor: zoom-in;
}
.page figure figcaption {
  font-family: var(--sans);
  font-size: 0.80em;
  line-height: 1.72;
  color: var(--ink-2);
}
.page figure figcaption::after {
  content: "点击图片放大";
  display: block;
  margin-top: 10px;
  font-size: 0.86em;
  color: var(--muted);
}
/* 并排多图容器（兼容老课 <div class="figure-row"> / "figure-row three"） */
.figure-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin: 22px 0;
}
.figure-row.three {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.figure-row figure {
  margin: 0;
  grid-template-columns: 1fr;
  gap: 10px;
  padding: 14px;
}
.page figure.slide {
  grid-template-columns: 1fr;
}
.page figure.slide img {
  max-height: none;
  width: 100%;
}
.page figure.slide figcaption {
  text-align: center;
}
.chapter-hint {
  font-family: var(--sans);
  font-size: 0.78em;
  color: var(--muted);
}
@media (max-width: 760px) {
  .page figure {
    grid-template-columns: 1fr;
    gap: 12px;
    padding: 14px;
  }
  .figure-row,
  .figure-row.three {
    grid-template-columns: 1fr;
  }
}

/* 醒目折叠卡片 */
.page details {
  margin: 14px 0 18px;
  border: 1.5px solid #cfdbe9;
  border-radius: 9px;
  background: #f8fbfe;
  overflow: hidden;
}
.page details[data-kind="brief"] { border-color: #c5dff0; background: #f4faff; }
.page details[data-kind="full"]  { border-color: #d7cde9; background: #faf8fe; }
.page details[data-kind="extra"] { border-color: #d6dcd3; background: #f8faf8; }
.page details > summary {
  list-style: none;
  cursor: pointer;
  font-family: var(--sans);
  font-size: 0.86em;
  font-weight: 700;
  color: #155885;
  padding: 11px 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  user-select: none;
  background: rgba(255, 255, 255, 0.55);
}
.page details[data-kind="full"] > summary { color: #593987; }
.page details[data-kind="extra"] > summary { color: #19694a; }
.page details > summary::-webkit-details-marker { display: none; }
.page details > summary::before {
  content: "▸";
  display: inline-block;
  font-size: 0.92em;
  transition: transform 0.15s ease;
}
.page details[open] > summary { border-bottom: 1px solid rgba(180, 195, 215, 0.55); }
.page details[open] > summary::before { transform: rotate(90deg); }
.page details > .det-inner { padding: 14px 18px 16px; }
.page details > .det-inner > :first-child { margin-top: 0; }
.page details > .det-inner > :last-child { margin-bottom: 0; }

/* 页脚 */
.page footer {
  margin-top: 54px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
  font-family: var(--sans);
  font-size: 0.76em;
  color: var(--muted);
  line-height: 1.75;
}

@media (any-pointer: coarse), (max-width: 1240px) {
  .page details > summary {
    min-height: 44px;
    padding: 11px 16px;
    font-size: 0.88em;
  }
}
@media (max-width: 900px) {
  .block { padding: 15px 16px 17px; margin: 18px 0; }
  .page details > .det-inner { padding: 12px 14px 14px; }
}
@media (max-width: 600px) {
  .block { padding: 13px 13px 15px; border-left-width: 4px; }
  .block-title { font-size: 0.90em; }
  table.clean th, table.clean td { padding: 8px 9px; min-width: 68px; }
}
@media print {
  .block, .legend span, .blk-tag, .step-tag, table.clean th {
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  .page details { break-inside: avoid; }
}
"""

STEP_TAG_PATTERNS = [
    (re.compile(r"^(思路[。：:]?)$"), "tag-idea"),
    (re.compile(r"^(解[。：:]?)$"), "tag-sol"),
    (re.compile(r"^(证明[。：:]?)$"), "tag-proof"),
    (re.compile(r"^(检验[。：:]?)$"), "tag-chk"),
    (re.compile(r"^((?:得分步骤|评分要点|考点).*)$"), "tag-score"),
]

COMBINING_ACCENT_MAP = {
    "\u0303": "\u02dc",  # combining tilde -> small tilde ˜
    "\u0302": "\u02c6",  # combining circumflex -> modifier circumflex ˆ
    "\u0307": "\u02d9",  # combining dot above -> dot above ˙
    "\u0308": "\u00a8",  # combining diaeresis -> diaeresis ¨
    "\u0304": "\u00af",  # combining macron -> macron ¯
    "\u20d7": "\u2192",  # combining right arrow above -> →
}
SPACING_ACCENTS = {"\u2192", "\u2190", "\u2194", "\u203e", "\u00af", "\u02dc", "\u02c6", "\u02d9", "\u00a8", "\u23de"}
NON_STRETCH_ACCENTS = {"\u02dc", "\u02c6", "\u02d9", "\u00a8"}
PRIME_CHARS = {"\u2032", "\u2033", "\u2034", "'"}


def _probe_image_dims(img_path: Path) -> tuple[int, int] | None:
    if not img_path.is_file():
        return None
    ext = img_path.suffix.lower()
    if ext == ".svg":
        try:
            head = img_path.read_text(encoding="utf-8", errors="ignore")[:2048]
            mw = re.search(r'\bwidth=["\']([0-9.]+)', head)
            mh = re.search(r'\bheight=["\']([0-9.]+)', head)
            if mw and mh:
                return max(1, round(float(mw.group(1)))), max(1, round(float(mh.group(1))))
            mv = re.search(r'\bviewBox=["\'][\d.\-]+\s+[\d.\-]+\s+([0-9.]+)\s+([0-9.]+)', head)
            if mv:
                return max(1, round(float(mv.group(1)))), max(1, round(float(mv.group(2))))
        except Exception:
            return None
        return None
    try:
        from PIL import Image
        with Image.open(img_path) as im:
            return im.size
    except Exception:
        return None


def _estimate_chapter_height(h2, body_nodes) -> int:
    text_len = len(re.sub(r"\s+", "", h2.get_text()))
    imgs = 0
    disp_math = 0
    blocks = 1
    for n in body_nodes:
        if isinstance(n, NavigableString):
            text_len += len(re.sub(r"\s+", "", str(n)))
            continue
        if not getattr(n, "name", None):
            continue
        t = len(re.sub(r"\s+", "", n.get_text()))
        for ann in n.find_all("annotation"):
            t -= len(re.sub(r"\s+", "", ann.get_text()))
        text_len += max(0, t)
        imgs += len(n.find_all("img")) + (1 if n.name == "img" else 0)
        disp_math += len(n.find_all("math", attrs={"display": "block"}))
        blocks += len(n.find_all(["p", "li", "tr", "h3", "h4", "summary", "figcaption"])) + 1
    est = int(round(0.75 * text_len + 360 * imgs + 28 * disp_math + 24 * blocks))
    return max(600, min(60000, est))


def enhance_body(draft_html: str, asset_prefix: str = "资源", asset_root: Path | None = None,
                 *, transfer: bool = False, qiyan: bool = False) -> tuple[str, str, str, dict]:
    soup = BeautifulSoup(draft_html, "html.parser")
    main = soup.main
    if main is None:
        raise RuntimeError("底稿中未找到 <main>")

    stats = {
        "stretchy_wrapped": 0,
        "bare_wrapped": 0,
        "accents_normalized": 0,
        "primes_restored": 0,
        "blocks": 0,
        "details": 0,
        "figures": 0,
    }

    # 1. 移除旧版 utility 顶栏
    for u in main.select(".utility"):
        u.decompose()

    # 2. 标题下的加粗来源行增加独立类
    h1 = main.find("h1")
    if h1:
        p_lead = h1.find_next_sibling("p")
        if p_lead and p_lead.strong:
            p_lead["class"] = (p_lead.get("class") or []) + ["course-lead-line"]

    # 3. 标记练习块并拆离彩色前缀徽标 .blk-tag
    for blk in main.select("div.block"):
        stats["blocks"] += 1
        tt = blk.find(class_="block-title")
        if not tt:
            continue
        raw_txt = re.sub(r"\s+", " ", tt.get_text(" ")).strip()
        if raw_txt.startswith("练习"):
            blk["class"] = list(dict.fromkeys((blk.get("class") or []) + ["practice-card"]))
        for tag in list(tt.find_all(["p", "strong"], recursive=False)):
            tag.unwrap()
        for tag in list(tt.find_all("strong", recursive=False)):
            tag.unwrap()
        first_node = tt.contents[0] if tt.contents else None
        if isinstance(first_node, NavigableString):
            m = re.match(r"^\s*((?:例|变式|定义|定理|结论|习题|练习|易错)\s*\d*(?:\.\d+)?)\s*·\s*(.*)$", str(first_node), re.S)
            if m:
                tag_txt, rest_txt = m.group(1).strip(), m.group(2)
                tag_span = soup.new_tag("span", attrs={"class": "blk-tag"})
                tag_span.string = tag_txt
                name_span = soup.new_tag("span", attrs={"class": "blk-name"})
                if rest_txt:
                    name_span.append(NavigableString(rest_txt))
                for sibling in list(tt.contents[1:]):
                    name_span.append(sibling.extract())
                tt.clear()
                tt.append(tag_span)
                tt.append(name_span)

    # 4. 为 思路 / 解 / 证明 / 检验 / 得分步骤 / 评分要点 / 考点 加上步骤胶囊
    for st in main.find_all("strong"):
        if st.find("math") or st.find_parent(class_="block-title") or st.find_parent("summary"):
            continue
        txt = re.sub(r"\s+", " ", st.get_text(" ")).strip()
        for pat, cls in STEP_TAG_PATTERNS:
            if pat.match(txt):
                st["class"] = list(dict.fromkeys((st.get("class") or []) + ["step-tag", cls]))
                break

    # 4b. MathML 净化 Pass 1：拉伸括号/求值竖线外包 <mrow>（防止 MathML Core 括号不对称）
    for script_tag in main.find_all(["msubsup", "msub", "msup"]):
        el_children = [c for c in script_tag.children if getattr(c, "name", None)]
        if not el_children:
            continue
        base = el_children[0]
        if base.name == "mo" and (base.has_attr("minsize") or base.has_attr("maxsize")):
            base.wrap(soup.new_tag("mrow"))
            stats["stretchy_wrapped"] += 1

    # 4c. MathML 净化 Pass 2：补齐全部裸露 <math display="block"> 的 .display.math 容器
    for m_el in list(main.find_all("math", attrs={"display": "block"})):
        if m_el.find_parent(class_="display"):
            continue
        m_el.wrap(soup.new_tag("span", attrs={"class": ["math", "display"]}))
        stats["bare_wrapped"] += 1

    # 4d. MathML 净化 Pass 3：组合变音符（U+0303/U+20D7 等）转标准间距重音，
    # 并为全部数学重音符（含物理矢量箭头 \vec →）补齐 accent="true"
    for mv in main.find_all("mover"):
        el_children = [c for c in mv.children if getattr(c, "name", None)]
        if len(el_children) != 2:
            continue
        acc_el = el_children[1]
        if acc_el.name == "mo":
            acc_txt = acc_el.get_text()
            if acc_txt in COMBINING_ACCENT_MAP:
                new_ch = COMBINING_ACCENT_MAP[acc_txt]
                acc_el.string = new_ch
                if new_ch in NON_STRETCH_ACCENTS:
                    acc_el["stretchy"] = "false"
                mv["accent"] = "true"
                stats["accents_normalized"] += 1
            elif acc_txt in SPACING_ACCENTS and mv.get("accent") != "true":
                mv["accent"] = "true"
                stats["accents_normalized"] += 1

    # 4e. MathML 净化 Pass 4：修复 Pandoc texmath 将下标导数撇号误压入下标的 bug
    for msub in list(main.find_all("msub")):
        ch = [c for c in msub.children if getattr(c, "name", None)]
        if len(ch) == 2 and ch[1].name == "msup":
            sup_ch = [c for c in ch[1].children if getattr(c, "name", None)]
            if (
                len(sup_ch) == 2
                and sup_ch[1].name == "mo"
                and sup_ch[1].get_text()
                and set(sup_ch[1].get_text()) <= PRIME_CHARS
            ):
                msubsup = soup.new_tag("msubsup")
                msubsup.append(ch[0].extract())
                msubsup.append(sup_ch[0].extract())
                msubsup.append(sup_ch[1].extract())
                msub.replace_with(msubsup)
                stats["primes_restored"] += 1

    # 5. 所有 table 包裹 .tbl-wrap 并赋 class="clean"
    for tbl in list(main.find_all("table")):
        if tbl.parent and "tbl-wrap" in (tbl.parent.get("class") or []):
            continue
        tbl["class"] = list(dict.fromkeys((tbl.get("class") or []) + ["clean"]))
        tbl.wrap(soup.new_tag("div", attrs={"class": "tbl-wrap"}))

    # 6. 所有 <details> 分类并包裹内容体 .det-inner
    for det in main.find_all("details"):
        stats["details"] += 1
        sm = det.find("summary")
        sm_txt = re.sub(r"\s+", " ", sm.get_text(" ")).strip() if sm else ""
        if transfer and det.find_parent(class_="transfer-task"):
            det.attrs.pop("open", None)
            det["data-kind"] = "brief" if sm_txt.startswith("提示") else "full"
        elif qiyan or (transfer and sm_txt.startswith("推导")):
            reason = "reason" in det.get("class", []) or (not qiyan and sm_txt.startswith("推导"))
            det["data-kind"] = "brief" if reason else "extra"
            if qiyan and reason:
                det["open"] = ""
            else:
                det.attrs.pop("open", None)
        elif sm_txt in ("解析", "核对") or sm_txt.startswith("提示"):
            det["data-kind"] = "brief"
        elif sm_txt == "解答":
            det["data-kind"] = "full"
        else:
            det["data-kind"] = "extra"
        if sm:
            inner = soup.new_tag("div", attrs={"class": "det-inner"})
            for sib in list(sm.next_siblings):
                inner.append(sib.extract())
            det.append(inner)

    stats["figures"] = len(main.find_all("figure"))
    # 为所有图片注入 loading="lazy" decoding="async" 与真实宽高（零首屏抢带宽、零 CLS）
    for img in main.find_all("img"):
        src = img.get("src", "")
        if not img.get("loading"):
            img["loading"] = "lazy"
        if not img.get("decoding"):
            img["decoding"] = "async"
        if asset_root and src and not src.startswith(("http://", "https://", "data:")):
            dims = _probe_image_dims((asset_root / src).resolve())
            if dims:
                if not img.get("width"):
                    img["width"] = str(dims[0])
                if not img.get("height"):
                    img["height"] = str(dims[1])
        # 若输出位于项目子目录，同步改写正文中相对路径 资源/...
        if asset_prefix and asset_prefix != "资源" and src.startswith("资源/"):
            prefix_clean = asset_prefix.rstrip("/")
            img["src"] = f"{prefix_clean}/{src[3:]}"

    # 6b. 书刊级三层标题结构美化
    for h2_el in main.find_all("h2"):
        full_t = re.sub(r"\s+", " ", h2_el.get_text(" ")).strip()
        m = re.match(r"^(\d+)\s+(.+)$", full_t)
        if m and not h2_el.find("math"):
            num, title_rest = m.group(1), m.group(2)
            h2_el.clear()
            kicker = soup.new_tag("span", attrs={"class": "u-kicker"})
            kicker.string = f"UNIT {int(num):02d} · 第 {num} 单元"
            h2_el.append(kicker)
            h2_el.append(NavigableString(title_rest))

    for h3_el in main.find_all("h3"):
        first_node = h3_el.contents[0] if h3_el.contents else None
        if isinstance(first_node, NavigableString):
            m = re.match(r"^\s*(\d+\.\d+|P\d+|C)\s+(.+)$", str(first_node), re.S)
            if m:
                num, rest = m.group(1), m.group(2)
                num_span = soup.new_tag("span", attrs={"class": "sec-num"})
                num_span.string = num
                txt_span = soup.new_tag("span", attrs={"class": "sec-txt"})
                txt_span.append(NavigableString(rest))
                for sib in list(h3_el.contents[1:]):
                    txt_span.append(sib.extract())
                h3_el.clear()
                h3_el.append(num_span)
                h3_el.append(txt_span)

    for h4_el in main.find_all("h4"):
        first_node = h4_el.contents[0] if h4_el.contents else None
        if isinstance(first_node, NavigableString):
            m = re.match(r"^\s*(习题\s*\d+)\s*·\s*(.+)$", str(first_node), re.S)
            if m:
                num, rest = m.group(1).strip(), m.group(2)
                num_span = soup.new_tag("span", attrs={"class": "ex-num"})
                num_span.string = num
                txt_span = soup.new_tag("span", attrs={"class": "ex-txt"})
                txt_span.append(NavigableString(rest))
                for sib in list(h4_el.contents[1:]):
                    txt_span.append(sib.extract())
                h4_el.clear()
                h4_el.append(num_span)
                h4_el.append(txt_span)

    # 7. 构建左侧可折叠分组目录，按 h2 切分为 <article class="chapter">
    toc_parts = []
    pre_nodes, chapters, footer_nodes = [], [], []
    cur_ch = None
    for node in list(main.children):
        name = getattr(node, "name", None)
        if name == "footer":
            footer_nodes.append(node)
            continue
        if name == "h2":
            cur_ch = (node, [])
            chapters.append(cur_ch)
        elif cur_ch is None:
            pre_nodes.append(node)
        else:
            cur_ch[1].append(node)

    routes = main.find("nav", id="study-routes") if transfer else None
    if routes and (first := routes.get("data-first")):
        for index, (heading, _) in enumerate(chapters):
            if heading.get("id") == first:
                chapters.insert(0, chapters.pop(index))
                break
        else:
            raise ValueError(f"study-routes 的 data-first 未指向二级标题：{first}")

    new_main_parts = [str(n) for n in pre_nodes]
    first_crumb = "学习路线"
    for idx, (h2, body_nodes) in enumerate(chapters):
        h2_id = h2.get("id") or f"unit-{idx}"
        h2["id"] = h2_id
        kicker_el = h2.find(class_="u-kicker")
        if kicker_el:
            km = re.search(r"第\s*(\d+)\s*单元", kicker_el.get_text())
            rest_txt = "".join(
                str(c) if isinstance(c, NavigableString) else c.get_text(" ")
                for c in h2.contents if c is not kicker_el
            )
            h2_title = re.sub(r"\s+", " ", (f"{km.group(1)} " if km else "") + rest_txt).strip()
        else:
            h2_title = re.sub(r"\s+", " ", h2.get_text(" ")).strip()
        if idx == 0:
            first_crumb = h2_title

        h3s = [n for n in body_nodes if getattr(n, "name", None) == "h3" and n.get("id")]
        if h3s:
            sub_links = "\n".join(
                f'      <a class="sub" href="#{html.escape(h3["id"])}">{html.escape(" ".join(h3.get_text(" ").split()))}</a>'
                for h3 in h3s
            )
            open_cls = " open" if idx <= 1 else ""
            toc_parts.append(
                f'  <div class="toc-group{open_cls}">\n'
                f'    <div class="toc-g-head">\n'
                f'      <a class="toc-ch" href="#{html.escape(h2_id)}">{html.escape(h2_title)}</a>\n'
                f'      <button class="toc-tgl" type="button" aria-label="展开或收起子节">▾</button>\n'
                f'    </div>\n'
                f'    <div class="toc-g-body">\n{sub_links}\n    </div>\n'
                f'  </div>'
            )
        else:
            toc_parts.append(f'  <a href="#{html.escape(h2_id)}">{html.escape(h2_title)}</a>')

        inner_html = str(h2) + "\n" + "".join(str(n) for n in body_nodes)
        est_h = _estimate_chapter_height(h2, body_nodes)
        new_main_parts.append(
            f'<article class="chapter" data-ch-title="{html.escape(h2_title)}" style="contain-intrinsic-size:auto {est_h}px">\n{inner_html}\n</article>'
        )

    for fn in footer_nodes:
        new_main_parts.append(str(fn))

    # 8. HTML5 MathML 冗余属性清理（HTML5 解析器自动识别 <math> 命名空间且默认 display="inline"，
    #    去除 xmlns 与 display="inline" 零视觉变化、保留全部 <annotation> 以支持 LaTeX 复制与门禁反查）
    body_out = "\n".join(new_main_parts)
    body_out = body_out.replace(' xmlns="http://www.w3.org/1998/Math/MathML"', "")
    body_out = body_out.replace('<math display="inline">', "<math>")
    body_out = body_out.replace('<math display="inline" ', "<math ")
    return body_out, "\n".join(toc_parts), first_crumb, stats


def build_hybrid(
    draft_path: Path,
    out_path: Path,
    title: str,
    course: str,
    asset_prefix: str = "资源",
    cjk_font: str = "",
    latin_font_dir: str = "",
    home_href: str = "开始阅读.html",
    shell_path: Path = DEFAULT_SHELL,
    asset_root: Path | None = None,
    transfer: bool = False,
    teaching_style: str = "",
) -> dict:
    qiyan = teaching_style == "qiyan-v1"
    transfer = transfer or qiyan
    shell = shell_path.read_text(encoding="utf-8")
    draft_html = draft_path.read_text(encoding="utf-8")
    body_html, toc_html, first_crumb, stats = enhance_body(
        draft_html, asset_prefix=asset_prefix, asset_root=asset_root or out_path.parent,
        transfer=transfer, qiyan=qiyan,
    )

    # 先处理路径占位符，避免其右花括号被当作 @font-face 的结束符。
    shell = shell.replace("{{ASSET_PREFIX}}/物理字体", latin_font_dir.rstrip("/"))
    if not latin_font_dir:
        shell = re.sub(r'@font-face\s*\{[^}]*font-family:\s*"Anthropic (?:Serif|Sans)"[^}]*\}\s*', "", shell)

    if cjk_font:
        cjk_face = (
            '@font-face {\n'
            '  font-family: "Lecture Song";\n'
            f'  src: url("{cjk_font}") format("woff2");\n'
            '  font-weight: 200 900;\n'
            '  font-display: swap;\n'
            '}'
        )
        cjk_stack = '"Lecture Song", '
    else:
        cjk_face = ""
        cjk_stack = ""

    extra_css = (
        HYBRID_EXTRA_CSS_TEMPLATE
        .replace("{{CJK_FONT_FACE}}", cjk_face)
        .replace("{{CJK_FONT_STACK}}", cjk_stack)
    )

    page = shell.replace("{{TITLE}}", html.escape(title))
    page = page.replace("{{ASSET_PREFIX}}", asset_prefix)
    crumb_html = (
        f'<a class="crumb-home" href="{html.escape(home_href)}">← 课程讲义</a> · {html.escape(course)}'
        if home_href
        else html.escape(course)
    )
    page = page.replace("{{CRUMB_COURSE}}", crumb_html)
    page = page.replace("{{CRUMB_CURRENT}}", html.escape(first_crumb))
    page = page.replace("{{TOC_HTML}}", toc_html)
    page = page.replace("{{BODY_HTML}}", body_html)
    page = page.replace("{{SYMBOLS_JSON}}", "{}")
    page = page.replace("</style>", extra_css + "\n</style>", 1)

    old_mode_seg = """      <div class="mode-seg" role="tablist" aria-label="展开程度">
        <button class="mode-btn active" data-m="exam" type="button">考场速通</button>
        <button class="mode-btn" data-m="std" type="button">标准</button>
        <button class="mode-btn" data-m="deep" type="button">深入理解</button>
      </div>"""
    new_mode_seg = """      <div class="mode-seg" role="tablist" aria-label="折叠展开程度">
        <button class="mode-btn active" data-m="exam" type="button" title="收起全部习题解析与拓展">练习收起</button>
        <button class="mode-btn" data-m="std" type="button" title="展开全部解析与提示，保留详答折叠">展开解析</button>
        <button class="mode-btn" data-m="deep" type="button" title="展开全部解答、更多真题与课本习题">全部展开</button>
      </div>"""
    if transfer:
        assets = SKILL_ROOT / "assets"
        styles = '<style>' + (assets / 'transfer.css').read_text(encoding='utf-8') + '</style>'
        if qiyan:
            styles += '\n<style id="qiyan-v1">' + (assets / 'qiyan-v1.css').read_text(encoding='utf-8') + '</style>'
        page = page.replace('</head>', styles + '\n</head>', 1)
        labels = ('速览', '顺读', '细算') if qiyan else ('收起推导', '看推导', '全文展开')
        initial = 'std' if qiyan else 'exam'
        buttons = []
        for mode, label, tip in zip(('exam', 'std', 'deep'), labels,
                                    ('收起补充推导与练习答案', '展开主要推演', '补全演算与反例，不打开练习答案')):
            active = ' active' if mode == initial else ''
            buttons.append(f'<button class="mode-btn{active}" data-m="{mode}" type="button" title="{tip}">{label}</button>')
        new_mode_seg = '<div class="mode-seg" role="group" aria-label="折叠展开程度">' + ''.join(buttons) + '</div>'
        page = page.replace("setMode('exam', true);", f"setMode('{initial}', true);")

    assert old_mode_seg in page, "shell 模板缺少 mode-seg 片段"
    page = page.replace(old_mode_seg, new_mode_seg, 1)

    page = page.replace(
        "const ANCHOR_BLOCK_SEL = 'main h1, main h2, main h3, main p, main li, main .lc-step, main table.clean tr, main .pitfall, main .eq-display, main .eq-box, main figure.pic, main .fig-wrap';",
        "const ANCHOR_BLOCK_SEL = 'main h1, main h2, main h3, main h4, main .block-title, main p, main li, main table.clean tr, main .display.math, main figure, main details > summary';",
        1,
    )
    page = page.replace(
        """const SPOT_SELECTOR = [
  '.ch-intro', '.notation-bar', '.lc-step', '.flow', '.eq-box',
  'table.clean tbody tr', '.rule-box > p', '.eg-box li', '.eg-box > p',
  '.pitfall', '.drill', '.ex > p', '.ex .step', '.practice > p',
  '.det-body > p', '.det-body li', '.fold-body > p', '.fold-body li',
  'section > p', 'section > ul > li', 'section > ol > li'
].join(',');""",
        """const SPOT_SELECTOR = [
  '.block > p', '.block li', '.block .display.math',
  'table.clean tbody tr', 'details[open] .det-inner > p', 'details[open] .det-inner li',
  'article.chapter > p', 'article.chapter > ul > li', 'article.chapter > ol > li',
  'article.chapter > blockquote'
].join(',');""",
        1,
    )

    old_set_mode = """  root.querySelectorAll('.fold').forEach(f => {
    const need = rank[f.dataset.min || 'std'] || 2;
    f.classList.toggle('open', r >= need);
  });"""
    new_set_mode = """  root.querySelectorAll('.fold').forEach(f => {
    const need = rank[f.dataset.min || 'std'] || 2;
    f.classList.toggle('open', r >= need);
  });
  const detScope = root === document ? document.querySelectorAll('main details') : root.querySelectorAll('details');
  detScope.forEach(d => {
    const k = d.dataset.kind || 'extra';
    if (m === 'exam') d.open = false;
    else if (m === 'std') d.open = (k === 'brief');
    else d.open = true;
  });"""
    if transfer:
        new_set_mode = new_set_mode.replace("    const k =", "    if (m !== 'exam' && d.closest('.transfer-task')) return;\n    const k =")
    assert old_set_mode in page, "shell 模板缺少 applyModeToRoot 片段"
    page = page.replace(old_set_mode, new_set_mode, 1)

    page = page.replace(
        "const img = e.target.closest('figure.pic img');",
        "const img = e.target.closest('main figure img');",
        1,
    )
    page = page.replace(
        "const cap = img.parentElement.querySelector('figcaption');",
        "const cap = img.closest('figure') ? img.closest('figure').querySelector('figcaption') : null;",
        1,
    )
    page = page.replace(
        "if (cur.classList && cur.classList.contains('fold')) cur.classList.add('open');",
        "if (cur.classList && cur.classList.contains('fold')) cur.classList.add('open');\n    if (cur.tagName === 'DETAILS') cur.open = true;",
        1,
    )

    extra_js = r"""<script>
// 10. 展示型公式自动矢量防裁切（读写严格分批 + IntersectionObserver 按可见章节懒适配，零布局抖动）
(function() {
  const MIN_SCALE = 0.72;
  const BASE_EM = 1.07;
  let fitGen = 1;
  const visibleChapters = new Set();

  function syncScrollHint(box) {
    if (!box.classList.contains('is-scrollable')) return;
    const atEnd = box.scrollLeft + box.clientWidth >= box.scrollWidth - 4;
    box.classList.toggle('scrolled-end', atEnd);
  }

  function fitBoxesBatched(boxes) {
    const active = [];
    for (const box of boxes) {
      if (box.offsetParent === null) continue;
      const m = box.querySelector('math[display="block"]');
      if (!m) continue;
      active.push({ box, m });
    }
    if (!active.length) return;
    // Phase 1 (WRITE): 一次性清除旧缩放与滚动提示类
    for (const it of active) {
      if (it.m.style.fontSize) it.m.style.fontSize = '';
      it.box.classList.remove('is-scrollable', 'scrolled-end');
    }
    // Phase 2 (READ): 单次统一测量容器宽度与公式自然宽度
    const toScale = [];
    for (const it of active) {
      const cw = it.box.clientWidth - 10;
      if (cw <= 40) continue;
      const mw = Math.max(it.m.getBoundingClientRect().width, it.m.scrollWidth || 0);
      if (mw > cw + 1) {
        const scale = Math.max(MIN_SCALE, (cw / mw) * 0.98);
        toScale.push({ box: it.box, m: it.m, cw, scale });
      }
    }
    if (!toScale.length) return;
    // Phase 3 (WRITE): 一次性写入缩小的字号
    for (const it of toScale) {
      it.m.style.fontSize = (BASE_EM * it.scale).toFixed(3) + 'em';
    }
    // Phase 4 (READ): 仅对被缩放过的少量公式做一次复测
    const scrollable = [];
    for (const it of toScale) {
      const mw2 = Math.max(it.m.getBoundingClientRect().width, it.m.scrollWidth || 0);
      if (mw2 > it.cw + 2) scrollable.push(it.box);
    }
    // Phase 5 (WRITE): 标记仍需横滑的极宽公式
    for (const box of scrollable) {
      box.classList.add('is-scrollable');
      syncScrollHint(box);
    }
  }

  function fitChapter(ch) {
    if (!ch || ch.classList.contains('ch-lazy') || ch._fitGen === fitGen) return;
    ch._fitGen = fitGen;
    fitBoxesBatched(ch.querySelectorAll('.display.math'));
  }

  function fitVisibleChapters() {
    if (visibleChapters.size) {
      for (const ch of visibleChapters) fitChapter(ch);
    } else {
      const chs = document.querySelectorAll('main article.chapter');
      if (chs.length) {
        fitChapter(chs[0]);
        if (chs[1]) fitChapter(chs[1]);
      } else {
        fitBoxesBatched(document.querySelectorAll('main .display.math'));
      }
    }
  }

  // 显式调用 window.fitDisplayMath()（如门禁全页校验或打印前）对全书做一次分批适配；带 root 则只适配局部
  window.fitDisplayMath = function(root) {
    if (root) {
      fitBoxesBatched(root.querySelectorAll('.display.math'));
      return;
    }
    document.documentElement.classList.add('cv-off');
    document.querySelectorAll('main img[loading="lazy"]').forEach(img => { img.loading = 'eager'; });
    fitGen++;
    fitBoxesBatched(document.querySelectorAll('main .display.math'));
    document.querySelectorAll('main article.chapter').forEach(ch => { ch._fitGen = fitGen; });
  };
  window.__fitChapterNow = function(ch) {
    if (!ch) return;
    ch._fitGen = 0;
    fitChapter(ch);
  };

  let fitTimer = 0;
  function scheduleFitVisible(bumpGen) {
    if (bumpGen) fitGen++;
    if (fitTimer) cancelAnimationFrame(fitTimer);
    fitTimer = requestAnimationFrame(() => {
      fitTimer = 0;
      fitVisibleChapters();
    });
  }

  const mainEl = document.querySelector('main');
  if (mainEl) {
    mainEl.addEventListener('scroll', e => {
      if (e.target && e.target.classList && e.target.classList.contains('display')) {
        syncScrollHint(e.target);
      }
    }, { passive: true, capture: true });
    mainEl.addEventListener('toggle', e => {
      const d = e.target;
      if (d && d.tagName === 'DETAILS' && d.open) {
        requestAnimationFrame(() => fitBoxesBatched(d.querySelectorAll('.display.math')));
      }
    }, true);
  }

  let io = null;
  if (typeof IntersectionObserver !== 'undefined') {
    io = new IntersectionObserver(entries => {
      for (const entry of entries) {
        const ch = entry.target;
        if (entry.isIntersecting) {
          visibleChapters.add(ch);
          fitChapter(ch);
        } else {
          visibleChapters.delete(ch);
        }
      }
    }, { rootMargin: '900px 0px' });
    document.querySelectorAll('main article.chapter').forEach(ch => io.observe(ch));
  }
  window.__fitObserveChapter = ch => { if (io && ch) io.observe(ch); };

  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(() => scheduleFitVisible(true));
  }
  scheduleFitVisible(false);

  window.addEventListener('resize', () => {
    if (typeof isPinching !== 'undefined' && isPinching) return;
    if (window.visualViewport && window.visualViewport.scale > 1.02) return;
    scheduleFitVisible(true);
  }, { passive: true });
  window.addEventListener('beforeprint', () => {
    document.documentElement.classList.add('cv-off');
  });
  if (window.v3Hooks && window.v3Hooks.onMode) {
    window.v3Hooks.onMode.push(() => scheduleFitVisible(true));
  }
  document.querySelectorAll('[data-fsize-opt], [data-crowd-opt], #tocPin').forEach(btn => {
    btn.addEventListener('click', () => {
      withScrollLock(() => {
        fitGen++;
        fitVisibleChapters();
      });
    });
  });
})();
</script>"""
    if transfer:
        extra_js += '\n<script>' + (assets / 'transfer.js').read_text(encoding='utf-8') + '</script>'
    page = page.replace("{{EXTRA_SCRIPT}}", extra_js)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8")
    return {
        "output": str(out_path),
        "bytes": len(page.encode("utf-8")),
        "title": title,
        "course": course,
        "cjk_font": cjk_font or None,
        "math_fixes": {
            "stretchy_wrapped": stats["stretchy_wrapped"],
            "bare_wrapped": stats["bare_wrapped"],
            "accents_normalized": stats["accents_normalized"],
            "primes_restored": stats["primes_restored"],
        },
        "blocks": stats["blocks"],
        "details": stats["details"],
        "figures": stats["figures"],
    }


def main():
    ap = argparse.ArgumentParser(description="构建 v4 Hybrid 响应式讲义页面")
    ap.add_argument("input", help="课程构建配置 .json 或底稿 .html")
    ap.add_argument("output", nargs="?", help="输出 HTML 路径（传 JSON 时默认写至项目根目录同名文件）")
    ap.add_argument("--title", help="页面 <title>")
    ap.add_argument("--course", help="顶栏面包屑课程名")
    ap.add_argument("--cjkfont", help="中文字体子集相对路径")
    ap.add_argument("--shell", help="自定义 shell 模板路径")
    args = ap.parse_args()

    inp = Path(args.input).resolve()
    shell_path = Path(args.shell).resolve() if args.shell else DEFAULT_SHELL

    cfg = {}
    if inp.suffix.lower() == ".json":
        cfg = json.loads(inp.read_text(encoding="utf-8"))
        cfg_dir = inp.parent
        root_dir = (cfg_dir / cfg.get("root", "../..")).resolve()
        draft_path = (cfg_dir / cfg["output"]).resolve()
        out_path = Path(args.output).resolve() if args.output else (root_dir / cfg.get("hybrid_output", draft_path.name)).resolve()
        title = args.title or cfg.get("pagetitle") or draft_path.stem
        course = args.course or cfg.get("course") or re.sub(r"^\d+\s+", "", draft_path.stem)
        try:
            out_path.relative_to(root_dir)
            in_root = True
        except ValueError:
            in_root = False
        if in_root:
            rel_assets = Path(os.path.relpath(root_dir / "资源", out_path.parent)).as_posix()
            home_file = root_dir / "开始阅读.html"
            rel_home = Path(os.path.relpath(home_file, out_path.parent)).as_posix() if home_file.exists() else ""
        else:
            # 输出在项目目录之外（如 /tmp 预览）：避免 relpath 泄漏 /Users/<user>/，使用本地同级 资源/ 软链或默认相对路径
            local_assets = out_path.parent / "资源"
            if not local_assets.exists() and (root_dir / "资源").is_dir():
                try:
                    local_assets.symlink_to(root_dir / "资源")
                except OSError:
                    pass
            rel_assets = "资源"
            rel_home = ""
        cjk_rel = args.cjkfont if args.cjkfont is not None else cfg.get("cjkfont", "")
        if cjk_rel:
            cjk_abs = root_dir / cjk_rel
            if cjk_abs.exists():
                if in_root:
                    cjk_font = Path(os.path.relpath(cjk_abs, out_path.parent)).as_posix()
                elif cjk_rel.startswith("资源/"):
                    cjk_font = cjk_rel
                else:
                    cjk_font = ""
            else:
                cjk_font = ""
        else:
            cjk_font = ""
        latin_rel = cfg.get("latinfontdir", "资源/物理字体")
        latin_font_dir = ""
        if latin_rel:
            latin_abs = root_dir / latin_rel
            if (latin_abs / "AnthropicSerif.woff2").exists():
                if in_root:
                    latin_font_dir = Path(os.path.relpath(latin_abs, out_path.parent)).as_posix()
                elif latin_rel.startswith("资源/"):
                    latin_font_dir = latin_rel
    else:
        draft_path = inp
        if not args.output:
            ap.error("直接传底稿 HTML 时必须提供输出路径")
        out_path = Path(args.output).resolve()
        title = args.title or out_path.stem
        course = args.course or re.sub(r"^\d+\s+", "", out_path.stem)
        rel_assets = "资源"
        rel_home = ""
        cjk_font = args.cjkfont or ""
        latin_font_dir = "资源/物理字体" if (out_path.parent / "资源/物理字体/AnthropicSerif.woff2").exists() else ""

    res = build_hybrid(
        draft_path=draft_path,
        out_path=out_path,
        title=title,
        course=course,
        asset_prefix=rel_assets,
        cjk_font=cjk_font,
        latin_font_dir=latin_font_dir,
        home_href=rel_home,
        shell_path=shell_path,
        transfer=cfg.get("transfer", False),
        teaching_style=cfg.get("teaching_style", ""),
        asset_root=root_dir if inp.suffix.lower() == ".json" else out_path.parent,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

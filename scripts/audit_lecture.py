#!/usr/bin/env python3
"""通用讲义全自动门禁验收器（v4 Hybrid + v2 兼容）。

将结构画像对齐、覆盖表核对、MathML Core 静态净化检验、隐私拦截与 Playwright 四视口实测
（含超宽公式自动反查 Markdown 源稿行号、交互回归与抽样截图）合一，一次跑完、全项 PASS 才可交付。

用法：
  python3 audit_lecture.py "06 偏微分方程.html" \
      --config "pipeline/configs/偏微构建配置.json" \
      --record "docs/courses/06 偏微制作记录.md" \
      --browser \
      --shots /tmp/qa_shots \
      --report checks/reports/06-pde-audit.json
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from bs4 import BeautifulSoup

if __package__:
    from . import coverage_check, format_check, section_check
    from .qiyan import slice_text
else:
    import coverage_check, format_check, section_check
    from qiyan import slice_text

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
BASELINE_PATH = SKILL_ROOT / "references" / "baseline-profiles.json"

META_PEDAGOGY_PATTERNS = [
    "认知负荷", "孤立要素", "脚手架消退", "专长反转", "STAGE 01", "STAGE 02",
    "L1 直觉骨架", "对比原版", "传统教材往往", "Lamport", "Sweller", "Mayer", "ScholarPhi",
]
LAZY_JUMP_RE = re.compile(r"(?:易得|显然可得|不难验证|不难看出|不难证明|读者自证|留给读者|同理可得)")
COMBINING_ACCENTS = {"\u0303", "\u0302", "\u0307", "\u0308", "\u0304"}
PRIME_CHARS = {"\u2032", "\u2033", "\u2034", "'"}
PRIVACY_PATTERNS = [
    (re.compile(r"/Users/[A-Za-z0-9._-]+/"), "macOS 本机绝对路径"),
    (re.compile(r"/home/[A-Za-z0-9._-]+/"), "Linux 本机绝对路径"),
    (re.compile(r"C:\\\\Users\\\\[A-Za-z0-9._-]+\\\\"), "Windows 本机绝对路径"),
    (re.compile(r"\b32[0-9]{8}\b"), "疑似 10 位学号"),
]


def load_baselines() -> dict:
    if BASELINE_PATH.exists():
        return json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    return {}


def load_md_sources(cfg_path: Path | None) -> list[tuple[str, list[str]]]:
    if not cfg_path or not cfg_path.exists():
        return []
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    out = []
    for rel in cfg.get("sources", []):
        p = (cfg_path.parent / rel).resolve()
        if p.is_file():
            out.append((p.name, p.read_text(encoding="utf-8").splitlines()))
    return out


def locate_tex_in_md(tex: str, md_sources: list[tuple[str, list[str]]]) -> str:
    if not md_sources or not tex:
        return ""
    lines = [ln.strip() for ln in tex.splitlines() if ln.strip()]
    cands = []
    for ln in lines[:3]:
        if len(ln) >= 14 and ln not in (r"\begin{aligned}", r"\begin{cases}", r"\begin{gathered}"):
            cands.append(ln[:42])
            if len(ln) > 30:
                cands.append(ln[-36:])
    flat = re.sub(r"\s+", " ", tex).strip()
    if len(flat) >= 14:
        cands.append(flat[:40])
    for c in cands:
        for fname, flines in md_sources:
            for idx, line in enumerate(flines, 1):
                if c in line:
                    return f"{fname}:{idx}"
    return ""


def audit_static(html_path: Path, mainline: str, baselines: dict, *, raw=None, soup=None) -> dict:
    if raw is None:
        raw = html_path.read_text(encoding="utf-8")
    if soup is None:
        soup = BeautifulSoup(raw, "html.parser")
    main = soup.main
    if main is None:
        return {"PASS": False, "errors": ["页面缺少 <main>"], "warnings": [], "metrics": {}}

    errors, warnings = [], []

    # 1. MathML Core 静态完整性（6 项硬红线）
    merrors = len(main.find_all("merror"))
    bare_display = sum(1 for m in main.find_all("math", attrs={"display": "block"}) if not m.find_parent(class_="display"))
    unwrapped_stretchy = 0
    for sc in main.find_all(["msubsup", "msub", "msup"]):
        ch = [c for c in sc.children if getattr(c, "name", None)]
        if ch and ch[0].name == "mo" and (ch[0].has_attr("minsize") or ch[0].has_attr("maxsize")):
            unwrapped_stretchy += 1

    bad_mover = 0
    for mv in main.find_all("mover"):
        ch = [c for c in mv.children if getattr(c, "name", None)]
        if len(ch) == 2 and ch[1].name == "mo":
            if ch[1].get_text() in COMBINING_ACCENTS or mv.get("accent") != "true":
                bad_mover += 1

    broken_primes = 0
    for ms in main.find_all("msub"):
        ch = [c for c in ms.children if getattr(c, "name", None)]
        if len(ch) == 2 and ch[1].name == "msup":
            sc = [c for c in ch[1].children if getattr(c, "name", None)]
            if len(sc) == 2 and sc[1].name == "mo" and sc[1].get_text() and set(sc[1].get_text()) <= PRIME_CHARS:
                broken_primes += 1

    plain_text = main.get_text(" ")
    raw_dollar = len(re.findall(r"(?<!\\)\$", plain_text))
    raw_fences = len(re.findall(r":::", plain_text))

    if merrors:
        errors.append(f"存在 {merrors} 处 MathML <merror>")
    if raw_dollar:
        errors.append(f"正文存在 {raw_dollar} 处未渲染裸 $ 符号")
    if raw_fences:
        errors.append(f"正文存在 {raw_fences} 处未转换 ::: 标记")
    if bare_display:
        errors.append(f"存在 {bare_display} 处裸露 <math display=\"block\">（未包 .display.math）")
    if unwrapped_stretchy:
        errors.append(f"存在 {unwrapped_stretchy} 处未包 <mrow> 的拉伸括号/求值竖线")
    if bad_mover:
        errors.append(f"存在 {bad_mover} 处未规范化的 <mover> 组合重音符（会导致 iPad/WebKit 左偏）")
    if broken_primes:
        errors.append(f"存在 {broken_primes} 处下标导数撇号错位（<msub><msup>′）")

    # 2. 元教学措辞与剧透检查
    meta_hits = [w for w in META_PEDAGOGY_PATTERNS if w in plain_text]
    if meta_hits:
        errors.append(f"正文含禁用元教学/论文措辞：{', '.join(meta_hits)}")

    spoiler_hints = []
    for sm in main.select("details > summary"):
        t = re.sub(r"\s+", " ", sm.get_text(" ")).strip()
        if re.match(r"^提示\s*[·:：]", t):
            spoiler_hints.append(t[:32])
    if spoiler_hints:
        warnings.append(f"发现 {len(spoiler_hints)} 处带剧透后缀的提示标题（建议改为纯“提示”）：{spoiler_hints[:3]}")

    # 2b. 理解性跳步词启发式预警（提示人工抽查是否隐藏了关键步骤）
    lazy_jumps = []
    for node in main.select("p, li"):
        txt = re.sub(r"\s+", " ", node.get_text(" ")).strip()
        m = LAZY_JUMP_RE.search(txt)
        if m:
            lo = max(0, m.start() - 12)
            hi = min(len(txt), m.end() + 18)
            lazy_jumps.append(txt[lo:hi])
    if lazy_jumps:
        warnings.append(f"发现 {len(lazy_jumps)} 处疑似跳步措辞（建议核查是否补全依据，参考 L3-pedagogy-contrasts.md）：{lazy_jumps[:3]}")
    ex_blocks = [
        b for b in main.select("div.block.example")
        if "practice-card" not in (b.get("class") or [])
    ]
    ex_with_steps = sum(1 for b in ex_blocks if b.select(".step-tag"))
    step_ratio = round(ex_with_steps / max(1, len(ex_blocks)), 2)

    # 题眼的小标题可直接提出判断问题；问号本身不构成标题质量证据。
    qiyan_style = bool(main.select_one(".transfer-core") and main.select_one(".zone.law"))
    long_titles, clickbait_titles = [], []
    for h in main.select("h2, h3"):
        # 剔除 .u-kicker 眉标后衡量主体标题
        clone = BeautifulSoup(str(h), "html.parser")
        for k in clone.select(".u-kicker, .sec-num"):
            k.decompose()
        txt = re.sub(r"\s+", " ", clone.get_text(" ")).strip()
        if len(txt) > 30:
            long_titles.append(f"{txt[:34]}({len(txt)}字)")
        if not qiyan_style and re.search(r"[？?]|如何把|为什么会", txt):
            clickbait_titles.append(txt[:30])
    if long_titles:
        warnings.append(f"{len(long_titles)} 处标题偏长（>30字）：{long_titles[:3]}")
    if clickbait_titles:
        warnings.append(f"{len(clickbait_titles)} 处标题带问句/口语腔（建议用教材骨架×主线写法）：{clickbait_titles[:3]}")

    # 5. 图片资源存在性
    missing_imgs = []
    for img in main.find_all("img"):
        src = img.get("src", "")
        if src and not src.startswith(("http://", "https://", "data:")):
            img_file = (html_path.parent / src).resolve()
            if not img_file.exists():
                missing_imgs.append(src)
    if missing_imgs:
        errors.append(f"缺失 {len(missing_imgs)} 张图片文件：{missing_imgs[:3]}")

    # 6. 隐私扫描
    privacy_hits = []
    for pat, label in PRIVACY_PATTERNS:
        m = pat.search(raw)
        if m:
            privacy_hits.append(f"{label}: {m.group(0)}")
    if privacy_hits:
        errors.append(f"隐私拦截命中：{'; '.join(privacy_hits)}")

    # 7. 对照基线画像（硬阈值升级为 errors，防止风格漂移被放过）
    gate = baselines.get("gates", {}).get(mainline, {})
    if gate and ex_blocks:
        min_step = gate.get("min_step_tag_ratio", 0.0)
        if step_ratio < min_step:
            errors.append(f"例题步骤胶囊覆盖率不达标：{step_ratio} < 基线 {min_step}（检查后半程是否漏写 思路/解/检验）")

    # 7b. 真题驱动（面向期末考）硬性结构门禁：必须含 Unit 0 考试地图且正文有真题/小测标牌
    has_exam_map = any(
        (h.get("id") == "exam-map") or ("考试地图" in h.get_text(" ")) or re.match(r"^\s*0\s+", h.get_text(" "))
        for h in main.select("h2")
    )
    exam_tag_re = re.compile(r"【[^】]*(?:真题|小测|期中|期末)[^】]*】")
    exam_tagged_count = sum(
        1 for el in main.select(".block-title, h3, h4")
        if exam_tag_re.search(el.get_text(" "))
    )
    if mainline == "真题驱动":
        if not has_exam_map:
            errors.append("真题驱动（面向期末考）缺少 Unit 0 考试地图：须包含 `## 0 考试地图与备考方法 {#exam-map}`")
        if exam_tagged_count == 0:
            errors.append("真题驱动（面向期末考）未检出任何【期末真题】/【真题】/【小测】标牌题目（无本地历年卷时须先用 ego-browser 检索 cc98.org 建库）")

    return {
        "PASS": not errors,
        "errors": errors,
        "warnings": warnings,
        "metrics": {
            "merror": merrors,
            "raw_dollar": raw_dollar,
            "bare_display": bare_display,
            "unwrapped_stretchy": unwrapped_stretchy,
            "bad_mover": bad_mover,
            "broken_primes": broken_primes,
            "meta_pedagogy_hits": len(meta_hits),
            "lazy_jump_hits": len(lazy_jumps),
            "spoiler_hints": len(spoiler_hints),
            "example_blocks": len(ex_blocks),
            "step_tag_ratio": step_ratio,
            "has_exam_map": has_exam_map,
            "exam_tagged_problems": exam_tagged_count,
            "missing_imgs": len(missing_imgs),
            "privacy_hits": len(privacy_hits),
        },
    }


def audit_browser(html_path: Path, md_sources: list[tuple[str, list[str]]], shots_dir: Path | None, qiyan=False) -> dict:
    from playwright.sync_api import Error, sync_playwright

    url = html_path.resolve().as_uri()
    errors, warnings = [], []
    vp_results = {}
    interactions = {}

    with sync_playwright() as p:
        chromium = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
        if chromium:
            browser = p.chromium.launch(executable_path=chromium)
        else:
            try:
                browser = p.chromium.launch(channel="chrome")
            except Error:
                browser = p.chromium.launch()
        for name, vp, fsize in [
            ("ipad_port_756_md", {"width": 756, "height": 1158}, "md"),
            ("ipad_port_756_lg", {"width": 756, "height": 1158}, "lg"),
            ("ipad_land_1158_md", {"width": 1158, "height": 756}, "md"),
            ("desktop_1440_md", {"width": 1440, "height": 900}, "md"),
        ]:
            page = browser.new_page(viewport=vp, device_scale_factor=2 if shots_dir and name == "ipad_port_756_md" else 1)
            console_errs = []
            page.on("pageerror", lambda e: console_errs.append(str(e)))
            page.goto(url, wait_until="networkidle")

            # 在展开前先在 756px 上测三档折叠切换、图片灯箱、Aa 锚点锁定
            if name == "ipad_port_756_md":
                mode_counts = {}
                if qiyan and page.locator('main .transfer-task details[open]').count():
                    errors.append("页面初始化后练习提示或解答自动展开")
                for m_key in ("exam", "std", "deep"):
                    btn = page.locator(f'.mode-btn[data-m="{m_key}"]')
                    if btn.count():
                        btn.click()
                        page.wait_for_timeout(120)
                        mode_counts[m_key] = page.evaluate("() => document.querySelectorAll('main details[open]').length")
                        if qiyan and page.locator('main .transfer-task details[open]').count():
                            errors.append(f"切换 {m_key} 时练习提示或解答被全局展开")
                    elif qiyan:
                        errors.append(f"缺少阅读档位：{m_key}")
                interactions["mode_open_details"] = mode_counts
                if mode_counts and not (mode_counts.get("exam", 0) <= mode_counts.get("std", 0) <= mode_counts.get("deep", 0)):
                    errors.append(f"三档展开数不单调：{mode_counts}")

                # 测图片放大灯箱
                first_img = page.locator("main figure img").first
                if first_img.count():
                    orig_w = first_img.evaluate("el => el.getBoundingClientRect().width")
                    first_img.scroll_into_view_if_needed()
                    first_img.click()
                    page.wait_for_timeout(180)
                    dlg_info = page.evaluate("""() => {
                        const dlg = document.getElementById('zoomDlg');
                        const zimg = dlg ? dlg.querySelector('img') : null;
                        return {
                            open: !!(dlg && dlg.open),
                            w: zimg ? Math.round(zimg.getBoundingClientRect().width) : 0,
                        };
                    }""")
                    page.keyboard.press("Escape")
                    page.evaluate("() => { if (document.activeElement) document.activeElement.blur(); }")
                    page.wait_for_timeout(100)
                    interactions["lightbox"] = {"origW": round(orig_w), **dlg_info}
                    if not dlg_info["open"] or dlg_info["w"] < min(orig_w * 0.95, 460):
                        errors.append(f"图片灯箱未真正放大：{interactions['lightbox']}")

                # 测 Aa 切换锚点漂移（兼容 hybrid-shell 的 #typoBtn 与旧版 #aaBtn；用 JS 点击避免 Playwright 误触发 sticky 顶栏滚动）
                page.evaluate("() => window.scrollTo(0, Math.min(2400, Math.max(0, document.body.scrollHeight / 3)))")
                page.wait_for_timeout(180)
                aa_btn = page.locator("#typoBtn, #aaBtn").first
                if aa_btn.count():
                    aa_btn.evaluate("el => el.click()")
                    page.wait_for_timeout(80)
                    before_anchor = page.evaluate("""() => {
                        const list = Array.from(document.querySelectorAll('main p, main h2, main h3, main .block-title'));
                        const idx = list.findIndex(el => {
                            const r = el.getBoundingClientRect();
                            return r.height > 0 && r.top >= 72 && r.top < 260;
                        });
                        return idx >= 0 ? { idx, top: list[idx].getBoundingClientRect().top } : null;
                    }""")
                    lg_opt = page.locator('[data-fsize-opt="lg"]')
                    if lg_opt.count() and before_anchor:
                        lg_opt.evaluate("el => el.click()")
                        page.wait_for_timeout(180)
                        after_top = page.evaluate(f"""() => {{
                            const list = Array.from(document.querySelectorAll('main p, main h2, main h3, main .block-title'));
                            const el = list[{before_anchor['idx']}];
                            return el ? el.getBoundingClientRect().top : null;
                        }}""")
                        drift = abs(after_top - before_anchor["top"]) if after_top is not None else 0
                        interactions["aa_scroll_drift_px"] = round(drift, 1)
                        if drift > 24:
                            warnings.append(f"Aa 字号切换锚点漂移偏大：{drift:.1f}px")
                        page.locator('[data-fsize-opt="md"]').evaluate("el => el.click()")
                        page.wait_for_timeout(120)
                    aa_btn.evaluate("el => el.click()")
                    page.evaluate("() => { if (document.activeElement) document.activeElement.blur(); }")
                else:
                    interactions["aa_scroll_drift_px"] = "skipped"

            # 全部展开并执行排版量测（兼容 loading="lazy" 与 content-visibility: auto）
            page.evaluate(f"""async () => {{
                document.documentElement.setAttribute('data-fsize', '{fsize}');
                document.documentElement.setAttribute('data-size', '{fsize}');
                document.documentElement.classList.add('cv-off');
                document.querySelectorAll('main details').forEach(d => d.open = true);
                const imgs = Array.from(document.querySelectorAll('main img'));
                imgs.forEach(i => {{ if (i.loading === 'lazy') i.loading = 'eager'; }});
                await Promise.all(imgs.map(i => i.complete ? Promise.resolve() : new Promise(res => {{
                    i.addEventListener('load', res, {{ once: true }});
                    i.addEventListener('error', res, {{ once: true }});
                    setTimeout(res, 3000);
                }})));
                if (window.fitDisplayMath) window.fitDisplayMath();
            }}""")
            page.wait_for_timeout(200)

            res = page.evaluate("""() => {
                const docOv = Math.round(document.documentElement.scrollWidth - document.documentElement.clientWidth);
                const imgBroken = Array.from(document.querySelectorAll('main img'))
                    .filter(i => !i.complete || i.naturalWidth === 0).length;
                const dispClipped = [];
                document.querySelectorAll('main .display.math').forEach(box => {
                    const ov = box.scrollWidth - box.clientWidth;
                    if (ov > 3) {
                        const m = box.querySelector('math');
                        const tex = m?.querySelector('annotation[encoding="application/x-tex"]')?.textContent || '';
                        dispClipped.push({ ov: Math.round(ov), tex: tex.trim() });
                    }
                });
                const inlOv = [];
                document.querySelectorAll('main math:not([display="block"])').forEach(m => {
                    const p = m.closest('p, li, td, th, .block');
                    if (p && m.getBoundingClientRect().right > p.getBoundingClientRect().right + 4) {
                        const tex = m.querySelector('annotation[encoding="application/x-tex"]')?.textContent || '';
                        inlOv.push({ over: Math.round(m.getBoundingClientRect().right - p.getBoundingClientRect().right), tex: tex.trim() });
                    }
                });
                return { docOv, imgBroken, dispClipped, inlOv };
            }""")

            # 为任何溢出公式反查 Markdown 源稿行号
            disp_items = [
                {"ov": x["ov"], "loc": locate_tex_in_md(x["tex"], md_sources), "tex": x["tex"].replace("\n", " ")[:90]}
                for x in res["dispClipped"]
            ]
            inl_items = [
                {"over": x["over"], "loc": locate_tex_in_md(x["tex"], md_sources), "tex": x["tex"].replace("\n", " ")[:90]}
                for x in res["inlOv"]
            ]
            vp_results[name] = {
                "docOv": res["docOv"],
                "imgBroken": res["imgBroken"],
                "consoleErrors": len(console_errs),
                "dispClip": len(disp_items),
                "inlOv": len(inl_items),
                "dispDetails": disp_items[:12],
                "inlDetails": inl_items[:12],
            }
            if res["docOv"] > 0:
                errors.append(f"[{name}] 页面横向溢出 {res['docOv']}px")
            if res["imgBroken"] > 0:
                errors.append(f"[{name}] {res['imgBroken']} 张图片加载失败")
            if console_errs:
                errors.append(f"[{name}] JS 运行报错：{console_errs[0][:120]}")
            if disp_items:
                msg = f"[{name}] {len(disp_items)} 处块级公式裁切（首项 {disp_items[0]['loc'] or disp_items[0]['tex'][:40]}）"
                errors.append(msg)
            if inl_items:
                msg = f"[{name}] {len(inl_items)} 处行内公式溢出（首项 {inl_items[0]['loc'] or inl_items[0]['tex'][:40]}）"
                errors.append(msg)

            # 可选抽样截图（756px 竖屏）
            if shots_dir and name == "ipad_port_756_md":
                shots_dir.mkdir(parents=True, exist_ok=True)
                targets = [
                    ("01_unit_heading.png", "document.querySelector('main .transfer-core') || document.querySelectorAll('article.chapter h2')[1] || document.querySelector('main h2')"),
                    ("02_theorem_block.png", "document.querySelector('main .zone.law, main .block.theorem') || document.querySelector('main .block') || document.querySelector('main h3')"),
                    ("03_table_or_practice.png", "document.querySelector('main .tbl-wrap') || document.querySelector('main .transfer-task')"),
                    ("04_figure_or_test.png", "document.querySelector('main figure') || document.querySelector('main [data-role=blind], main #practice-concepts')"),
                ]
                saved = []
                for fname, expr in targets:
                    found = page.evaluate(f"""() => {{
                        const el = {expr};
                        if (!el) return false;
                        window.scrollTo(0, Math.max(0, el.getBoundingClientRect().top + window.scrollY - 68));
                        return true;
                    }}""")
                    if found:
                        page.wait_for_timeout(150)
                        out_png = shots_dir / fname
                        page.screenshot(path=str(out_png))
                        saved.append(str(out_png))
                interactions["shots"] = saved

            page.close()
        browser.close()

    return {
        "PASS": not errors,
        "errors": errors,
        "warnings": warnings,
        "viewports": vp_results,
        "interactions": interactions,
    }


def check_reference_anchor(cfg: dict, cfg_path: Path | None) -> tuple[list[str], list[str], dict]:
    errors, warnings = [], []
    anchor = cfg.get("reference_anchor")
    style = cfg.get("teaching_style")
    qiyan = style == "qiyan-v1"
    if not cfg_path:
        return errors, warnings, {"declared": False}
    if style and not qiyan:
        errors.append(f"未识别的 teaching_style：{style}")
    if qiyan and cfg.get("transfer") is not True:
        errors.append("qiyan-v1 必须启用 transfer: true")
    if not isinstance(anchor, dict):
        (errors if qiyan else warnings).append("构建配置尚未声明 reference_anchor")
        return errors, warnings, {"declared": False}
    if 'transfer' in anchor and anchor['transfer'] is not cfg.get('transfer'):
        errors.append("reference_anchor.transfer 与课程 transfer 不一致")
    if anchor.get("teaching_style") != style:
        errors.append("reference_anchor.teaching_style 与课程 teaching_style 不一致")
    root = (cfg_path.parent / cfg.get("root", "../..")).resolve()
    resolved = {}
    if cfg.get("domain") and anchor.get("domain") != cfg["domain"]:
        errors.append("reference_anchor.domain 与课程 domain 不一致")
    for k in ("l1", "l2", "l3", "l4", "approved", "s4_unit1"):
        val = anchor.get(k)
        if not val:
            if qiyan and k in ("l1", "l2"):
                errors.append(f"题眼缺少 reference_anchor.{k}")
            elif k == "l2":
                warnings.append("构建配置尚未声明 reference_anchor.l2")
            continue
        spec, sep, span = str(val).partition("#")
        base = SKILL_ROOT / "references" if spec.startswith("skill:") else root
        rel = re.sub(r":\d+(?:-\d+)?$", "", spec.removeprefix("skill:"))
        p = (base / rel).resolve()
        resolved[k] = {"spec": val, "exists": p.is_file()}
        if not p.is_file():
            errors.append(f"reference_anchor.{k} 指向的参照文件不存在：{val}")
        elif sep:
            match = re.fullmatch(r"([\w-]*)\.\.([\w-]+)", span)
            if not match or p.suffix.lower() != '.md':
                errors.append(f"reference_anchor.{k} 应写成 path.md#start..stop 或 path.md#..stop：{val}")
                continue
            start, stop = match.groups()
            try:
                slice_text(p, start, stop)
            except SystemExit as exc:
                errors.append(f"reference_anchor.{k}：{exc}")
    return errors, warnings, {"declared": True, "domain": anchor.get("domain"), "targets": resolved}


def main():
    ap = argparse.ArgumentParser(description="v4 讲义全自动门禁验收器")
    ap.add_argument("html", help="待验收的讲义 HTML（成品或底稿）")
    ap.add_argument("--config", help="课程构建配置 .json（用于读取主线、底稿与反查源稿行号）")
    ap.add_argument("--record", help="课程制作记录 .md（启用 coverage_check）")
    ap.add_argument("--mainline", help="显式指定主线名（如 真题驱动 / 例题驱动 / 概念体系）")
    ap.add_argument("--browser", action="store_true", help="启用 Playwright 四视口排版与交互实测")
    ap.add_argument("--shots", help="抽样截图保存目录（需配合 --browser）")
    ap.add_argument("--report", help="将完整 JSON 报告写入该路径")
    args = ap.parse_args()

    html_path = Path(args.html).resolve()
    cfg_path = Path(args.config).resolve() if args.config else None
    cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path and cfg_path.exists() else {}
    mainline = args.mainline or cfg.get("mainline") or "真题驱动"
    draft_path = (cfg_path.parent / cfg["output"]).resolve() if cfg_path and "output" in cfg else html_path
    baselines = load_baselines()
    md_sources = load_md_sources(cfg_path)

    qiyan = cfg.get("teaching_style") == "qiyan-v1"
    raw = html_path.read_text(encoding="utf-8")
    soup = BeautifulSoup(raw, "html.parser")
    # 题眼检查读者收到的页面，不能用未经过阅读器处理的底稿替代。
    target = html_path if qiyan or not draft_path.is_file() else draft_path
    doc = soup if target == html_path else BeautifulSoup(target.read_text(encoding="utf-8"), "html.parser")
    fc_res = format_check.check(target, qiyan, doc)
    cov_res = coverage_check.check(args.record, target, qiyan, doc) if args.record else None
    st_res = audit_static(html_path, mainline, {} if qiyan else baselines, raw=raw, soup=soup)

    # 将 format_check 画像与基线硬阈值对齐（越线直接记入 errors）
    profile_errors = []
    gate = baselines.get("gates", {}).get(mainline, {})
    if qiyan:
        gate = {"require_ascii_ids": True, "require_concept_check": True}
        if not args.record:
            profile_errors.append("题眼须用 --record 提供含覆盖表的制作记录")
        if not md_sources or len(md_sources) != len(cfg.get("sources", [])):
            profile_errors.append("题眼配置缺少 Markdown 源稿或文件不存在")
        else:
            profile_errors.extend(section_check.check_section("\n\n".join("\n".join(lines) for _, lines in md_sources)))
    prof = fc_res.get("profile", {})
    if prof:
        worked = st_res["metrics"].get("example_blocks", 0)
        prof["worked_examples"] = worked
        prof["worked_examples_per_section"] = round(worked / max(1, prof.get("sections", 1)), 2)
    if gate and prof:
        if "min_example_first" in gate and prof.get("example_first", 0) < gate["min_example_first"]:
            profile_errors.append(f"主线画像越线：example_first={prof.get('example_first')} < 基线 {gate['min_example_first']}")
        if "max_definition_first" in gate and prof.get("definition_first", 1) > gate["max_definition_first"]:
            profile_errors.append(f"主线画像越线：definition_first={prof.get('definition_first')} > 基线 {gate['max_definition_first']}")
        if gate.get("require_ascii_ids") and prof.get("ascii_ids", 0) < 1.0:
            profile_errors.append(f"主线画像越线：ascii_ids={prof.get('ascii_ids')} < 1.0")
        if gate.get("require_concept_check") and not prof.get("concept_check"):
            profile_errors.append("缺少概念检查小节 ### C 概念检查 {#practice-concepts}")

    ref_errors, ref_warnings, ref_info = check_reference_anchor(cfg, cfg_path)
    br_res = audit_browser(html_path, md_sources, Path(args.shots).resolve() if args.shots else None, qiyan) if args.browser else None

    all_errors = list(fc_res.get("errors", []))
    if cov_res and not cov_res.get("PASS"):
        all_errors.extend(cov_res.get("problems", ["coverage_check 未通过"]))
    all_errors.extend(profile_errors)
    all_errors.extend(ref_errors)
    all_errors.extend(st_res["errors"])
    if br_res:
        all_errors.extend(br_res["errors"])

    all_warnings = list(fc_res.get("warnings", [])) + ref_warnings + st_res["warnings"]
    if br_res:
        all_warnings.extend(br_res["warnings"])

    report = {
        "file": str(html_path),
        "mainline": mainline,
        "teaching_style": cfg.get("teaching_style"),
        "PASS": not all_errors,
        "error_count": len(all_errors),
        "warning_count": len(all_warnings),
        "errors": all_errors,
        "warnings": all_warnings,
        "reference_anchor": ref_info,
        "format_profile": prof,
        "coverage": {"PASS": cov_res["PASS"], "rows": cov_res.get("rows")} if cov_res else None,
        "static_math_and_hygiene": st_res["metrics"],
        "browser": br_res,
    }
    if args.report:
        rp = Path(args.report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if report["PASS"] else 1)


if __name__ == "__main__":
    main()

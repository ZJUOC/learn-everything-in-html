#!/usr/bin/env python3
"""讲义统一 CLI（v4 Reference-First · 两层职责切分：工具编测托底 + S1–S4 语义理解参考）。

核心原则：
  • 工具编测层（版式/MathML/四视口/覆盖/基线/SymPy）由脚本 100% 确定性把关，不消耗模型上下文临摹；
  • 语义理解层（主线张力/动机节奏/直觉翻译/排雷深度）通过 S1–S4 四个提纯切片（~6k 字）精准迁移。

五条标准命令：
  lecture.py ref    --domain math [--extract-s1-toc] [--unit1 <U1>] [--print-subagent-brief]
  lecture.py init   09 课程名 简称 --domain math --mainline 真题驱动 --input 课堂转写
  lecture.py build  偏微 [--audit] [--browser]
  lecture.py audit  偏微 [--browser]
  lecture.py status
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
SKILL_REFS = SKILL_ROOT / "references"

TOOL_OFFLOAD_DEFAULT = [
    "版式外壳/五大色块/iPad响应/灯箱/折叠交互 → build_hybrid.py 自动生成，勿临摹旧 HTML/CSS",
    "MathML 6 项硬红线（重音/矢量/拉伸括号/下标撇号/裸块级）→ build_hybrid.py 自动净化 + audit_lecture.py 把关",
    "跨屏公式裁切/溢出与覆盖表/基线阈值 → audit_lecture.py --browser 自动检测并反查行号",
    "算例推导与数值答案 → checks/validators/validate_<简称>.py 用 SymPy 独立验算",
]

SKILL_DOMAIN_DEFAULTS = {
    "math": {
        "label": "数学推导 / 方程 / 复变 / 线代 / 数值",
        "recommended_mainline": "真题驱动",
        "s1": ("exemplars/L1-book-architecture.md", "gold-specimens/specimen-blueprint-and-titles.md"),
        "s2": "exemplars/L2-section-math-pde.md",
        "s3": "exemplars/L3-pedagogy-contrasts.md",
        "s4_eng": ("exemplars/L4-engineering-templates.md", "baseline-profiles.json"),
        "what_to_emulate": {
            "S1": [
                "全书收敛为一条清晰的解题主线（各类变式如何化回标准骨架），不作松散章节罗列",
                "标题落在“教材严谨骨架 × 主线推进”的平衡点，杜绝枯燥目录或轻浮网文标题",
                "篇首导言 + 学习路线 + Unit 0 在 30 秒内建立考法与通关全局地图",
            ],
            "S2": [
                "动机先行 + 几何/物理直觉翻译（先让人懂“为什么这么干”，再上公式）",
                "例题/真题拉出理论，关键换元与边界切换写明“这一步凭什么”，杜绝跳步词",
                "高频变式提炼为判别对照表与易错机理，机械计算折进零剧透 <details>",
            ],
            "S3": [
                "新符号先给直观含义再出场，杜绝未定义先用或正文引用折叠答案里的数字",
                "易错警示写清“错因机理 + 改哪一个条件结论反转”，每节自查读者三问",
            ],
        },
    },
    "physics": {
        "label": "物理 / 电磁学 / 电路 / 模电 / 工程建模",
        "recommended_mainline": "真题驱动",
        "s1": ("exemplars/L1-book-architecture.md", "gold-specimens/specimen-blueprint-and-titles.md"),
        "s2": "exemplars/L2-section-physics-em.md",
        "s3": "exemplars/L3-pedagogy-contrasts.md",
        "s4_eng": ("exemplars/L4-engineering-templates.md", "baseline-profiles.json"),
        "what_to_emulate": {
            "S1": [
                "以物理建模对象与核心规律串联全书主线，标题准确体现建模场景",
                "篇首与学习路线打通“物理图像 → 定量方程 → 变式题型”",
            ],
            "S2": [
                "物理图像先行，先定性讲清机制再定量推方程",
                "明确区分关键边界/守恒前提（如接电源 vs 断电源），做成对对比表",
                "结论必做极限退化与量纲合理性检验",
            ],
            "S3": [
                "杜绝空降定律，先声明对称性与近似前提；易混物理量用人话成对辨析",
            ],
        },
    },
    "prob": {
        "label": "概率论 / 数理统计 / 随机过程",
        "recommended_mainline": "真题驱动",
        "s1": ("exemplars/L1-book-architecture.md", "gold-specimens/specimen-blueprint-and-titles.md"),
        "s2": "exemplars/L2-section-prob-stats.md",
        "s3": "exemplars/L3-pedagogy-contrasts.md",
        "s4_eng": ("exemplars/L4-engineering-templates.md", "baseline-profiles.json"),
        "what_to_emulate": {
            "S1": [
                "围绕“选模型/选分布/选不等式”的决策链搭全书骨架与标题",
            ],
            "S2": [
                "用生活/工程反例打破直觉误区，把易混概念做成决策对照表",
                "每道例题显式写明独立性/同分布等假设为什么成立",
            ],
            "S3": [
                "杜绝未定义收敛记号直接上公式；用极端参数（p=0/1, n→∞）做直觉检验",
            ],
        },
    },
    "research": {
        "label": "科研领域 / 论文精读 / 专题综述",
        "recommended_mainline": "论文精读",
        "s1": ("exemplars/L1-book-architecture.md", "gold-specimens/specimen-blueprint-and-titles.md"),
        "s2": "exemplars/L2-section-physics-em.md",
        "s3": "exemplars/L3-pedagogy-contrasts.md",
        "s4_eng": ("exemplars/L4-engineering-templates.md", "baseline-profiles.json"),
        "what_to_emulate": {
            "S1": [
                "按“研究问题 → 方法演进 → 实验证据 → 局限启示”组织全书主线（不套应试 T1–T4）",
            ],
            "S2": [
                "把论文抽象语言翻译成工程直觉与可复算算例，标清方法包络与实验反例",
            ],
            "S3": [
                "每个核心公式配数量级与物理含义，拒绝堆砌论文黑话",
            ],
        },
    },
}


def find_root(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env_root = os.environ.get("LECTURE_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()
    cur = Path.cwd().resolve()
    for p in [cur, *cur.parents]:
        if (p / "project.json").is_file():
            return p
    return cur


def load_catalog(root: Path) -> dict:
    p = root / "references" / "catalog.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


def extract_toc_lines(paths: list[Path], limit: int = 40) -> list[str]:
    out = []
    for p in paths:
        if not p.is_file():
            continue
        for ln in p.read_text(encoding="utf-8").splitlines():
            if re.match(r"^#{2,3}\s+", ln):
                out.append(re.sub(r"\s*\{#[^}]+\}\s*$", "", ln).strip())
                if len(out) >= limit:
                    return out
    return out


def resolve_ref_pack(root: Path, domain: str, unit1: str | None = None) -> dict:
    """按“本仓 references/catalog.json 优先 → Skill 内置无删节范本兜底”解析 S1–S4 语义切片 + 工具托底声明。"""
    if domain not in SKILL_DOMAIN_DEFAULTS:
        raise SystemExit(f"未知 domain '{domain}'，可选：{', '.join(SKILL_DOMAIN_DEFAULTS)}")
    cat = load_catalog(root)
    dom_cat = (cat.get("domains") or {}).get(domain, {})
    ddef = SKILL_DOMAIN_DEFAULTS[domain]

    # 兼容 schema v1 (l1_architecture) 与 schema v2 (s1_architecture)
    s1_ent = dom_cat.get("s1_architecture") or dom_cat.get("l1_architecture") or {}
    s2_ent = dom_cat.get("s2_section") or dom_cat.get("l2_section") or {}
    s3_ent = dom_cat.get("s3_pedagogy") or dom_cat.get("l3_pedagogy") or {}
    s4_ent = dom_cat.get("s4_engineering") or dom_cat.get("l4_engineering") or {}

    def pick_local_or_skill(entry: dict, fallback_rel: str, default_emulate: list[str] | None = None) -> dict:
        loc = entry.get("local") if isinstance(entry, dict) else None
        emulate = entry.get("what_to_emulate") or default_emulate or []
        if loc:
            lp = (root / loc).resolve()
            if lp.is_file():
                lines = entry.get("lines")
                spec = f"{loc}:{lines[0]}-{lines[1]}" if lines else loc
                return {
                    "source": "workspace", "path": str(lp), "rel": spec,
                    "lines": lines, "exists": True,
                    "note": entry.get("section_name") or entry.get("why", ""),
                    "what_to_emulate": emulate,
                }
        sp = (SKILL_REFS / fallback_rel).resolve()
        return {
            "source": "skill", "path": str(sp), "rel": f"skill:{fallback_rel}",
            "lines": None, "exists": sp.is_file(),
            "note": entry.get("why", "") if isinstance(entry, dict) else "",
            "what_to_emulate": emulate,
        }

    s1_primary = pick_local_or_skill(s1_ent, ddef["s1"][0], ddef["what_to_emulate"]["S1"])
    s1_titles = {
        "source": "skill",
        "path": str((SKILL_REFS / ddef["s1"][1]).resolve()),
        "rel": f"skill:{ddef['s1'][1]}",
        "exists": (SKILL_REFS / ddef["s1"][1]).is_file(),
        "note": "6 组好坏标题对照 + 骨架契约模板",
        "what_to_emulate": [],
    }
    s2 = pick_local_or_skill(s2_ent, ddef["s2"], ddef["what_to_emulate"]["S2"])
    s3 = pick_local_or_skill(s3_ent, ddef["s3"], ddef["what_to_emulate"]["S3"])
    l4_cfg = pick_local_or_skill(s4_ent, ddef["s4_eng"][0], [])
    l4_base = {
        "source": "skill",
        "path": str((SKILL_REFS / ddef["s4_eng"][1]).resolve()),
        "rel": f"skill:{ddef['s4_eng'][1]}",
        "exists": (SKILL_REFS / ddef["s4_eng"][1]).is_file(),
        "note": "三册量化画像硬阈值（由 audit_lecture.py 自动校验）",
        "what_to_emulate": [],
    }

    toc_paths = [(root / rel).resolve() for rel in (s1_ent.get("toc_sources") or [])]
    if not toc_paths and s1_primary["source"] == "workspace":
        toc_paths = [Path(s1_primary["path"])]

    anchor = {
        "domain": domain,
        "l1": s1_primary["rel"],
        "l2": s2["rel"],
        "l3": s3["rel"],
        "l4": l4_base["rel"],
    }
    if unit1:
        anchor["s4_unit1"] = str(unit1)

    return {
        "domain": domain,
        "label": dom_cat.get("label") or ddef["label"],
        "recommended_mainline": dom_cat.get("recommended_mainline") or ddef["recommended_mainline"],
        "root": str(root),
        "budget": "~6,000 字（S1 ~1.5k + S2 ~3k + S3 ~1.5k；大书 Unit 2–N 追加 S4 Unit 1）",
        "tool_offload": dom_cat.get("do_not_emulate") or TOOL_OFFLOAD_DEFAULT,
        "items": {
            "S1_architecture": s1_primary,
            "S1_titles_blueprint": s1_titles,
            "S2_full_section": s2,
            "S3_pedagogy_contrasts": s3,
            "Tool_engineering_template": l4_cfg,
            "Tool_baseline_profiles": l4_base,
        },
        "s1_toc_sources": [str(p) for p in toc_paths if p.is_file()],
        "s4_unit1": str(Path(unit1).expanduser().resolve()) if unit1 else None,
        "reference_anchor": anchor,
        "deprecated": cat.get("deprecated_do_not_reference", []),
    }


def resolve_config(root: Path, target: str) -> Path:
    p = Path(target).expanduser()
    if p.is_file():
        return p.resolve()
    cfg_dir = root / "pipeline" / "configs"
    if not cfg_dir.is_dir():
        cfg_dir = root / "制作记录" / "构建"
    for c in [cfg_dir / target, cfg_dir / f"{target}构建配置.json", cfg_dir / f"{target}.json"]:
        if c.is_file():
            return c.resolve()
    hits = [
        c for c in sorted(cfg_dir.glob("*构建配置.json"))
        if target in c.stem and "v3" not in c.stem.lower()
    ]
    if len(hits) == 1:
        return hits[0].resolve()
    if len(hits) > 1:
        raise SystemExit(f"匹配到多个配置，请写更具体：{[h.name for h in hits]}")
    raise SystemExit(f"找不到课程配置：{target}（已搜索 {cfg_dir}）")


def guess_record(root: Path, cfg_path: Path, cfg: dict) -> Path | None:
    rec_dir = root / "docs" / "courses"
    if not rec_dir.is_dir():
        return None
    short = cfg_path.stem.replace("构建配置", "")
    out_stem = Path(cfg.get("output", "")).stem
    nn = out_stem.split()[0] if out_stem and out_stem.split()[0].isdigit() else ""
    course = cfg.get("course", "")
    files = sorted(rec_dir.glob("*.md"))
    for key in [f"{nn}-{short}", f"{nn} {short}", short, course]:
        if not key:
            continue
        for f in files:
            if key in f.stem:
                return f.resolve()
    return None


def cmd_ref(args):
    root = find_root(args.root)
    domain = args.domain
    if args.course:
        cfg_path = resolve_config(root, args.course)
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        domain = (cfg.get("reference_anchor") or {}).get("domain") or cfg.get("domain") or domain
    if not domain:
        domain = "math"
    pack = resolve_ref_pack(root, domain, unit1=args.unit1)
    if args.json:
        if args.extract_s1_toc:
            pack["s1_toc_preview"] = extract_toc_lines([Path(p) for p in pack["s1_toc_sources"]])
        print(json.dumps(pack, ensure_ascii=False, indent=2))
        return

    it = pack["items"]
    if args.print_subagent_brief:
        s1, s2, s3 = it["S1_architecture"], it["S2_full_section"], it["S3_pedagogy_contrasts"]
        fmt_lr = lambda x: f"（行 {x['lines'][0]}–{x['lines'][1]}）" if x.get("lines") else ""
        lines = [
            "【开工强制参考锚定 · 两层切分（动笔前必须用 read_file 精读 S1–S3，禁止盲写）】",
            f"- 学科域：{pack['domain']}（{pack['label']}）｜上下文预算：{pack['budget']}",
            "- [工具托底 · 勿花精力临摹] 版式外壳、MathML 净化、四视口溢出与覆盖校验全由 lecture.py build --browser 自动兜底；你只专注语义与理解性。",
            f"- [S1 宏观主线与标题] {s1['path']}{fmt_lr(s1)} + 标题对照 {it['S1_titles_blueprint']['path']}",
            f"- [S2 完整高分单节（无省略）] {s2['path']}{fmt_lr(s2)}",
        ]
        for pt in s2.get("what_to_emulate", []):
            lines.append(f"    · 精读看点：{pt}")
        lines.append(f"- [S3 晦涩 vs 懂的微切片对照] {s3['path']}")
        for pt in s3.get("what_to_emulate", []):
            lines.append(f"    · 精读看点：{pt}")
        if pack["s4_unit1"]:
            lines.append(f"- [S4 本课 Unit 1 活体锚点（体例/记号必须 100% 对齐）] {pack['s4_unit1']}")
        print("\n".join(lines))
        return

    print(f"=== 黄金讲义语义参考包 | domain={pack['domain']} ({pack['label']}) ===")
    print(f"项目根：{pack['root']} | 推荐主线：{pack['recommended_mainline']} | 上下文预算：{pack['budget']}\n")
    print("[A. 工具编测托底（勿浪费上下文从旧讲义临摹）]")
    for item in pack["tool_offload"]:
        print(f"  ✓ {item}")
    print("\n[B. S1–S4 语义理解参考（动笔前必须用 read_file 精读）]")
    for k in ("S1_architecture", "S1_titles_blueprint", "S2_full_section", "S3_pedagogy_contrasts"):
        v = it[k]
        tag = "本仓优先" if v["source"] == "workspace" else "Skill内置"
        lr = f" [行 {v['lines'][0]}–{v['lines'][1]}]" if v.get("lines") else ""
        ok = "OK" if v["exists"] else "MISSING"
        print(f"  [{ok}][{tag}] {k}: {v['path']}{lr}")
        if v.get("note"):
            print(f"      ↳ {v['note']}")
        for pt in v.get("what_to_emulate", []):
            print(f"      · 看点：{pt}")
    if pack["s4_unit1"]:
        print(f"  [OK][本课活体] S4_unit1: {pack['s4_unit1']}")
    if args.extract_s1_toc and pack["s1_toc_sources"]:
        toc = extract_toc_lines([Path(p) for p in pack["s1_toc_sources"]])
        if toc:
            print("\n[S1 旧课目录骨架节选（供对齐主线与标题张力）]")
            for h in toc[:24]:
                print("  " + h)
    if pack["deprecated"]:
        print("\n[禁止参考的旧实验归档]")
        for d in pack["deprecated"]:
            print(f"  ✗ {d['path']} — {d['reason']}")
    print("\n[C. 工程模板与锚定 JSON（由 init/audit 自动维护）]")
    print(json.dumps(pack["reference_anchor"], ensure_ascii=False, indent=2))


def cmd_init(args):
    root = find_root(args.root)
    cmd = [
        sys.executable, str(SCRIPT_DIR / "new_project.py"),
        str(root), args.nn, args.course, args.short,
        "--domain", args.domain,
        "--mainline", args.mainline,
        "--input", args.input,
        "--kicker", args.kicker,
        "--source", args.source,
    ]
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit(r.returncode)
    print("\n--- 开工第 1 步：请立即精读以下 S1–S3 语义切片再产出《骨架与标题契约》 ---")
    ref_ns = argparse.Namespace(
        root=str(root), domain=args.domain, course=None, json=False,
        print_subagent_brief=False, unit1=None, extract_s1_toc=False,
    )
    cmd_ref(ref_ns)


def cmd_build(args):
    root = find_root(args.root)
    cfg_path = resolve_config(root, args.target)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    anchor = cfg.get("reference_anchor")
    if anchor:
        print(f"[Reference Anchor] domain={anchor.get('domain')} | S2={anchor.get('l2')}")
    else:
        print("[提示] 本课程配置尚未声明 reference_anchor（可用 lecture.py ref 查看并补入）")

    print(f"[1/2] Pandoc 编译底稿：{cfg_path.name}")
    r1 = subprocess.run([sys.executable, str(SCRIPT_DIR / "build_lecture.py"), str(cfg_path)])
    if r1.returncode != 0:
        sys.exit(r1.returncode)

    if args.draft_only:
        return

    print("[2/2] 套入 v4 Hybrid 响应式壳子 + 4 重 MathML Core 净化")
    r2 = subprocess.run([sys.executable, str(SCRIPT_DIR / "build_hybrid.py"), str(cfg_path)])
    if r2.returncode != 0:
        sys.exit(r2.returncode)

    if args.audit or args.browser:
        audit_ns = argparse.Namespace(
            root=str(root), target=str(cfg_path),
            browser=args.browser, shots=args.shots,
            record=args.record, report=args.report,
        )
        cmd_audit(audit_ns)


def cmd_audit(args):
    root = find_root(args.root)
    cfg_path = resolve_config(root, args.target)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    short = cfg_path.stem.replace("构建配置", "")
    html_path = root / f"{Path(cfg['output']).stem}.html"
    if not html_path.is_file():
        raise SystemExit(f"成品 HTML 不存在：{html_path}（请先运行 lecture.py build {short}）")

    rec = Path(args.record).expanduser().resolve() if args.record else guess_record(root, cfg_path, cfg)
    rep = Path(args.report).expanduser().resolve() if args.report else (root / "checks" / "reports" / f"{short}-audit.json")
    shots = args.shots or (f"/tmp/{short}_qa_shots" if args.browser else None)

    cmd = [
        sys.executable, str(SCRIPT_DIR / "audit_lecture.py"),
        str(html_path), "--config", str(cfg_path), "--report", str(rep),
    ]
    if rec and rec.is_file():
        cmd.extend(["--record", str(rec)])
    if args.browser:
        cmd.append("--browser")
    if shots:
        cmd.extend(["--shots", str(shots)])

    print(f"[Audit] HTML={html_path.name} | Config={cfg_path.name} | Record={rec.name if rec else '无'} | Browser={args.browser}")
    r = subprocess.run(cmd)
    sys.exit(r.returncode)


def cmd_status(args):
    root = find_root(args.root)
    cfg_dir = root / "pipeline" / "configs"
    print(f"=== 讲义工作区状态：{root} ===")
    cat = root / "references" / "catalog.json"
    print(f"黄金参照库：{'已就绪 (' + str(cat.relative_to(root)) + ')' if cat.is_file() else '未建本地索引（将回退 Skill 内置范本）'}\n")
    if not cfg_dir.is_dir():
        print("未找到 pipeline/configs/")
        return
    print(f"{'简称':<14} {'主线':<10} {'参考锚点':<12} {'成品HTML':<8} {'最新门禁'}")
    print("-" * 72)
    for c in sorted(cfg_dir.glob("*构建配置.json")):
        if "v3" in c.stem.lower():
            continue
        cfg = json.loads(c.read_text(encoding="utf-8"))
        short = c.stem.replace("构建配置", "")
        mainline = cfg.get("mainline", "-")
        anc = cfg.get("reference_anchor")
        anc_s = f"已锚定({anc.get('domain', '?')})" if anc else "未声明"
        html_ok = "有" if (root / f"{Path(cfg['output']).stem}.html").is_file() else "无"
        rep_p = root / "checks" / "reports" / f"{short}-audit.json"
        if rep_p.is_file():
            rj = json.loads(rep_p.read_text(encoding="utf-8"))
            aud_s = f"{'PASS' if rj.get('PASS') else 'FAIL'} (err={rj.get('error_count', '?')}, warn={rj.get('warning_count', '?')})"
        else:
            aud_s = "-"
        print(f"{short:<14} {mainline:<10} {anc_s:<12} {html_ok:<8} {aud_s}")


def main():
    ap = argparse.ArgumentParser(description="v4 Hybrid 讲义统一 CLI（两层切分：S1–S4 语义参考 + 工具编测托底）")
    ap.add_argument("--root", help="讲义项目根目录（默认自动向上探测 project.json）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ref = sub.add_parser("ref", help="开工第一步：解析并输出本领域必读 S1–S4 语义切片与精读看点")
    p_ref.add_argument("--domain", choices=list(SKILL_DOMAIN_DEFAULTS), help="学科域：math | physics | prob | research")
    p_ref.add_argument("--course", help="按已有课程简称自动读取其绑定领域")
    p_ref.add_argument("--unit1", help="本课已过门禁的 Unit 1 源稿路径（作为 S4 活体锚点）")
    p_ref.add_argument("--extract-s1-toc", action="store_true", help="自动抽取旧黄金讲义的 h2/h3 目录骨架预览")
    p_ref.add_argument("--print-subagent-brief", action="store_true", help="输出可直接贴入子代理 Prompt 的强制参考锚定块")
    p_ref.add_argument("--json", action="store_true", help="输出 JSON")
    p_ref.set_defaults(func=cmd_ref)

    p_init = sub.add_parser("init", help="新建讲义项目或加一门新课，并自动固化参考锚点")
    p_init.add_argument("nn", help="两位课程编号，如 09")
    p_init.add_argument("course", help="完整课程名")
    p_init.add_argument("short", help="简称前缀")
    p_init.add_argument("--domain", default="math", choices=list(SKILL_DOMAIN_DEFAULTS))
    p_init.add_argument("--mainline", required=True)
    p_init.add_argument("--input", required=True)
    p_init.add_argument("--kicker", default="LECTURE NOTES")
    p_init.add_argument("--source", default="")
    p_init.set_defaults(func=cmd_init)

    p_bld = sub.add_parser("build", help="一键编译：Markdown → 底稿 → v4 Hybrid 成品（可选顺手门禁）")
    p_bld.add_argument("target", help="课程简称（如 偏微）或构建配置路径")
    p_bld.add_argument("--draft-only", action="store_true", help="仅编 Pandoc 底稿，不套 v4 Hybrid 壳子")
    p_bld.add_argument("--audit", action="store_true", help="编译后自动跑静态门禁")
    p_bld.add_argument("--browser", action="store_true", help="编译后自动跑含 Playwright 四视口的完整门禁")
    p_bld.add_argument("--shots", help="抽样截图保存目录")
    p_bld.add_argument("--record", help="覆盖自动匹配的制作记录路径")
    p_bld.add_argument("--report", help="覆盖自动生成的报告路径")
    p_bld.set_defaults(func=cmd_build)

    p_aud = sub.add_parser("audit", help="一键门禁验收（自动匹配 HTML、配置、制作记录与报告路径）")
    p_aud.add_argument("target", help="课程简称（如 偏微）或构建配置路径")
    p_aud.add_argument("--browser", action="store_true", help="启用 Playwright 四视口实测与 756px 抽样截图")
    p_aud.add_argument("--shots", help="抽样截图保存目录（默认 /tmp/<简称>_qa_shots）")
    p_aud.add_argument("--record", help="制作记录路径（默认自动匹配 docs/courses/）")
    p_aud.add_argument("--report", help="报告保存路径（默认 checks/reports/<简称>-audit.json）")
    p_aud.set_defaults(func=cmd_audit)

    p_st = sub.add_parser("status", help="查看全仓课程、参考锚点与最新门禁状态")
    p_st.set_defaults(func=cmd_status)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

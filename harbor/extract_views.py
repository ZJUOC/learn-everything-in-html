#!/usr/bin/env python3
"""Harbor 视图剥离器与静态认知阻力检测（Test 4）。

从任意讲义 Markdown 源稿生成三份隔离视图：
  1. lecture_study.md  — 去除所有练习的 <details>（提示/解析/解答/核对），保留完整正文与例题，用于 Test 1 闭卷学习
  2. lecture_skim.md   — 仅保留 ~15% 视觉骨架（标题 + 五大色块标题 + 结论/易错块 + 表格 + 例题思路），用于 Test 3 30秒扫读/回召测试
  3. static_friction.json — Test 4 纯代码静态认知阻力指标（跳步词、>260字无锚词长灰墙、主干篇幅密度）
"""
import argparse
import json
import re
from pathlib import Path

LAZY_JUMP_RE = re.compile(r"(?:易得|显然可得|不难验证|不难看出|不难证明|读者自证|留给读者|同理可得)")


def strip_details(md: str) -> str:
    """移除全部 <details>...</details> 折叠答案，防止学生代理偷看练习解析。"""
    return re.sub(r"<details>.*?</details>", "", md, flags=re.S).strip() + "\n"


def extract_skim_skeleton(md: str) -> str:
    """抽取 15% 视觉骨架：所有标题 + 蓝/紫/红块（result/theorem/definition/warning）摘要 + 表格 + 例题思路句。"""
    study = strip_details(md)
    lines = study.splitlines()
    out = []
    in_block = None  # kind of ::: {.block .xxx}
    keep_block = False
    in_example = False
    for line in lines:
        s = line.strip()
        if re.match(r"^#{1,4}\s+", s):
            out.append(line)
            continue
        m_blk = re.match(r"^:::\s*\{\.block\s+\.(\w+)\}", s)
        if m_blk:
            in_block = m_blk.group(1)
            keep_block = in_block in ("result", "warning", "theorem", "definition")
            in_example = in_block == "example"
            if keep_block or in_example:
                out.append(line)
            continue
        if s == ":::" and in_block is not None:
            if keep_block or in_example:
                out.append(line)
            in_block = None
            keep_block = False
            in_example = False
            continue
        if keep_block:
            out.append(line)
        elif in_example:
            # 例题块只保留标题行和 **思路。** / **检验。**，模拟 30 秒扫读
            if s.startswith(("**例", "**变式", "**思路", "**检验")):
                out.append(line)
        elif s.startswith("|"):
            out.append(line)
    skim = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"
    return skim


def compute_static_friction(md: str) -> dict:
    """Test 4：纯代码静态认知阻力检测（跳步词、长灰墙、主干与折叠比）。"""
    study = strip_details(md)
    total_chars = len(md)
    study_chars = len(study)
    folded_chars = max(0, total_chars - study_chars)

    # 1. 跳步词检测
    lazy_hits = []
    for idx, line in enumerate(md.splitlines(), 1):
        m = LAZY_JUMP_RE.search(line)
        if m:
            lo = max(0, m.start() - 12)
            hi = min(len(line), m.end() + 18)
            lazy_hits.append({"line": idx, "snippet": line[lo:hi].strip()})

    # 2. 长灰墙检测（连续 >260 汉字且无公式 $、无加粗 **、非表格/列表/标题的纯文本段落）
    gray_walls = []
    cur_para = []
    para_start = 1
    for idx, line in enumerate(study.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith(("#", ":::", "|", "!", "-", "*", ">", "$$")) or re.match(r"^\d+\.\s", s):
            if cur_para:
                txt = " ".join(cur_para)
                cjk_len = len(re.findall(r"[\u4e00-\u9fff]", txt))
                if cjk_len > 260 and "**" not in txt and "$" not in txt:
                    gray_walls.append({"line": para_start, "cjk_chars": cjk_len, "preview": txt[:60]})
                cur_para = []
            continue
        if not cur_para:
            para_start = idx
        cur_para.append(s)

    # 3. 骨架压缩比（15% 视觉骨架占比，理想区间 0.12–0.55）
    skim = extract_skim_skeleton(md)
    skim_ratio = round(len(skim) / max(1, study_chars), 3)

    # 4. 静态分（0.0–1.0）
    score = 1.0
    if lazy_hits:
        score -= min(0.5, 0.15 * len(lazy_hits))
    if gray_walls:
        score -= min(0.4, 0.2 * len(gray_walls))
    score = round(max(0.0, score), 3)

    return {
        "PASS": len(lazy_hits) == 0 and len(gray_walls) == 0,
        "score": score,
        "total_chars": total_chars,
        "study_chars": study_chars,
        "folded_chars": folded_chars,
        "skim_chars": len(skim),
        "skim_ratio": skim_ratio,
        "lazy_jump_count": len(lazy_hits),
        "lazy_jumps": lazy_hits[:10],
        "gray_wall_count": len(gray_walls),
        "gray_walls": gray_walls[:10],
    }


def main():
    ap = argparse.ArgumentParser(description="Harbor 讲义视图剥离与静态认知阻力检测")
    ap.add_argument("sources", nargs="+", help="讲义 Markdown 源稿路径（支持多文件按序拼接）")
    ap.add_argument("--out-dir", required=True, help="输出目录")
    args = ap.parse_args()

    md = "\n\n".join(Path(p).read_text(encoding="utf-8") for p in args.sources)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    study = strip_details(md)
    skim = extract_skim_skeleton(md)
    static_rep = compute_static_friction(md)

    (out / "lecture_study.md").write_text(study, encoding="utf-8")
    (out / "lecture_skim.md").write_text(skim, encoding="utf-8")
    (out / "static_friction.json").write_text(json.dumps(static_rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(static_rep, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

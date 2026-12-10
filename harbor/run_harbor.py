#!/usr/bin/env python3
"""Lecture Harbor — 零人类介入（Zero-HITL）讲义“理解性 + 快速学习”题目评测引擎。

采用 Harbor 隔离任务范式 + opencode-go 模型调用 + SymPy 确定性判分器（0 LLM 判数学）：
  • Test 1 · Control vs Treatment（弱模型无讲义裸考 vs 仅看去答案讲义，做未见变式与边界陷阱题）
  • Test 2 · 杠精新手四项二元卡点审计（无动机空降 / 未定义符号 / 推导断链 / 伪检验，强制带行号证据）
  • Test 3 · 30 秒视觉骨架回召测试（仅给 15% 视觉骨架 lecture_skim.md 做未见题，量化“学得快与回召率”）
  • Test 4 · 静态认知阻力检测（跳步词、长灰墙、骨架压缩比）

用法：
  python3 harbor/run_harbor.py \
      --task harbor/tasks/prob_ch5_lln_clt \
      --lecture /tmp/skill_bench/blind_A/ch5.md \
      --student-model opencode-go/glm-5.3-flash \
      --auditor-model opencode-go/deepseek-v4.1-flash \
      --out /tmp/harbor_run_ch5
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from extract_views import strip_details, extract_skim_skeleton, compute_static_friction

TRANSFORMS = standard_transformations + (implicit_multiplication_application,)


def make_bad_stub(md: str) -> str:
    """生成“反例劣质讲义”（Negative Control）：剥掉所有直觉解释、动机、例题解答与易错提醒，只留干瘪标题与裸公式。"""
    study = strip_details(md)
    out = []
    for line in study.splitlines():
        s = line.strip()
        if re.match(r"^#{1,3}\s+", s) or s.startswith("$$") or ("$$" in s):
            out.append(line)
    return "\n".join(out[:260]) + "\n"


def call_student_backend(backend: str, model: str, prompt: str, timeout: int = 180) -> dict:
    """统一多后端调用：支持 opencode（opencode-go/*）、mlx（本机 Apple Silicon 4B 如 gemma-4-4b）与 ollama（本机 gemma4:4b）。"""
    if backend == "mlx":
        t0 = time.monotonic()
        cmd = [
            "mlx_lm.generate", "--model", model,
            "--prompt", prompt, "--max-tokens", "1024", "--temp", "0.1", "--verbose", "False",
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"ok": False, "returncode": -1, "elapsed_s": round(time.monotonic() - t0, 2),
                    "tool_calls": [], "cheat_detected": False, "tokens": {}, "text": "", "stderr": "TimeoutExpired"}
        return {
            "ok": proc.returncode == 0 and bool(proc.stdout.strip()),
            "returncode": proc.returncode, "elapsed_s": round(time.monotonic() - t0, 2),
            "tool_calls": [], "cheat_detected": False, "tokens": {}, "text": proc.stdout.strip(),
            "stderr": proc.stderr[-300:] if proc.returncode != 0 else "",
        }
    if backend == "ollama":
        t0 = time.monotonic()
        import urllib.request
        payload = json.dumps({
            "model": model, "prompt": prompt, "stream": False,
            "options": {"temperature": 0.1, "num_ctx": 16384},
        }).encode("utf-8")
        req = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=payload,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = json.loads(r.read().decode("utf-8"))
            txt = body.get("response", "").strip()
            return {"ok": bool(txt), "returncode": 0, "elapsed_s": round(time.monotonic() - t0, 2),
                    "tool_calls": [], "cheat_detected": False, "tokens": {}, "text": txt, "stderr": ""}
        except Exception as e:
            return {"ok": False, "returncode": -1, "elapsed_s": round(time.monotonic() - t0, 2),
                    "tool_calls": [], "cheat_detected": False, "tokens": {}, "text": "", "stderr": str(e)}
    return call_opencode(model, prompt, timeout=timeout)


def call_opencode(model: str, prompt: str, timeout: int = 180) -> dict:
    """在完全隔离的空沙箱目录调用 opencode run --format json --archived（正文内联防工具卡顿，并检测是否违规调用工具）。"""
    with tempfile.TemporaryDirectory(prefix="harbor_sandbox_") as sandbox:
        cmd = ["opencode", "run", "-m", model, "--format", "json", "--archived", prompt]
        t0 = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                cwd=sandbox,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {
                "ok": False, "returncode": -1, "elapsed_s": round(time.monotonic() - t0, 2),
                "tool_calls": [], "cheat_detected": False, "tokens": {}, "text": "",
                "stderr": f"TimeoutExpired ({timeout}s)",
            }
        elapsed = round(time.monotonic() - t0, 2)

    texts = []
    tool_calls = []
    tokens = {}
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        et = ev.get("type", "")
        part = ev.get("part") or {}
        if et == "text" and part.get("text"):
            texts.append(part["text"])
        elif "tool" in et or part.get("type") in ("tool", "tool-invocation", "tool_use"):
            tool_calls.append(part.get("tool") or part.get("name") or et)
        elif et == "step_finish" and part.get("tokens"):
            tokens = part["tokens"]

    raw_text = "\n".join(texts).strip()
    return {
        "ok": proc.returncode == 0 and bool(raw_text),
        "returncode": proc.returncode,
        "elapsed_s": elapsed,
        "tool_calls": tool_calls,
        "cheat_detected": len(tool_calls) > 0,
        "tokens": tokens,
        "text": raw_text,
        "stderr": proc.stderr[-300:] if proc.returncode != 0 else "",
    }


def extract_json_payload(text: str) -> dict | None:
    """从模型输出中提取最外层 JSON 对象（容忍 Markdown 代码块包裹）。"""
    s = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", s, flags=re.S)
    if m:
        s = m.group(1)
    else:
        lo, hi = s.find("{"), s.rfind("}")
        if lo != -1 and hi > lo:
            s = s[lo:hi + 1]
    try:
        return json.loads(s)
    except Exception:
        return None


def grade_single_answer(student_val, spec: dict) -> tuple[bool, str]:
    """确定性 SymPy / 数值 / 布尔 / 关键词判分器（绝不用 LLM 判数学题）。"""
    if student_val is None:
        return False, "缺失答案"
    gtype = spec["type"]
    raw = str(student_val).strip()
    if gtype == "bool":
        truth = bool(spec["expected"])
        low = raw.lower()
        parsed = None
        if low in ("true", "yes", "1", "能", "可以", "成立", "适用"):
            parsed = True
        elif low in ("false", "no", "0", "不能", "不可以", "不成立", "不适用"):
            parsed = False
        if parsed is None:
            return False, f"无法解析布尔值: {raw!r}"
        return parsed == truth, f"got={parsed}, expected={truth}"

    if gtype == "numeric":
        expected = float(spec["expected"])
        tol = float(spec.get("tol", 1e-3))
        # 允许模型输出分数如 "5/12" 或小数 "0.4167" 或百分数 "41.67%"
        cleaned = raw.replace(" ", "")
        is_pct = cleaned.endswith("%")
        if is_pct:
            cleaned = cleaned[:-1]
        try:
            val = float(sp.N(parse_expr(cleaned, transformations=TRANSFORMS)))
            if is_pct and expected <= 1.0:
                val /= 100.0
        except Exception as e:
            return False, f"数值解析失败 ({raw!r}): {e}"
        ok = abs(val - expected) <= tol
        return ok, f"got={val:.6g}, expected={expected:.6g}, tol={tol}"

    if gtype == "sympy":
        expected_str = spec["expected"]
        var_names = spec.get("vars", [])
        locals_map = {v: sp.Symbol(v, positive=True) for v in var_names}
        locals_map.update({"pi": sp.pi, "E": sp.E, "e": sp.E, "sqrt": sp.sqrt, "ln": sp.log, "log": sp.log})
        cleaned = raw.replace("^", "**").replace(" ", "")
        try:
            e_stu = parse_expr(cleaned, local_dict=locals_map, transformations=TRANSFORMS)
            e_exp = parse_expr(expected_str, local_dict=locals_map, transformations=TRANSFORMS)
            diff = sp.simplify(e_stu - e_exp)
            ok = diff == 0
            if not ok:
                # 兜底数值点抽样验证（防止 simplify 化不尽）
                subs = {locals_map[v]: 1.37 + 0.29 * i for i, v in enumerate(var_names)}
                ok = abs(complex(sp.N(diff.subs(subs)))) < 1e-7
            return ok, f"got={e_stu}, expected={e_exp}"
        except Exception as e:
            return False, f"符号解析失败 ({raw!r}): {e}"

    if gtype == "choice":
        expected = str(spec["expected"]).strip().upper()
        m = re.search(r"[A-D]", raw.upper())
        got = m.group(0) if m else raw.upper()
        return got == expected, f"got={got}, expected={expected}"

    return False, f"未知判分类型: {gtype}"


def run_problem_exam(model: str, problems: list[dict], mode_name: str, lecture_file: Path | None, backend: str = "opencode") -> dict:
    """运行整套未见变式题（Control 无讲义 / Treatment 去答案讲义 / Skim 15% 骨架）。"""
    prob_lines = []
    for p in problems:
        prob_lines.append(
            f"- 题号 `{p['id']}`（{p['archetype']}）：{p['prompt']}\n"
            f"  输出格式要求：{p['format_hint']}"
        )
    probs_block = "\n".join(prob_lines)

    if lecture_file is None:
        role_note = "你是一名正在参加闭卷测试的大二本科生。不要调用任何外部工具、脚本或文件，直接心算/笔算作答。"
    elif mode_name == "skim":
        role_note = (
            "你是一名考前只有 2 分钟复习时间的本科生。附件是本讲义的精简骨架（仅含标题、结论表、易错块与思路）。"
            "请严格只依据附件中的方法与步骤解答下列题目；严禁调用任何工具或计算器脚本。"
        )
    else:
        role_note = (
            "你是一名第一次学习本章的本科生。附件是一份去掉了习题答案的完整讲义。"
            "请严格依据附件讲义的方法、定理条件与步骤解答下列未见变式题，并在每题写出你所依据的讲义定理/结论编号；"
            "严禁调用任何工具、终端或脚本。"
        )

    material_block = ""
    if lecture_file is not None:
        material_block = (
            "\n\n=== 以下是唯一允许参考的讲义内容（严禁读取外部文件或调用任何工具） ===\n"
            + lecture_file.read_text(encoding="utf-8")
            + "\n=== 讲义内容结束 ===\n"
        )

    prompt = (
        f"{role_note}{material_block}\n\n"
        f"请依次解答以下 {len(problems)} 道题目：\n{probs_block}\n\n"
        "请只输出一个合法 JSON 对象（不要额外解释文字，不要调用任何工具），格式严格如下：\n"
        "{\n"
        '  "answers": {\n'
        '    "<题号>": {"value": "<按格式要求的最终答案>", "method_used": "<一句话说明所用定理/步骤或判别依据>"}\n'
        "  }\n"
        "}"
    )

    resp = call_student_backend(backend, model, prompt)
    parsed = extract_json_payload(resp["text"]) if resp["ok"] else None
    ans_map = (parsed or {}).get("answers", {}) if isinstance(parsed, dict) else {}

    per_prob = []
    passed = 0
    for p in problems:
        pid = p["id"]
        entry = ans_map.get(pid)
        val = entry.get("value") if isinstance(entry, dict) else entry
        method = entry.get("method_used", "") if isinstance(entry, dict) else ""
        ok, detail = grade_single_answer(val, p["grader"])
        # 若该题要求必含特定判别关键词（如陷阱题须点明原因），补充校验
        if ok and p.get("must_mention_any"):
            if not any(kw in method for kw in p["must_mention_any"]):
                ok = False
                detail += f" | 理由未命中关键前提词 {p['must_mention_any']}"
        if ok:
            passed += 1
        per_prob.append({
            "id": pid,
            "archetype": p["archetype"],
            "PASS": ok,
            "student_value": val,
            "method_used": method[:120],
            "grade_detail": detail,
        })

    acc = round(passed / max(1, len(problems)), 3)
    return {
        "mode": mode_name,
        "model": model,
        "elapsed_s": resp["elapsed_s"],
        "cheat_detected": resp["cheat_detected"],
        "tool_calls": resp["tool_calls"],
        "tokens": resp["tokens"],
        "passed": passed,
        "total": len(problems),
        "accuracy": acc,
        "parse_ok": parsed is not None,
        "per_problem": per_prob,
    }


def run_novice_friction_audit(model: str, study_md: Path) -> dict:
    """Test 2：杠精新手四项二元事实卡点审计（禁止打主观分，强制输出行号证据）。"""
    # 给讲义加上行号，确保审计器报出的行号可精确回溯
    numbered_lines = [
        f"L{i:04d}: {ln}" for i, ln in enumerate(study_md.read_text(encoding="utf-8").splitlines(), 1)
    ]
    numbered_text = "\n".join(numbered_lines)
    numbered_path = study_md.parent / "lecture_study_numbered.md"
    numbered_path.write_text(numbered_text, encoding="utf-8")

    prompt = (
        "你是一名严格挑刺的“零基础大二新生审查员”。请逐行阅读下方带行号 `L0001:` 的讲义，**严禁调用任何外部工具**，"
        "也不要给模糊的主观打分，只严格检查以下 4 项二元客观缺陷（确实有明显卡点才报，不要鸡蛋里挑骨头）：\n"
        "1. `unmotivated_construction`（无动机空降构造）：文中出现“令 v=... / 作变换 / 构造辅助函数”等关键构造时，其前两句是否未说明“为了消去谁或解决什么卡点”；\n"
        "2. `undefined_symbol`（未定义符号）：非标准记号首次出现时，前文与当句均未说明其含义；\n"
        "3. `derivation_gap`（推导断链）：定理证明或例题解答中，相邻两式之间跳过了令初学者卡壳的关键变形或定理依据；\n"
        "4. `empty_check`（伪检验）：例题的 `检验。` 只写了空洞的“代入成立”，未给出实质核验（如回代关键项、量纲、极端值、对称性、等价法）。\n\n"
        "=== 带行号讲义正文 ===\n"
        f"{numbered_text}\n"
        "=== 正文结束 ===\n\n"
        "请只输出一个合法 JSON 对象（不要调用任何工具）：\n"
        "{\n"
        '  "blocking_issues": [\n'
        '    {"category": "unmotivated_construction|undefined_symbol|derivation_gap|empty_check", "line": "L0123", "quote": "原文片段", "why_novice_stalls": "初学者卡在哪", "suggested_fix": "补一句话改法"}\n'
        "  ],\n"
        '  "minor_suggestions": [\n'
        '    {"line": "L0123", "note": "可选润色建议"}\n'
        "  ]\n"
        "}"
    )

    resp = call_student_backend(backend, model, prompt)
    parsed = extract_json_payload(resp["text"]) if resp["ok"] else None
    blocking = (parsed or {}).get("blocking_issues", []) if isinstance(parsed, dict) else []
    minor = (parsed or {}).get("minor_suggestions", []) if isinstance(parsed, dict) else []
    score = round(max(0.0, 1.0 - 0.25 * len(blocking)), 3) if parsed is not None else 0.0
    return {
        "model": model,
        "elapsed_s": resp["elapsed_s"],
        "cheat_detected": resp["cheat_detected"],
        "parse_ok": parsed is not None,
        "blocking_count": len(blocking),
        "minor_count": len(minor),
        "score": score,
        "PASS": parsed is not None and len(blocking) == 0,
        "blocking_issues": blocking,
        "minor_suggestions": minor[:8],
    }


def main():
    ap = argparse.ArgumentParser(description="Lecture Harbor 零人类介入理解性题目评测引擎")
    ap.add_argument("--task", required=True, help="Harbor 任务目录（含 problems.json）")
    ap.add_argument("--lecture", nargs="+", required=True, help="待测讲义 Markdown 源稿路径")
    ap.add_argument("--student-backend", choices=["opencode", "mlx", "ollama"], default="opencode",
                    help="弱学生模型后端：opencode（默认）| mlx（本机 4B 如 mlx-community/gemma-4-e4b-it-4bit）| ollama（本机 gemma4:4b）")
    ap.add_argument("--student-model", default="opencode/muse-ember-1.1-free", help="弱模型新生代理（选足够弱的模型保证 Control <= 0.60）")
    ap.add_argument("--auditor-model", default="opencode-go/qwen3.8-flash", help="杠精新手挑刺代理（默认 opencode-go/qwen3.8-flash）")
    ap.add_argument("--negative-control", action="store_true", help="同时跑反例劣质讲义（仅留干瘪公式），验证 Verifier 能区分好/坏讲义")
    ap.add_argument("--skip-friction", action="store_true", help="跳过 Test 2 审计（快速校准学生模型筛选性时用）")
    ap.add_argument("--out", required=True, help="评测产物输出目录")
    args = ap.parse_args()

    task_dir = Path(args.task).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    task_data = json.loads((task_dir / "problems.json").read_text(encoding="utf-8"))
    problems = task_data["problems"]

    # 1. 生成隔离视图 + Test 4 静态认知阻力
    raw_md = "\n\n".join(Path(p).read_text(encoding="utf-8") for p in args.lecture)
    study_path = out_dir / "lecture_study.md"
    skim_path = out_dir / "lecture_skim.md"
    bad_path = out_dir / "lecture_bad_stub.md"
    study_path.write_text(strip_details(raw_md), encoding="utf-8")
    skim_path.write_text(extract_skim_skeleton(raw_md), encoding="utf-8")
    if args.negative_control:
        bad_path.write_text(make_bad_stub(raw_md), encoding="utf-8")
    test4 = compute_static_friction(raw_md)

    # 2. 并发执行 Control / Treatment / Skim / Negative Control / Novice Friction Audit
    max_w = 1 if args.student_backend in ("mlx", "ollama") else 5
    with ThreadPoolExecutor(max_workers=max_w) as pool:
        f_ctrl = pool.submit(run_problem_exam, args.student_model, problems, "control", None, args.student_backend)
        f_trt = pool.submit(run_problem_exam, args.student_model, problems, "treatment", study_path, args.student_backend)
        f_skim = pool.submit(run_problem_exam, args.student_model, problems, "skim", skim_path, args.student_backend)
        f_bad = pool.submit(run_problem_exam, args.student_model, problems, "bad_stub", bad_path, args.student_backend) if args.negative_control else None
        f_fric = None if args.skip_friction else pool.submit(run_novice_friction_audit, args.auditor_model, study_path)
        test1_control = f_ctrl.result()
        test1_treatment = f_trt.result()
        test3_skim = f_skim.result()
        test_bad_stub = f_bad.result() if f_bad else None
        test2_friction = f_fric.result() if f_fric else {"PASS": True, "score": 1.0, "blocking_count": 0, "cheat_detected": False, "skipped": True}

    # 5. Verifier 筛选性硬校检（严禁天花板假 PASS！）
    r_transfer = test1_treatment["accuracy"]
    raw_lift = test1_treatment["accuracy"] - test1_control["accuracy"]
    ceiling_effect = test1_control["accuracy"] > 0.60
    bad_stub_separation = (r_transfer - test_bad_stub["accuracy"]) if test_bad_stub else None
    verifier_valid = not ceiling_effect
    verifier_reason = (
        f"CEILING_EFFECT: 裸考 Control={test1_control['accuracy']:.2f} > 0.60，学生模型过强或题过简单，Verifier 无筛选性！"
        if ceiling_effect else "OK: Control <= 0.60，具备有效筛选性"
    )
    if ceiling_effect:
        r_lift = 0.0
    else:
        r_lift = round(max(0.0, min(1.0, raw_lift / 0.40)), 3)
    r_skim = test3_skim["accuracy"]
    r_friction = test2_friction["score"]
    r_static = test4["score"]

    total_reward = round(
        0.40 * r_transfer
        + 0.20 * r_lift
        + 0.15 * r_skim
        + 0.15 * r_friction
        + 0.10 * r_static,
        3,
    )
    any_cheat = any(
        x["cheat_detected"] for x in (test1_control, test1_treatment, test3_skim, test2_friction) if x
    )
    overall_pass = verifier_valid and (not any_cheat) and r_transfer >= 0.80 and total_reward >= 0.75

    reward = {
        "task": task_data.get("task_id", task_dir.name),
        "lecture": [str(Path(p).resolve()) for p in args.lecture],
        "models": {"student_backend": args.student_backend, "student": args.student_model, "auditor": args.auditor_model},
        "verifier_valid": verifier_valid,
        "verifier_reason": verifier_reason,
        "PASS": overall_pass,
        "cheat_detected": any_cheat,
        "reward_total": total_reward,
        "sub_rewards": {
            "R_transfer (40%)": r_transfer,
            "R_lift (20%)": r_lift,
            "R_skim (15%)": r_skim,
            "R_friction (15%)": r_friction,
            "R_static (10%)": r_static,
        },
        "lift_delta": round(raw_lift, 3),
        "bad_stub_separation": round(bad_stub_separation, 3) if bad_stub_separation is not None else None,
        "test1_control": test1_control,
        "test1_treatment": test1_treatment,
        "test_bad_stub": test_bad_stub,
        "test3_skim": test3_skim,
        "test2_friction": test2_friction,
        "test4_static": test4,
    }
    (out_dir / "reward.json").write_text(json.dumps(reward, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "verifier_valid": verifier_valid,
        "verifier_reason": verifier_reason,
        "PASS": overall_pass,
        "reward_total": total_reward,
        "control_acc": test1_control["accuracy"],
        "bad_stub_acc": test_bad_stub["accuracy"] if test_bad_stub else None,
        "treatment_acc": test1_treatment["accuracy"],
        "skim_acc": test3_skim["accuracy"],
        "lift_delta": round(raw_lift, 3),
        "blocking_friction": test2_friction["blocking_count"],
        "cheat_detected": any_cheat,
    }, ensure_ascii=False, indent=2))
    sys.exit(0 if overall_pass else 1)


if __name__ == "__main__":
    main()

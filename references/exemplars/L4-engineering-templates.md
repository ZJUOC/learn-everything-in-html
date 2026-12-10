# L4 工程配置、核验脚本与排版模板（Engineering Layer）

> **架构层级**：L4 工程实现层。确保**任意一台电脑、任意空白项目**都能开箱跑通 `build_lecture.py` → `build_hybrid.py` → `audit_lecture.py --browser --shots` 且零配置猜错。

---

## 一、最小可运行 `config.json`（异机零字体依赖也能直接跑通）

```json
{
  "sources": ["ch1.md"],
  "merged": "merged.md",
  "output": "draft.html",
  "root": ".",
  "pagetitle": "概率论与数理统计 · 大数定律与中心极限定理",
  "course": "概率论与数理统计",
  "coursesub": "第 5 章学习讲义（例题驱动版）",
  "crumb": "课程讲义 / 概率论与数理统计",
  "kicker": "PROBABILITY & STATISTICS",
  "footer": "本讲义依据课堂转写与教材整理改写。",
  "latinfontdir": "",
  "cjkfont": "",
  "mainline": "例题驱动",
  "input": "课堂转写"
}
```
> 若本机有 `AnthropicSerif.woff2` / `SourceHanSerifCN-Subset.woff2`，填对应相对路径（如 `资源/物理字体`）；留空时 `build_lecture.py` 与 `build_hybrid.py` 自动回退系统宋体/无衬线字体，**不报 404、不报错**。

---

## 二、`## 覆盖表` 与不适用豁免标准写法（`coverage_check.py` 精确契约）

```markdown
## 覆盖表

不适用来源：思考题（本讲范围无对应教材思考题）

| 来源条目 | 类型 | 处理 | 讲义位置 |
|---|---|---|---|
| 课件例 1（均匀分布算术平均三问） | 课件题 | 讲解 | 例 3 |
| 作业五 A3（独立变量差切比雪夫上界） | 作业 | 讲解 | 例 1 |
| 作业五 B2（二项频率下界） | 作业 | 习题 | 习题 1 |
| 依概率收敛（convergence in probability） | 术语 | 讲解 | 定义 1 |
| 大数定律与中心极限定理区别 | 对比 | 讲解 | 结论 2 |
| 构造算术平均三步法 | 方法 | 讲解 | 结论 1 |
| 课堂讨论：为什么连续映射保持独立同分布 | 课堂讨论 | 讲解 | #lln-chebyshev |
```
> 规则：① 每个 `术语` 括号前的词必须在正文中加粗（`**依概率收敛**`）或出现在块标题；② 每行 `处理` 只写一个值（`讲解 / 习题 / 折叠 / 带过 / 同类`）。

---

## 三、独立 SymPy / 数值核验脚本模板（`checks/validators/validate_<简称>.py`）

要求：**核验每个中间式与最终答案**（不能只抄最终数值断言），输出 JSON 报告，全部 `assert` 通过才算过关：

```python
#!/usr/bin/env python3
import json
import sympy as sp

checks = []

def verify(name, cond, detail=""):
    assert cond, f"FAILED: {name} ({detail})"
    checks.append({"name": name, "PASS": True, "detail": detail})

# 示例：核验 Duhamel 例 21 全部中间式与 PDE 回代
x, t, tau, xi = sp.symbols("x t tau xi", real=True)
inner = sp.integrate(sp.sin(xi), (xi, x - (t - tau), x + (t - tau)))
verify("例21_内层空间积分", sp.simplify(inner - 2 * sp.sin(x) * sp.sin(t - tau)) == 0)
u = sp.Rational(1, 2) * sp.integrate(tau * inner, (tau, 0, t))
verify("例21_最终解", sp.simplify(u - sp.sin(x) * (t - sp.sin(t))) == 0)
verify("例21_回代方程", sp.simplify(sp.diff(u, t, 2) - sp.diff(u, x, 2) - t * sp.sin(x)) == 0)
verify("例21_双零初值", u.subs(t, 0) == 0 and sp.diff(u, t).subs(t, 0) == 0)

print(json.dumps({"PASS": True, "total": len(checks), "checks": checks}, ensure_ascii=False, indent=2))
```

---

## 四、一键编译与全自动门禁命令（标准闭环）

```bash
S=~/.claude/skills/learn-everything-in-html/scripts
python3 "$S/build_lecture.py" "config.json"
python3 "$S/build_hybrid.py" "config.json" "output.html"
python3 "$S/audit_lecture.py" "output.html" \
  --config "config.json" --record "record.md" \
  --browser --shots /tmp/qa_shots --report "audit.json"
```

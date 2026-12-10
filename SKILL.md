---
name: learn-everything-in-html
description: Learn everything in HTML（v4 Hybrid 参考对齐 + 自动化门禁版）：把学习材料做成可独立自学、同时原生适配桌面端与 iPad mini 8（横/竖屏）的 HTML 讲义。采用“Markdown 真源（五大语义色块 + 覆盖表 + 真题/例题驱动）+ 响应式书刊壳子（三档折叠、柔光锚点、聚光导读、3x 灯箱、4 重 MathML 净化）+ 金标准样板与量化画像门禁”一体化框架。三种输入：课堂转写（含嵌图 DOCX）+ 课件 + 教材；只有一本教材（含扫描版 PDF）；一个领域或科研方向（论文、综述、网页或主题）。用户说“做讲义/把这本书做成讲义/我想学某个领域或方向/更新讲义/接着做某门课/资料齐了可以做了/重建讲义”或提到 高效讲义、转写、课件、教材 时使用。
---

# Learn everything in HTML · 讲义制作（v4 Reference-First 参考锚定与统一 CLI 框架）

> **核心黄金论点（来自实战验证）**：只要 Agent 在动笔前**完整精读并锚定同领域的历史高分讲义**，写出来的讲义在理解性、节奏与排版上就不会跑偏。本 Skill 通过 **“黄金参考包解析（`lecture.py ref`）+ 配置固化锚点（`reference_anchor`）+ 写前双契约 + 一键编译净化与多端门禁（`lecture.py build --browser`）”** 把“必先参考旧讲义”变成机械化、不可绕过的标准动作。

`S` = 本 Skill 的 `scripts/`（`~/.claude/skills/learn-everything-in-html/scripts`）。
`CLI` = 优先用项目内 `python3 pipeline/scripts/lecture.py`，跨机/空白仓直接用 `python3 $S/lecture.py`。
`ROOT` = 讲义项目目录，按顺序取：`--root` → 环境变量 `LECTURE_ROOT` → 当前目录或其上级含 `project.json` 的目录 → 当前目录。新项目用 `lecture.py init` 创建。

## 一、两层职责切分与 S1–S4 语义参考体系（先分清“工具托底”与“必须精读”）

> **为什么必须两层切分**：把旧讲义整篇当模板抄，会浪费大量上下文去临摹 HTML/MathML/折行等“工具本可确定性解决”的琐事，反而稀释对“一读就懂”的语感迁移。正确做法是**把确定性规则全部下沉到编译与门禁，把约 ~6,000 字的精读上下文 100% 留给 S1–S4 四个语义切片**。

1. **Plane A · 工具直接编测层（写作时零临摹负担，由 `lecture.py build --browser` + SymPy 100% 兜底）**：
   - 书刊壳子、五大色块、iPad/桌面响应、三档折叠与 3× 灯箱（`build_hybrid.py`）；
   - MathML Core 6 项红线（重音/矢量归中、拉伸括号 `<mrow>`、下标撇号还原、裸块级补包、0 `<merror>`、0 裸 `$`）；
   - 四视口（`756px md/lg`、`1158px`、`1440px`）0 横向溢出与 0 公式裁切（自动反查 `正文N.md:行号`）；
   - `format_check`、`coverage_check` 100%、`baseline-profiles.json` 硬阈值、`reference_anchor` 有效性、隐私拦截与 SymPy 独立算术验算。
2. **Plane B · S1–S4 语义理解参考层（工具测不出来，动笔前必须通过 `lecture.py ref --domain <域> --extract-s1-toc` 拉取并精读）**：

| 语义切片（预算 ~6,000 字） | 必须迁走的语义看点（What to Emulate） | 解析优先级（本仓优先 → Skill 内置兜底） |
|---|---|---|
| **S1 · 宏观主线与标题（~1.5k 字）** | 全书如何用一条解题/研究主线串起变式；标题如何落在“教材严谨骨架 × 主线推进”；Unit 0 如何在 30 秒立全局地图 | 本仓 `references/catalog.json` 篇首+目录树 → `exemplars/L1-book-architecture.md` + `gold-specimens/specimen-blueprint-and-titles.md` |
| **S2 · 完整黄金单节（无省略，~3k 字）** | 动机先行 → 例题拉出理论 → 物理/几何/概率直觉翻译 → 关键步写明“凭什么” → 次要计算折进零剧透折叠 | 本仓同学科高分单节 → Skill 无删节范本：`exemplars/L2-section-{math-pde,physics-em,prob-stats}.md` |
| **S3 · 讲法微操正反对照（~1.5k 字）** | 杜绝符号空降、把“注意计算”升级为“错因机理 + 边界反转口诀”、每节完成读者三问自查 | `exemplars/L3-pedagogy-contrasts.md`（6 组晦涩跳步 ❌ → 一读就懂 ✅） |
| **S4 · 本课 Unit 1 活体锚点** | 锁定全书跨章记号水位、例题拆步粒度与主线回扣话术，杜绝后半程退化 | 本课过门禁的 Unit 1 源稿（写 Unit 2–N 及派子代理时通过 `lecture.py ref --unit1 ... --print-subagent-brief` 自动注入） |

- **项目与本课上下文**：先读 `ROOT/AGENTS.md`、`ROOT/project.json` 与本课制作记录（`docs/courses/...`）。
- **按需查阅**：主线细则 `references/mainlines.md`、完整避坑清单 `references/standards.md`、非转写输入 `references/inputs.md`、真题库 `references/exam-bank.md`、多代理协作 `references/collaboration.md`、旧版 v2 阅读器维护 `references/reader.md`。

## 二、省 token 与高质量纪律

1. **脚本代替探索**：新材料用 `new_materials.py <材料目录>`，处理完用 `--mark` 登记；不手工 `ls`/比对。
2. **每份材料只读一遍**：转写、教材页按顺序读完即记结构化要点（题干、方法、口误、作业线索），不再回头重读。
3. **图先看总览**：contact sheet 一张 20 图，只放大关键帧或手写推导页。
4. **写一次，查摘要**：正文每块 ≤25k 字符一次写入；改错直接用 `audit_lecture.py` 输出的 `正文N.md:行号` 精准编辑，绝不重读成品 HTML。
5. **机检为主 + 4 张抽样截图必看**：`audit_lecture.py --browser --shots` 用 DOM 读数覆盖 100% 公式/视口，同时自动输出 4 张 756px 抽样图，交付前**必须用视觉读取核对一遍**（专抓 DOM 难以察觉的字体/重音/撇号瑕疵）。
6. **正文、看图、自绘图绝不交给弱模型**（禁止小模型主笔）。多人/多代理分单元写作时，必须先过“单单元校准门禁”，并给每个子代理下发同一份 `specimen-section.md` 与已批准的《骨架契约》。

## 三、标准流程（含两道写前契约与一键门禁）

### 阶段 A · 面向期末考、搜集历年真题库与覆盖表
0. **定输入、范围与主线（课程类默认面向期末考）**：
   - 判别输入类型（课堂转写 / 单本教材 / 领域科研，`references/inputs.md`）。
   - **课程类讲义默认面向期末考，首选 `真题驱动` 主线**（仅领域/科研类用 `问题驱动` / `论文精读`，不提供应试主线；仅当课程确实无历年卷且用户确认放弃时才退回 `例题驱动`）。配置已有 `mainline` 则直接沿用。
   - 新课用 `python3 $S/lecture.py init <NN> <课程名> <简称> --domain <math|physics|prob|research> --mainline 真题驱动 --input <输入类型> --source "<范围>"` 初始化（自动建立 `references/catalog.json` 并把 `reference_anchor` 写入构建配置与制作记录）。
   - 已有项目开工写作前，先运行 `python3 pipeline/scripts/lecture.py ref --domain <域> --extract-s1-toc` 拿到本仓优先 / Skill 兜底的 S1–S3 精确路径并精读；派发子代理分单元写作时用 `--unit1 <Unit1路径> --print-subagent-brief` 生成同源参考锚定块直接注入 Prompt。
1. **盘点五类资料源 & 缺失主动补采（详见 `references/inputs.md`）**：
   - 先读项目 `ROOT/AGENTS.md` 及（若存在）单课材料目录 `../<课程名>/AGENTS.md`（获取授课教师、平台课程号与路径映射）；再运行 `python3 $S/new_materials.py <材料目录>`。
   - **默认外部四槽位（跨机可由项目 `AGENTS.md` 覆盖）**：`00_资料与课件/`（及公共教材库如 `../e-Textbook/`）、`01_课堂转写/`、`02_作业与小测/`、`03_历年卷/`；科研领域类走 `content/papers/` 或书单/PDF。
   - **课堂转写缺失/需更新**：若校内平台可用（如浙大智云课堂），按单课 `AGENTS.md` 中的 `course_id` 调用 `zhiyun-classroom` 等回放抓取工具补拉转写（`.md` 或含 PPT 截图 `--docx`）。
   - **真题题库强制前置（课程类）**：先查本地 `03_历年卷/` 与 `content/exam-banks/`。**若本地尚无历年卷/题库**，按 `references/exam-bank.md` 第 1.1 节先用 **`ego-browser`（ego-lite）** 或其他已登录校内会话的浏览器工具去校内论坛（浙大为 `https://www.cc98.org/`）检索历年期末回忆卷与任课老师小测（注意校园网/登录态与低频限流，剔除异学分卷，遇登录墙或验证码请用户处理，绝不绕过限制），归档至 `03_历年卷/CC98/` 并写 `索引.md`，完成题库转写、SymPy 独立验算与 T1–T4 考频分层（`mainlines.md` 五步评判流水线），再动笔写正文。
   - **多源冲突裁决优先级**：**SymPy/数值验算 + 课件/原卷页面图 > 教材印刷版 > 老师板书/课件文字 > 论坛回忆卷文字 > ASR 语音转写**（转写 DOCX 用 `extract_docx.py` 抽字与嵌图，`contact_sheet.py` 拼总览；教材 PDF 用 `textbook.py pages` 看页面图，OCR 仅作检索；发现勘误记入制作记录 `## 纠错`）。
   - **面向考试落地要求**：`真题驱动` 讲义必须包含 **`## 0 考试地图与备考方法 {#exam-map}`**（统计历年卷分值、高频考法、小测风格与刷题路线），各核心小节优先以 **`【期末真题】` / `【小测真题】`** 领衔开篇与正式习题，作业题按 T1–T4 分层（仅作脚手架补盲或收入 `更多课本习题` 折叠栏）。
2. **建覆盖表**：在本课制作记录写入 `## 覆盖表`（题目逐题列；理论行从**教材定义定理 / 题干术语 / 老师方法 / 跨题对比 / 课堂讨论 / 教材思考题**独立来源列出，严禁从写好的正文反抄；每个 `术语` 词须在正文加粗，不适用类须单列 `不适用来源：…`）。

### 阶段 B · 两道写前契约（把返工消灭在动笔前）
3. **契约 1 · 骨架与标题契约（Blueprint Gate，强制）**：
   - 动笔写第 1 行正文前，按 `references/gold-specimens/specimen-blueprint-and-titles.md` 输出一页《骨架与标题表》（明写**锚定参照范本** + 全部 `h2` 单元名 + `h3` 小节名 + 主打真题/例题 + 核心方法），请用户 15 秒拍板确认后再大规模写作。
   - 改已有讲义前先备份旧页面与正文至 `ROOT/archive/backups/<课程>-<日期>/`。
4. **契约 2 · 单单元样板校准（First-Unit Calibration，新课/整册重写强制）**：
   - 先只写第 1 个核心单元（及裁图 `contact_sheet.py grid/crop`），跑一次完整构建与 `audit_lecture.py --browser`，并完成 `L3-pedagogy-contrasts.md` 的**读者三问自查**（动机问 / 凭什么问 / 检验问）与 `baseline-profiles.json` 对齐，确认理解性与排版双过关后再铺开写剩余单元（或派发并行子代理）。

### 阶段 C · 正文写作、构建与独立验算
5. **写正文（Markdown 真源）**：
   - 写到 `ROOT/content/lectures/<NN-课名>/<简称>正文N.md`（每块 ≤25k 字符），严格对齐 `specimen-section.md`：
     - 展示公式超 1 个 `cases` / 2 个积分 / 2 个等号链时，直接用 `aligned` / `gathered` 折成 2–3 行；
     - 多条件题干或长验算链拆成多个独立 `$…$`，严禁单行超长行内公式；
     - 练习折叠头严格用纯 `提示`、`解析`、`解答`、`核对`（零剧透）。
   - 每写完一单元做“学生视角自查”：逐题追问“这一步凭什么”，答不上来立即补进正文。
6. **独立数学/数值核验**：写 `ROOT/checks/validators/validate_<简称>.py`，用 SymPy / fractions / 数值积分独立复核**每个中间式、最终答案与教材勘误**，输出 JSON 报告。
7. **一键编译与全自动门禁验收（默认推荐 `lecture.py`）**：
   ```bash
   # 一步完成：Pandoc 编译底稿 → v4 Hybrid 壳子 + 4 重 MathML Core 净化 → 静态+四视口门禁 + 4 张 756px 截图
   python3 pipeline/scripts/lecture.py build <简称> --browser

   # 或分步单独执行门禁 / 查看全仓课程与参考锚点状态
   python3 pipeline/scripts/lecture.py audit <简称> --browser
   python3 pipeline/scripts/lecture.py status
   ```
   > 仅当维护未升级的旧版 v2 三栏页面时，才改用 `reader/derive.py` + `desktop_qa.py`。

### 阶段 D · 门禁核查、视觉终审与交付
8. **门禁红线与视觉终审（全项 PASS 才可交付）**：
   - `lecture.py audit --browser`（底层调用 `$S/audit_lecture.py`）自动核查 7 大维度：① `reference_anchor` 锚定有效；② `format_check` 0 错 0 警；③ `coverage_check` 100% 映射；④ `baseline-profiles.json` 主线画像对齐 + 标题体检 + 零元教学词；⑤ MathML Core 6 项硬红线（0 `<merror>` / 0 裸 `$` / 0 裸块级公式 / 0 未包拉伸括号 / 0 左偏组合重音 / 0 错位下标撇号）；⑥ 隐私与图片存在性；⑦ Playwright 四视口（756px 中/大字号、1158px 横屏、1440px 桌面）**0 横向溢出、0 块级公式裁切、0 行内公式溢出** + 灯箱/三档切换/Aa 锚点锁定实测。
   - 若报任何公式溢出，脚本会直接给出 `正文N.md:行号`，一轮精准折行后复测至全 PASS。
   - **视觉终审**：用 Read 查看 `/tmp/<简称>_qa_shots` 里的 4 张 756px 截图，确认无肉眼可见排版瑕疵。
   > *可选实验附注*：`harbor/` 目录保留了基于隔离沙箱的自动做题与杠精审计脚本（`harbor/README.md`），仅供需要极限压力测试时选跑，不属于常规生产流程。
9. **收尾与留痕**：
   - 更新 `开始阅读.html`、`00 阅读指南.md`、`docs/status.md`、本课制作记录与 `docs/03 决策与修订日志.md`。
   - 同步开源仓前必须通过隐私拦截（`zsh deploy/sync-open-source.sh`）。

## 四、交付说明格式

用中文简明回报：覆盖范围、主线、题量（例题/习题/折叠）、`audit_lecture.py` 门禁结果、数学独立核验通过率、发现的材料/教材勘误（最重要的 2–3 条）、缺失材料、以及文件绝对路径链接。

# StudyGraph · JC2001 Group 5 — Final Technical Report 编写与交付计划 v1.0

> 状态：**待审阅**（尚未动笔写正文）
> 生成时间：2026-12-02
> 依据：4 份只读审计（Ch1–Ch4 / Ch5–Ch7+附录 / LaTeX 合规 / 测试与数据核验）+ 本机实测标定
> 目标仓库：`xin-315/my-first-github`（远端名 `xin`），工作树 `D:\jc2001-cycle4-master`

---

## 0. 一页速览（先看这 8 行）

| 项 | 结论 |
|---|---|
| **合规正文页数上限** | 60 页（下限 40），**已拍板设计点 52 页**（行距用 LaTeX 原生 `\onehalfspacing` 18.1pt，468 词/页） |
| **现状实测** | 把现有全量内容按合规排版编译出来 = **118 页 PDF，正文 p10–p109 = 100 页** → 必须砍 **48 页（48%）** |
| **好消息** | 这 100 页里 **26 页是纯排版浪费**（图片占位留白、5 张 landscape 整页、空的近白页）。修好浮动体可白捡回约 15 页 |
| **真正的字数任务** | 正文词数 16,619 → **约 16,850**（基本持平）；版面靠**表内文字 8,940→2,700** 与**代码块清零**腾出，腾出的空间全部用于**补 2,100 词 Cycle 4 内容** |
| **表格是最大水分** | 31 张表、8,940 词表内文字 → 压到 **15 张表、约 2,700 词** |
| **源码必须清零** | 正文 8 个代码块（最大一个是真 Python `class CamelModel`）→ **0 个**，改写成编号步骤/表格 |
| **5 组数字必须整体重算** | 147 测试用例 → 实测；MMLU n=4,445 → **1,991**；9 endpoints → **47 路径/49 操作**；12 题 → **17 题**；10 人 → **11 人** |
| **最高风险** | 附录 A 必须用 **MyAberdeen 官方模板** + **全体 11 人签字**；已拍板"全员 `0%` + Zhang `+50%` / 出让方 `-50%`"，**出让方姓名待补** |

---

## 1. 合规合同（不可协商项）

来源：`docs/course/2026-27-GroupProjectDescription-and-Requirements.txt`（Page 4–5）

| # | 官方要求（逐字） | 当前状态 | 目标状态 | 验收方式 |
|---|---|---|---|---|
| C1 | "A4 page size" | ✅ A4 | ✅ 保持 | PDF mediabox = 595.3×841.9pt |
| C2 | "Standard margins of 1 inch (2.54 cm) on all four sides" | ❌ 18mm/17mm | ✅ 四边 2.54cm | geometry 参数 + 检查 **52 个 overfull hbox 全部归零**（表格出血会破此条） |
| C3 | "Single-column layout" | ✅ | ✅ 保持 | — |
| C4 | "12-point font size" | ❌ 10pt | ✅ 12pt | 提取 PDF 字号分布，正文必须落在 12.0pt |
| C5 | "Arial or Times New Roman font type" | ✅ Times New Roman / Arial | ✅ 保持 | 字体名检查（嵌入名 TimesNewRomanPSMT 可接受） |
| C6 | "1.5 line spacing" | ❌ 单倍 | ✅ **LaTeX 原生 `\onehalfspacing`（18.1pt 基线）** ← **已拍板** | 实测行距 18.1pt；`setspace` 默认值 |
| C7 | 正文页数 40–60（Ch1→Ch7） | ❌ **100 页** | ✅ **52 页** ← **已拍板** | PDF 书签定位 Ch1 首页与 Ch7 末页 |
| C8 | "Do not include source code" | ❌ 8 个代码块 | ✅ 0 | 全文搜 `Verbatim`/`lstlisting` |
| C9 | 结构：Title Page（含 **programme of study** + 每人 ID 与姓名）→ TOC → **List of Figures** → **List of Tables** | ⚠️ 有 TOC，**无 LOF/LOT**，标题页**缺 programme** | ✅ 全部补齐 | 目录页实际存在且页码正确 |
| C10 | Appendix A = 官方 workload profile，`0% / +X% / −X%`，X∈{10,25,50,100}，**全体签字** | ❌ 自造 10 人表、每行写 `10%`、无签字栏 | ✅ 11 人 + 官方口径 + 签字栏 | 见 §8 |
| C11 | 单一 PDF 提交 | ✅ 计划内 | ✅ | — |

> **C6 的判读说明（已拍板改向）**：LaTeX 的 `\onehalfspacing` 给 18.1pt 基线，Word 的 1.5 倍是 20.7pt——**LaTeX 更紧 12%**。本机实测：18.1pt → **468 词/页**；20.7pt → 408 词/页。
> **最终采用 LaTeX 原生 `\onehalfspacing`（18.1pt）**，理由与代价：
> - 官方原文只写 "1.5 line spacing"，未规定基线绝对值；`setspace` 的 `\onehalfspacing` 是 LaTeX 学界对该表述的标准实现，评审若用 LaTeX 口径对照完全一致。
> - **代价**：比 Word 口径紧 12%，若评审拿 Word 量行距会看到差异。**缓解措施**：在构建脚本注释与本计划留档中写明依据；同时因行距更紧，**52 页可容纳约 16,800 词（+2,150 词）**，内容更充实。
> - **收益**：省下的 48 页调整里，这 2,150 词缓冲让 Ch5/Ch6 不必过度砍杀。
> - 若后续改动此决定，只需把 preamble 里的 `\onehalfspacing` 换成 `\setstretch{1.43}`，并整体按 408 词/页重算页数（预算表已给出两套系数）。

---

## 2. 单一事实源（SSOT）决策

现存三套互不一致的稿子，必须先定基：

| 候选 | 路径 | 时间 | 成员 | Cycle 4 | 评估 |
|---|---|---|---|---|---|
| **A** | `D:\jc2001\reports\final_report\StudyGraph_Cycle3_Final_Report.md` | 11-02 | **11 人** ✅ | ❌ | 是生成 `.tex` 的源头；附录 A 已是 11 行、`0%` 口径 |
| **B** | `D:\jc2001-cycle4-master\reports\final_report\FULL_TECHNICAL_REPORT_EN.md` | 11-29 | **10 人** ❌ | ❌ 关键词 0 命中 | 文本最完整（1,579 行 / 220KB）、结构最新，但**通篇仍是 Cycle 3** |
| **C** | 各成员 `reports/final_report/ch*/cycle4/*.md` | 11-29~30 | — | ✅ 真实证据 | 唯一的一手 Cycle 4 事实来源 |

**决策：**
- **文本基底 = B**（结构最全、最新编辑）
- **成员名单与浮动体骨架 = A**（11 人、附录 A 的 `0%` 口径）
- **Cycle 4 事实 = C**（逐个 `ch*/cycle4/*.md` + 代码仓实测）
- **工作树 = `D:\jc2001-cycle4-master`**（唯一同时含 PR#30 workspace 代码 + 各章 cycle4 证据的工作树）
- **流水线迁移**：`D:\jc2001\scripts\build_latex_pdf.py` 与 `reports/figures/`、`reports/final_report/figures_png/` 在本树缺失 → 阶段 0 需搬入

> ⚠️ **口径冲突已定位**：A 的附录 A 是 11 行 × `0%`；B 的附录 A 是 10 行 × `10%`。两者都不能直接用（见 §8）。

---

## 3. 页数预算（本机实测标定，非估算）

### 3.1 标定实验（可复现）

| 实验 | 条件 | 结果 |
|---|---|---|
| E1 | A4 / 2.54cm / 12pt TNR / `\onehalfspacing`(18.1pt) | **468 词 / 满页** ← **采用** |
| E2 | A4 / 2.54cm / 12pt TNR / `\setstretch{1.43}`(20.7pt，Word 等价) | **408 词 / 满页**（备用口径） |
| E3 | 现有全量 `.tex` 直接套合规 preamble 编译（`_baseline/_probe_compliant.pdf`） | **118 页**，正文 **100 页**，**52 个 overfull hbox** |
| E4 | 其中内容密度 < 150 词/页 的页数 | **26 页纯排版浪费** |

标定工具：`xelatex` + PyMuPDF 逐页提词。E3 的产物 `_probe_compliant.pdf` 保留作回归对照基线。

### 3.2 现状 vs 目标

| 章 | 现状页 | 目标页 | 增减 | 主因 |
|---|---:|---:|---:|---|
| 1 Introduction and Project Context | 6 | 6.5 | +0.5 | 补 Cycle 4 价值主张，删重复背景 |
| 2 Functional & Non-Functional Req. | 11 | 6.5 | **−4.5** | 2.4 四小节"被砍需求"各 1 段即可；R/NFR 表压缩 |
| 3 Use Cases and Requirements Modelling | 10 | 7.0 | −3.0 | 6 张 UC 表合并成 1 张主表 + 3 个关键 UC 详述 |
| 4 System Design and Architecture | 13 | 7.0 | **−6.0** | 4 张图重排（现占整页/landscape）、ADR 表压缩 |
| 5 Implementation | **35** | 12.5 | **−22.5** | 删全部代码/目录树/landscape；重建为 10 小节 |
| 6 Testing and Evaluation | 16 | 8.5 | −7.5 | 表 6.1/6.5 与附录 C 重复；补 UAT + 独立核验 |
| 7 Conclusions & Future Work | 9 | 4.0 | −5.0 | 大量复述性内容 |
| **正文合计** | **100** | **52** | **−48** | |

### 3.3 52 页的构成分解（采用口径：LaTeX 原生 18.1pt / 468 词每页）

| 成分 | 数量 | 单件占页 | 小计 |
|---|---:|---:|---:|
| 正文文字 | **16,800 词** | 1/468 词 | 35.9 |
| 图（含题注与上下留白） | 15 | 0.55 | 8.25 |
| 表（含题注） | 15 | 0.40 | 6.00 |
| 章首页/节标题/浮动体漂移余量 | — | — | 1.85 |
| **合计** | | | **52.0** |

核对：35.9 + 8.25 + 6.00 + 1.85 = **52.0** ✓

对照：现有正文 16,619 词、31 表（表内 8,940 词）、15 图、8 代码块。
→ **文字几乎持平（−约 0 → +200）**，真正的削减来自：**表内文字 8,940 → 约 2,700（省 6,240 词）**、**代码块 8 → 0（省约 1,100 词占位）**、**清除 26 页排版浪费**。
→ 省出来的版面**全部用于补 Cycle 4 增量（约 2,100 词）**，这正是"全量对齐 Cycle 4"的兑现方式。

### 3.4 卷外（不计入 40–60）预算

| 部分 | 目标页 | 说明 |
|---|---:|---|
| Title Page | 1 | 含 programme of study |
| Declaration + Executive Abstract | 1 | |
| Table of Contents | 2 | 自动生成 |
| List of Figures + List of Tables | 1–2 | 自动生成 |
| References（Harvard） | 2.5 | 约 45–55 条 |
| Appendix A — Group Workload Profile | 3 | 官方模板 |
| Appendix B — Full RTM | 2.5 | R01–R19 × 证据 |
| **卷外合计** | **13–14** | |
| **全文 PDF** | **≈ 66 页** | 合规且不臃肿 |

> 决策：**砍掉原 Appendix C 与 Appendix D**。C（测试清单）并入 Ch6 表格；D（术语表/API 速查）无评分价值，删。

---

## 4. 逐章编写方案

### 4.1 Ch1 Introduction and Project Context — 6.5 页 / 2,050 词 / 2 图 / 2 表

| 节 | 目标 | 动作 |
|---|---|---|
| 1.1 Problem and Context | 保留，压缩 | 现 3 段 → 2 段；"Binary Feedback" 是全文最好的引子，保留 |
| 1.2 Background and Related Work | 压缩 | 与 §1.3 合并叙述，避免两节都说"现有工具只会判对错" |
| 1.3 Competitive Landscape | 压缩 + 图 1.1 | 竞品表 3 列足够；`fig1_1_value_proposition`、`fig1_2_competitor_map` 二选一保留 1 张，另一张删 |
| 1.4 Intended Users and Stakeholders | 压缩 40% | 两点：目标/非目标 persona + 干系人；表 1.2 压到 4 行 |
| 1.5 Objectives (5 SMART) | 保留 | 五个目标必须有**可验证判据**，并回链 Ch6 实测结果 |
| 1.6 Features and Value | **更新** | 补 Cycle 4 三大能力（workspace / GraphRAG 有界检索 / question-pack 校验）；价值分析补"零 CDN 全离线" |
| 1.7 Report Structure | 保留 1 段 | 现版本可保留 |

**必删**：L100/L162 `10 BSc BMIS Authors`、`all ten BSc BMIS` → 改 `eleven`；`10 of 10 members` → `11 of 11`。

### 4.2 Ch2 Functional and Non-Functional Requirements — 6.5 页 / 2,300 词 / 1 图 / 2 表

| 节 | 目标 | 动作 |
|---|---|---|
| 2.1 Elicitation Methodology | 压缩到 0.6 页 | 三个来源 + 两个局限，一段说清 |
| 2.2 Functional Requirements | **重写表 2.1** | 现 R01–R14 → **R01–R19**；新增 R15–R19 见 §6；MoSCoW 保留 |
| 2.3 Non-Functional Requirements | **重写表 2.2** | NFR-01–10 → **NFR-01–13**；补"离线可运行""零 CDN""SQLite 本地持久化" |
| 2.4 Scope Management (Won't Have) | **压成 0.8 页** | 现 4 个独立小节（R11–R14 各 1 小节）→ 一张 4 行表 + 1 段理由 |
| 2.5 Requirements Traceability Preview | 保留 | 指向 Appendix B 全表 |

**图**：新增 `fig2_1_moscow_distribution`（资产已存在于 `ch02_zhang_zijian/figures/`，但正文从未嵌入 —— 必须补，否则"List of Figures"里它不存在）。

### 4.3 Ch3 Use Cases and Requirements Modelling — 7.0 页 / 2,080 词 / 2 图 / 3 表

| 节 | 目标 | 动作 |
|---|---|---|
| 3.1 Actor Identification | 保留 0.5 页 | 现说"six core use cases"→ 改 **9 个** |
| 3.2 UML Use Case Diagram | 保留图 | `fig_use_case_diagram` 需重画补 UC-07/08/09 |
| 3.3 Use Case Specifications | **重构** | 现 6 个 `###` 小节各 1 张表（共 7 表、2.45 页）→ **1 张主表（UC-01~UC-09 各一行：actor/precondition/main flow/exception/FR-link）+ 3 个关键 UC 详述**（UC-02 陷阱诊断、UC-07 上传材料、UC-09 有界检索拒绝） |
| 3.4 State Machine | **更新图** | 现 `figure_3_2`/`fig3_2_state_machine` 是 Cycle 3 状态机 → 换成 Cycle 4 的**五态答题流程**（loading/empty/error/ready/offline-fallback） |
| 3.5 RTM Summary | 保留，精简 | 只留 1 张摘要表；全量进 Appendix B |

**新增用例**（来自 `ch01_lin_yongtong/cycle4/user_scenarios.md` US-01~05）：
- UC-07 导入课程材料并生成学习大纲
- UC-08 请求 Socratic 引导与知识图谱对照
- UC-09 有界检索下的拒绝作答（证据不足时明确拒绝）

### 4.4 Ch4 System Design and Architecture — 7.0 页 / 2,200 词 / 3 图 / 1 表

| 节 | 目标 | 动作 |
|---|---|---|
| 4.1 Architectural Style (4+1) | 保留 0.6 页 | — |
| 4.2 System Context | 保留图 4.1 | ⚠️ `fig_context_model.svg` 内有 `server.py`/`questions.json` 陈旧路径 → **重画** |
| 4.3 Four-Layer Modular Monolith | 保留图 4.2 | ⚠️ 需补 `routers/retrieval.py`、`routers/workspace.py` |
| 4.4 Domain Model / CamelModel | 保留图 4.3 | **删掉 L460–466 的 Python 代码块**，改成 3 行文字描述（契约要点用列表即可） |
| 4.5 Runtime Interaction Sequence | 保留图 4.4 | ⚠️ 现为 landscape 整页 → 改竖排，或拆成两张半页 |
| 4.6 ADRs | **扩到 AD-1~AD-11** | 现有 AD-1~7 → 新增 AD-8 文档抽取子进程边界 / AD-9 SQLite 工作区持久化 / AD-10 检索与 `/api/diagnose` 解耦 / AD-11 前端资产 vendoring |
| 4.7 Persistence & Fault Isolation | 合并入 4.6 | 与 AD-9 重复 |

**删**：`fig4_1_*` vs `fig_4_1_*`、`fig_4_2_context_model.svg` vs `fig_context_model.svg` 等**重复图资产**，每图只留一份，命名统一为 `fig_<ch>_<n>_<slug>.svg`。

### 4.5 Ch5 Implementation — 12.5 页 / 4,140 词 / 4 图 / 3 表（**最大工作量，等于重写**）

现状 35 页的病根：7 个代码块、2 个目录树、5 张 landscape 整页图、3 个误标成 H1 的标题。

| 新节 | 页 | 内容 | 来源 |
|---|---:|---|---|
| 5.1 Software Structure | 1.2 | 包结构用**一张图**表示（不再用目录树代码块） | `fig5_1_software_structure` 更新 |
| 5.2 Backend Implementation | 2.0 | 7 个 router、49 个 HTTP 操作、Pydantic `CamelModel` 契约、依赖注入 `DiagnosticService(quiz_repo)` | 实测 openapi |
| 5.3 Question Bank and Trap Engineering | 1.5 | 17 题 / 9 学科 / 51 陷阱；8 类关系边。表 5.x 列学科分布 | `seed_questions.py` 实测 |
| 5.4 Diagnostic Algorithm | 1.5 | **算法改写成 5 步编号流程**（原 Algorithm 5.1 是 39 行代码块）；给复杂度和 O(1) 无 LLM 延迟的论证 | 现 5.4 |
| 5.5 Frontend Implementation | 1.5 | **五态答题流程** + 全 vendored（ECharts 5.5.1 / jsMind / KaTeX，`INTEGRITY.json`） | `ch05_xi_yusai/cycle4/flow_spec.md` |
| 5.6 Question-Pack Validation | 1.2 | `question_parser.py`(643 行) + `validate_question_pack.py`；一遍报 12 errors + 1 warning，exit 0/1 | **Cycle 4 新增 G1** |
| 5.7 Bounded GraphRAG Learning | 1.5 | 3 主题 / 12 事实节点 / 9 关系边；43 检索测试 + 42 学习测试；证据不足 **refusal** 而非编造 | **Cycle 4 新增 G3** |
| 5.8 Personal Course Workspace | 1.6 | `.local/workspace.sqlite3` 7 张表；上传 ≤12MB/≤150 页/≤180k 字符；5 格式；无 OCR | **Cycle 4 新增 G4** |
| 5.9 Deployment and Reproducibility | 1.2 | 保留温度/离线/依赖验证清单，删 bash 代码块 | 现 5.6 |
| 5.10 Key Technical Decisions | 0.6 | 表 5.x 汇总 | — |

**图**：5.1 结构图（替换目录树）、5.2 陷阱因果链（保留 `fig_trap_causal_chain`，删重复的 `fig5_2_*`）、5.3 工作区 ERD（**新画**）、5.4 有界检索拒绝流程图（**新画**）。
**删**：`fig5_3_trap_drawer`、`fig5_4_main_console` 重截（现为陈旧 UI）；`fig5_5_deployment` 仅 77KB 明显低清 → 重画。

### 4.6 Ch6 Testing and Evaluation — 8.5 页 / 2,780 词 / 2 图 / 3 表

| 节 | 目标 | 动作 |
|---|---|---|
| 6.1 Test Strategy | 1.2 | 金字塔图 6.1 **替换**（现称 9 模块 147 例，实际 27 模块 / 356 函数） |
| 6.2 Test Results | 1.5 | **表 6.1 重做**：模块 × 函数数 × 结果，与实测一致 |
| 6.3 Diagnostic Accuracy (MMLU) | 2.0 | **表 6.3 重做**：n=**1,991**（不是 4,445）；12 学科 Base/Ours/Δ；micro **+0.50pp**、macro **+0.60pp** |
| 6.4 Retrieval Contract Evaluation | 1.2 | 12 个固定案例（6 命中 / 1 部分 / 1 拒绝 / 4 扣留） |
| 6.5 User Acceptance | 1.2 | **Cycle 4 新增 G7**：目前全文无 UAT 段，必补 |
| 6.6 Independent Verification | 1.2 | **Cycle 4 新增 G8**：DR-01~DR-09 登记表（表 6.6） |
| 6.7 NFR Evaluation | 1.2 | 逐条 13 个 NFR 判定；**不允许全绿**——如实写 ⚠️ |

**必改的事实性错误（5 处）**：
1. L117/L229 说 Econometrics **−4.39%**，但表 6.3 是 **+1.75pp** → 符号相反，且 `High School European History` 根本不在 12 学科里
2. L117 `O3 baseline 145 cases` vs L12 `147` vs L1066 `150 passed`
3. L1303 对比度 `16.8:1` vs 表内 `17.4:1`
4. L245 ``Table 6.3` in Section 6.5`` → 应为 **Table 6.5**
5. L139 `12-question` → **17-question**；L259/L187/L398/L770/L1163/L1284/L1494 的 `12 题 / 36 陷阱` → **17 题 / 51 陷阱**

### 4.7 Ch7 Conclusions, Reflections and Future Work — 4.0 页 / 1,300 词 / 1 图 / 1 表

- 7.1 Summary of Outcomes：逐条对回 §1.5 五个 SMART 目标，**给出实测数字**
- 7.2 Reflections：三人称复盘的"做对了什么/踩了什么坑"，保留但砍掉重复
- 7.3 Limitations：**如实**保留 RAGAS 未跑通、OCR 缺失、单机 SQLite、GBK 环境失败
- 7.4 Future Work：路线图图 7.1 **重画**（基线从 147 改 244/356）
- 表 7.1a 的 `10 of 10` / `147` → **11 of 11** / 实测值；表 7.1（单位经济）**移到 Appendix B 或直接删**

---

## 5. 事实与数据对账台账（SSOT —— 正文只准引用本表）

> 规则：正文任何数字必须能在本表找到出处；本表未列的数字不得出现在报告里。

| # | 指标 | 报告中旧值 | **最终值（已核验）** | 证据路径 |
|---|---|---|---|---|
| D1 | 团队成员数 | 10 | **11** | §8 名单 |
| D2 | 题库题目数 | 12 | **17** | `backend/app/data/seed_questions.py:16` |
| D3 | 陷阱（trap）总数 | 36 | **51** | `seed_questions.py` 中 `TrapDetail(` 计数 = 51；17/17 题均有非空 `traps` |
| D4 | 覆盖学科数 | 未写/12 | **9**（cs 3, econ 3, eng 1, law 3, mis 1, mkt 1, or 1, prob_stat 1, se 3） | 同上 |
| D5 | 后端 HTTP 操作数 | 9 endpoints | **49 个操作 / 47 个路径模板** | `app.openapi()` |
| D6 | 路由模块数 | 4 | **7**（auth, diagnose, health, quiz, reports, retrieval, workspace） | `main.py:79-85` |
| D7 | `workspace` 路由数 | — | **35** | `routers/workspace.py` |
| D8 | Python 测试模块 | 9 | **27–29**（27 个含 `def test`，29 个模块文件） | `tests/` |
| D9 | Python 测试函数 | 78 / 80 | **356** | 逐文件 `def test` 计数 |
| D10 | Python 测试执行结果 | 147 passed | **593 passed / 13 failed / 2 errors**（`PYTHONUTF8=1`，115.49 s） | 见下方说明 |
| D11 | 前端测试 | 未提 | **111 tests / 111 pass**（node --test, node v24.18.0） | `tests/frontend_*.test.cjs` |
| D12 | 独立核验记录 | — | 244 passed / 0 failed / 4.554 s / Python 3.13.14 / 2026-11-23T16:29:42Z | `ch08_luo_wenxi/cycle4/verification_summary.json` |
| D13 | MMLU 原始样本 | 4,445 | **4,457 行**（4,445 是 DictReader 把头行吃掉的结果） | `graphrag（终）/*.csv` |
| D14 | MMLU 实际评测 n | 4,445 | **1,991**（引擎按学科 `head(200)` 截断） | `systematic_eval_engine.py:228` |
| D15 | MMLU Base（micro） | — | **77.95%** | 同上 |
| D16 | MMLU Ours（micro） | — | **78.45%** → **Δ +0.50 pp** | 同上 |
| D17 | MMLU macro Δ | — | **+0.60 pp**（77.38 → 77.99） | 同上 |
| D18 | 正向学科 | — | Prof. Law +2.50, HS CS +2.00, Public Relations +1.82, Econometrics +1.75, Misc +0.50, HS Biology +0.50, Prof. Psych +0.50 | 同上 |
| D19 | 持平学科 | — | Electrical Eng 0.00, Human Aging 0.00, World Religions 0.00 | 同上 |
| D20 | 负向学科 | — | **HS US History −1.00, HS Physics −1.32**（只有这 2 个，不是 Econometrics） | 同上 |
| D21 | 检索图谱规模 | 12 benchmark items | **12 节点 / 9 边 / 8 种关系**；corpus `cycle4-cs-three-topics` | `backend/app/data/retrieval_graph.json` |
| D22 | 学习材料数 | — | **3 课**（TLB, Cache, Pipeline） | `retrieval_lessons.json` |
| D23 | 前端资产 | 0 依赖 / CDN | **全 vendored**：ECharts 5.5.1 / jsMind / KaTeX | `frontend/vendor/` + `INTEGRITY.json` |
| D24 | 工作区 DB | — | `.local/workspace.sqlite3`，7 张表，`SMARTSTUDY_DB_PATH` 可覆盖 | `workspace_store.py` |
| D25 | 上传限制 | — | ≤12 MB / ≤150 页 / ≤180,000 字符；PPTX/PDF/DOCX/TXT/MD；**无 OCR** | `document_understanding.py` / `material_parser.py` |
| D26 | 部署 Python 版本 | 3.10 declared / 3.14 verified | **统一写 3.13.14（实测环境）**，声明要求 `>=3.11` | 运行环境 |
| D27 | 代码行数类数字 | 1,257 LOC / 59,653 bytes / 266 lines | **全部删除**（必然漂移，且无评分价值） | — |

**D10 说明（已实测两轮）**：
- 默认环境：`37 failed / 569 passed / 2 errors`
- 加 `PYTHONUTF8=1`：**`13 failed / 593 passed / 2 errors`**，耗时 115.49 s
- 即 **24 个失败是 GBK 代码页导致的 `UnicodeDecodeError`**，属主机环境问题、不是逻辑缺陷
- 剩余 13 failed + 2 errors 的构成：Windows `chmod` 的 POSIX 断言（`test_local_security`）、缺少 Node/OpenMAIC 可选依赖（`openmaic_runtime` / `workspace_ai`）、以及一条 `test_cycle4_dynamic_quiz_flow`（`assert 400 == 200`）
- **报告口径（建议）**：正文写"27 个模块 / 356 个测试函数；在参考环境（Python 3.13.14, UTF-8）下 **593 passed / 13 environment-dependent failures**"，并在 §6.6 用 DR 表逐条说明每类失败的主机依赖成因。**不写"全部通过"** —— 这既真实又体现工程成熟度。

---

## 6. Cycle 4 内容增量（G1–G9 → 章节落位）

> 现状：`Cycle 4`、`question pack`、`concept learning`、`document understanding`、`MinerU`、`teaching planner`、`vendored`、`refusal` 在正文中 **0 命中**。以下 9 项必须补。

| ID | 内容 | 证据 | 落位 |
|---|---|---|---|
| **G1** | Question-pack 解析与校验门（`question_parser.py` 643 行；`validate_question_pack.py` exit 0/1；一遍报 12 errors + 1 warning） | 代码实测 | §5.6 + 表 2.1 R15 |
| **G2** | 五态动态答题流程（loading/empty/error/ready/offline-fallback） | `ch05_xi_yusai/cycle4/flow_spec.md` | §5.5 + §3.4 图 |
| **G3** | 有界 GraphRAG 概念学习 + 引用门控拒绝（3 主题/12 事实/9 边；43 检索 + 42 学习测试；12 固定案例 6/1/1/4） | `graphrag_prototype.py` | §5.7 + §6.4 |
| **G4** | 个人课程学习工作区（SQLite 7 表 + 文档理解 + 教学规划 + 学习大纲） | `workspace_store.py` 等 12 个模块 | §5.8 + §4.3 图 |
| **G5** | 全 vendored 零 CDN 前端 | `frontend/vendor/` | §5.5 + AD-11 |
| **G6** | 新测试基线（27–29 模块 / 356 函数 / 111 前端测试） | 实测 | §6.1–6.2 + 表 6.1 |
| **G7** | 用户验收证据（全文目前**完全没有** UAT 段） | 需从 `ch01/cycle4/user_scenarios.md` + demo 记录整理 | §6.5 |
| **G8** | 独立核验发现（DR-01~DR-09：DR-05 答案载荷泄漏 `is_correct`/`explanation`/`traps`；DR-06 静态基线当遥测；DR-08 `prob_stat_1` vs `stat_1`；C4-01 非法 UTF-8 exit 2；C4-02 导出丢 graph+socratic_prompt → 4 strict xfail） | `ch08_luo_wenxi/cycle4/discrepancies_and_risks.md` | §6.6 + 表 6.6 |
| **G9** | 需求/用例/架构/RTM 全部回溯到 Cycle 4 范围 | — | 表 2.1 / 2.2 / 3.1 / 3.2 / 6.5 / A.1 全部更新 |

**新增需求编号建议**（表 2.1）：
- R15 题库包校验（Could）
- R16 课程材料导入与文档解析（Must, Cycle 4 主交付）
- R17 学习大纲与教学规划（Must）
- R18 有界概念检索与拒绝作答（Must）
- R19 只读公共学习档案分享（Could）

**新增 NFR**：NFR-11 全离线/零 CDN；NFR-12 SQLite 单机持久化与并发安全；NFR-13 上传体积与页数上限下的可预测性能。

---

## 7. 图表总清单（15 图 / 15 表 —— 图号必须与 List of Figures 一致）

### 7.1 图（15）

| 图号 | 标题 | 状态 | 动作 |
|---|---|---|---|
| 1.1 | Value proposition canvas | 有 | 保留 |
| 1.2 | Competitive positioning | 有 | 保留（删多余的 `fig1_2_competitor_map` 孤儿 SVG） |
| 2.1 | MoSCoW distribution | 资产有但**从未嵌入** | **补入** |
| 3.1 | UML use case diagram | 有 | **重画**（+UC-07/08/09） |
| 3.2 | Five-state quiz lifecycle | 有（旧状态机） | **替换** |
| 4.1 | System context model | 有 | **重画**（去 `server.py`/`questions.json` 陈旧名） |
| 4.2 | Four-layer architecture | 有 | **更新**（+retrieval/workspace routers） |
| 4.3 | Domain / class diagram | 有 | **更新**（+workspace/learning/retrieval models） |
| 4.4 | Diagnose sequence | 有 | **改竖排**（去 landscape） |
| 5.1 | Package structure | ❌ 现为目录树代码块 | **新画** |
| 5.2 | Trap causal chain | 有 | 保留（删重复 `fig5_2_*`） |
| 5.3 | Workspace ERD | ❌ | **新画**（7 表） |
| 5.4 | Bounded-retrieval refusal flow | ❌ | **新画** |
| 6.1 | Testing pyramid | 有（147 口径） | **替换**（356 函数/27 模块） |
| 6.2 | MMLU delta | 有 | **重画**（n=1,991，12 学科，2 个负向） |
| 7.1 | Roadmap | 有 | **更新**（基线 244/356） |

> 合计 16 张 → 若超页，合并 1.1/1.2 为一张双栏图 → **15 张**。

### 7.2 表（15）

1.1 目标/非目标 persona · 1.2 干系人 · **2.1 R01–R19** · **2.2 NFR-01–13** · **3.1 UC-01–09 主表** · 3.2 RTM 摘要 · **4.1 AD-1~AD-11** · 5.1 技术栈 · **5.2 路由与操作** · 5.3 题库学科分布 · 5.4 陷阱类型分布 · **6.1 测试结果** · **6.2 MMLU 12 学科** · 6.3 检索契约 12 案例 · **6.4 DR 登记表**

> 原 31 张表 → 15 张。删除的典型：表 3.1a~3.1f（6 张合并成 1）、表 5.2（端点，改由 §5.2 表 5.2 承担）、表 5.3（模型清单，并入类图说明）、表 5.5a/5.5b、表 5.7（环境，并入 §5.9）、表 7.1（单位经济，删）、表 C.1、表 A.1 之外的附录表。

---

## 8. 附录 A 工作量表设计（11 人）—— 最高风险项

### 8.1 官方口径（必须逐字遵守）

- 必须用 **MyAberdeen 提供的模板**（不能自造表格版式）
- 相对工作量取值**只有三种**：`0%`（与队友相同）、`+X%`（多于队友 X%）、`-X%`（少于队友 X%），示例 X = 10 / 25 / 50 / 100
- **全体成员签字**；任一人不签即视为不接受全部内容，须在截止前邮件课程协调员说明
- ⚠️ 官方**没有**"必须合计 100%"的要求。现有草稿写"每行 10%、合计 100%"是团队自创口径，**不符合官方 scale**

### 8.2 设计（**已拍板：全员平分 `0%`，仅一处例外**）

| 列 | 内容 |
|---|---|
| # | 1–11 |
| Member name | 英文名（中文名可选括注） |
| Aberdeen ID | 见下表 |
| Project role | 见下表 |
| Relative effort | **9 人 `0%`；Zhang Zijian `+50%`；出让人 `-50%`**（见下方说明） |
| Evidence anchors | commit 数、PR 号、负责章节、cycle4 产物路径 |
| Signature | 手写/电子签名栏 |

**拍板结论（用户 2026-12-02）**：基线采**全员平分（`0%`）**，但 Zhang Zijian 的 Cycle 4 产出缺失由用户个人出让其一半工作量补足 → 落成官方口径即 **Zhang Zijian `+50%`、出让方 `-50%`、其余 9 人 `0%`**。

**算术自洽性核验**（为什么 `±50%` 是对的）：官方定义 `+X%` = 比队友平均多 X%、`-X%` = 比队友平均少 X%。设队友平均为 100 单位：
- 9 人 × 100 + 出让方 50 + Zhang Zijian 150 = **1,100 = 11 × 100** ✓ 班级平均不变
- 这正是"把我的一半分给他"在官方格式下唯一可表达的映射。

> ⚠️ **待确认（不阻塞）**：需知道**出让方是哪位成员**，才能把 `-50%` 挂到正确的人名下。用户回复后填入即可；表格其余部分不依赖它。

> ⚠️ **签字风险不变**：官方要求表中所有成员签字（或截止前邮件课程协调员说明）。`+50%`/`-50%` 一旦签字 = 成员无条件接受，**所以落表前必须让 Zhang Zijian 与出让方本人都知情同意**。这不是技术问题，是团队治理问题。

### 8.3 11 人名单（**已与 Cycle 3 `.tex` 附录 A 交叉验证一致**）

| # | 英文名 | 中文名 | ID | 角色 | Cycle 3 章节 | Cycle 4 贡献 | git commits |
|---|---|---|---|---|---|---|---|
| 1 | Wu Yuxuan | 吴宇轩 | 50106070 | PM & Team Lead | Ch7, App A | 范围/风险日志、PR 评审 | 56 |
| 2 | Lin Yongtong | 林泳桐 | 50106038 | Lead BA | Ch1 | `user_scenarios.md` US-01~05 | 15 (`xin-315`) |
| 3 | Zhang Zijian | 张梓健 | 50106035 | Business Analyst | Ch2, Fig 2.1 | ⚠️ **无 cycle4 目录、不在任务表** | 21（两身份合计） |
| 4 | Xie Weixin | 谢炜昕 | 50106034 | QA & Report Lead | Ch3, App B | PR #28 追溯与评审脚本 | 3 (`viewhome087-`) |
| 5 | Wang Sijian | 王思鉴 | 50106045 | Software Architect | Ch4, AD-1~7 | `architecture_dataflow_review.md` | 2 |
| 6 | Jiang Hao | 江昊 | 50106065 | PoC Lead Developer | 5.1–5.2, App D | `graphrag_prototype.py`、学习修订；README 记 317 passed | 20 (`yhdmcst`) |
| 7 | Dong Siqin | 董思钦 | 50106060 | PoC Logic & Data Lead | 5.3–5.4 | `question_parser.py`、PR #25 | 4 |
| 8 | Xi Yusai | 习羽赛 | **50105989** | UI/UX Lead | 5.5 | `dynamic_quiz_flow.html/.js` + `flow_spec.md` | — |
| 9 | Liang Zixuan | 梁子铉 | 50106037 | Deployment & Media Lead | 5.6 | 离线/回退指南、依赖清单 | — |
| 10 | Yang Mingjie | 杨明杰 | 50106061 | Testing & Evaluation Lead | Ch6, App C | 集成/失败测试、PR #29 | 3 (`Cindy`) |
| 11 | **Luo Wenxi** | **罗文希** | **50106012** | Independent QA & Data Verification | — | `ch08_luo_wenxi/cycle4/` 核验包（244 passed 记录） | 1 (`wingwing66`) |

### 8.4 需要团队拍板的两件事（不代替他们决定）

1. **Relative effort 取值**：全填 `0%`（表示均分）是最省事且与 Cycle 3 `.tex` 一致的做法；但 git 数据显示头部贡献差距很大（56 vs 1 commit），若按证据差异化填 `+X%/-X%` 更符合"grade individualisation"的初衷。**这是团队共识问题，必须由 11 人集体定，我不代填。**
2. **Zhang Zijian 的 Cycle 4 缺口**：他不在 Cycle 4 任务表里，也没有 `cycle4/` 目录。附录 A 与 §7.2 需要给他一个如实但体面的表述（例如"Ch2 需求规格在 Cycle 4 未变更，故本周期主要承担回归校验"），**需本人确认**。

---

## 9. 流水线与构建改造

### 9.1 迁移清单（阶段 0）

| 从 `D:\jc2001\` | 到 `D:\jc2001-cycle4-master\` |
|---|---|
| `scripts/build_latex_pdf.py` | `scripts/build_latex_pdf.py` |
| `reports/figures/*.svg` | `reports/figures/` |
| `reports/final_report/figures_png/*.png` | `reports/final_report/figures_png/` |

### 9.2 `build_latex_pdf.py` 必改点

| 行 | 现在 | 改成 |
|---|---|---|
| 883 | `\documentclass[10pt,a4paper]{article}` | `[12pt,a4paper]` |
| 884 | `top=18mm,bottom=18mm,left=17mm,right=17mm` | `top=2.54cm,bottom=2.54cm,left=2.54cm,right=2.54cm,headheight=14pt,headsep=10pt` |
| 新增 | — | `\usepackage{setspace}\setstretch{1.43}`（Word 等价 1.5 倍） |
| 987 后 | `\tableofcontents` | 追加 `\listoffigures` `\listoftables` |
| 标题页 | 无 programme | 补 `BSc (BMIS)`（或按各成员实际专业，见 §12-Q3） |
| 全文 | 0 个 `figure`/`table` 浮动体，0 个 `\caption` | **markdown→latex 转换器必须支持**：`![...](...)` → `\begin{figure}[htbp]\caption{}\label{}`；markdown 表格 → `\begin{table}[htbp]\caption{}\label{}` |
| 37 | `LANDSCAPE_FIGURES = {"fig_seq_diagnose.svg"}` | 置空（不再横排） |
| — | 52 个 overfull hbox | 表格改 `\small`/`\footnotesize` + `tabularx` 定宽；图宽上限 `0.92\textwidth` |

### 9.3 质量门（每次构建后自动跑，不过不许交付）

```
G1  页数：Ch1 首页 → Ch7 末页  ∈ [40, 60]，目标 52±4
G2  overfull hbox = 0
G3  正文 code block 计数 = 0
G4  PDF 字号集合 ⊆ {12.0, ~10.5(表), ~9(图注), 8-9(页眉页脚)}
G5  mediabox = 595.28 × 841.89
G6  LOF/LOT 条目数 = 实际 figure/table 环境数
G7  附录 A 行数 = 11 且含 Signature 列
G8  grep 违禁词：`147`, `4,445`, `36 trap`, `12-question`, `ten members`, `10 of 10` 全部 0 命中
G9  每张 figure 有 `\caption` 且被正文 `\ref` 至少引一次
```

> G8 是本计划最有价值的一条：把所有已核实的旧数字做成**黑名单**，交付前机械扫描。

---

## 10. 风险登记册

| # | 风险 | 概率 | 影响 | 应对 |
|---|---|---|---|---|
| R1 | 52 页目标落空（实测 100 → 52 是 48% 的削减） | **高** | 高 | 阶段 2 先做"砍到 60 页"的**可编译里程碑**，再逐步精修到 52；每砍一章立刻重新编译量页数 |
| R2 | 图片重画工作量被低估（需重画 7 张、新画 3 张） | **高** | 中 | 无 mmdc/inkscape，只能手写 SVG 或复用；对"更新类"图优先做**局部改文字**而不是重画 |
| R3 | Cycle 4 内容补写引入新的事实错误 | 中 | **高** | 全部走 §5 台账 + 代码实测；不引用任何未在本机跑过的数字 |
| R4 | 附录 A 不是官方模板 / 无人签字 | 中 | **高**（可能影响成绩个体化） | 阶段 1 第一件事：从 MyAberdeen 下载模板；**签字必须本人**，我无法代签 |
| R5 | 测试基线数字仍不稳定（GBK 环境 37 failed） | 中 | 中 | 阶段 1 用 `PYTHONUTF8=1` 定版；如实披露环境差异 |
| R6 | 表格出血破坏 2.54cm 页边距 | 中 | 中 | 门 G2 硬性拦截 |
| R7 | 三位成员（Zhang Zijian / Xi Yusai / Liang Zixuan）在 Cycle 4 证据链薄弱 | 中 | 中 | 从 Cycle 3 章节与各自 branch 找证据，不虚构 |
| R8 | 提交到 xin-315 主仓的权限/冲突 | 低 | 中 | 在 `cycle4/task-assignment-master` 上开 `final-report` 分支，最后一次性 PR；不直接推 master |
| R9 | 旧 PDF 误提交 | 低 | 低 | `.gitignore` 加 `_probe*`、`.probe/`、`.calib/`、`.pytest-tmp2/` |

---

## 11. 执行排期（7 个阶段，每阶段有编译产物与验收门）

| 阶段 | 内容 | 产出 | 验收门 |
|---|---|---|---|
| **P0 基建**（0.5d） | 迁流水线到 cycle4-master；改 preamble 到 12pt/2.54cm/1.43；加 LOF/LOT；修 markdown→latex 的 figure/table 浮动体转换 | 能编译、能出 TOC/LOF/LOT 的空壳 | 门 G4/G5 通过 |
| **P1 定数**（0.5d） | `PYTHONUTF8=1` 重跑 pytest 定版；复核 §5 台账 27 条；下载 MyAberdeen 附录 A 模板；确认 11 人名单 | §5 台账冻结版 + 附录 A 空模板 | 台账每条都有可复现命令 |
| **P2 砍到 60 页**（1d） | 按 §3.2/§4 删表、删码、删 landscape、删重复小节；不做新增内容 | **可编译的 ≤60 页正文** | 门 G1（≤60）+ G2 |
| **P3 补 Cycle 4**（1d） | §6 的 G1–G9 全部落位；新增 §5.6/5.7/5.8、§6.5/6.6；需求/用例/架构/RTM 回溯 | ≤58 页，Cycle 4 关键词命中 | grep `Cycle 4` 等 8 个词均有命中 |
| **P4 补图表**（1d） | 15 图 + 15 表定稿；重画 7 张、新画 3 张；全部加 caption/label | 图号表号与 LOF/LOT 完全一致 | 门 G6/G9 |
| **P5 精修到 52 页**（1d） | 逐页调排版；消灭近白页；正文校读（英式拼写、Harvard 引用） | 52±4 页正文 | 门 G1/G3/G8 全绿 |
| **P6 终检与交付**（0.5d） | 全文事实复核；References 补 ECharts/jsMind/KaTeX/DeepTutor/OpenMAIC 出处；附录 A 签字；导出单份 PDF | `StudyGraph_JC2001_Group5_Final_Report.pdf` + Markdown 源 | §1 的 C1–C11 全部 ✅ |
| | **合计** | | **约 5.5 个工作日** |

---

## 12. 需要你先拍板的 6 个问题

> **状态：6 个问题已全部拍板（2026-12-02），计划进入执行阶段。**

| Q | 问题 | **拍板结论** | 影响 |
|---|---|---|---|
| **Q1** | 正文目标页数 | ✅ **52 页**（区间 48–56 内取中段） | §3.2 / §3.3 / §4 已按 52 重算 |
| **Q2** | "1.5 倍行距"口径 | ✅ **LaTeX 原生 `\onehalfspacing`（18.1pt）** | 词密度 468/页（比 Word 口径多容 2,150 词）；§3.1 / §3.3 / §1 C6 已改 |
| **Q3** | programme of study | ✅ **BSc (BMIS)**，全员同一专业 | 依据 `reports/api_frontend_mapping/api_frontend_mapping.md:3`「JC2001 Group 5, BSc BMIS」；标题页直接写 `BSc (Business Management Information Systems)` |
| **Q4** | 附录 A relative effort | ✅ **全员平分 `0%`** | §8.2 已改；仅 Q5 的一处例外 |
| **Q5** | Zhang Zijian 的 Cycle 4 贡献 | ✅ 用户出让**自己的一半**给他 → **Zhang `+50%` / 出让方 `-50%` / 其余 9 人 `0%`** | §8.2 已落算术核验；**待补：出让方姓名** |
| **Q6** | Appendix B | ✅ **保留 B，删 C 和 D** | §3.4 卷外预算不变 |

**由此产生的两条必查项（已并入质量门）**：
1. **G10（新增）**：全文不得出现 `BSc (CS)` / `BSc (AI)` / "mixed programmes" 等表述；programme 一律 `BSc (BMIS)`。
2. **G11（新增）**：仓库现有草稿里 `ch01_lin_yongtong/draft.md:78`、`ch02_zhang_zijian/draft.md:9` 写 "all ten BSc BMIS" / "10 BSc BMIS Authors" —— **与 11 人冲突**，已在 §4.1「必删」清单中，构建前必须清零。

---

## 附录：本计划用到的可复现命令

```powershell
# 合规排版页数实测（E3）
# 1) 拷 .tex，替换 preamble 为 12pt/2.54cm/\onehalfspacing，TOC 后插 \listoffigures\listoftables
# 2) xelatex 两遍 → 量 PDF 页数与该页词数
python -c "import pymupdf; d=pymupdf.open('reports/final_report/_baseline/_probe_compliant.pdf'); print(d.page_count)"

# 测试基线（P1）
$env:PYTHONUTF8='1'; python -m pytest tests/ -q --disable-warnings --tb=no

# 前端测试
node --test tests/frontend_*.test.cjs

# 数据台账复核
python -c "from backend.app.data.seed_questions import SEED_QUESTIONS as S; print(len(S), sum(len(q['traps']) for q in S))"
python -c "from backend.app.main import app; o=app.openapi(); print(len(o['paths']), sum(len(v) for v in o['paths'].values()))"

# 黑名单扫描（门 G8）
rg -n "147 |4,445|36 trap|12-question|ten members|10 of 10" reports/final_report/*.md
```

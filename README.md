# JC2001 Group 5: Smart Study Assistant System (智学罗盘)

智学罗盘是一款面向课程资料的本地学习助手，支持个人课程、课件原页阅读、中英文思维导图和学习记录。

- [项目介绍](docs/project-overview.md)涵盖使用场景、功能、架构和目录。
- [运行环境声明](docs/environment.md)涵盖主项目启动、可选组件、数据库路径和 Docker 子项目。

在「学习大纲 → 思维导图」中，学习导图按主主题、小标题和末级知识点组织课件。点击主题展开分支，点击末级节点查看要点和来源页。「课件索引」可继续用来逐页浏览。Lecture 1 附有按文件内容匹配、人工核对过的导图。

其他课件可点击「生成学习导图」。后端使用本机 Ollama 在后台处理可读文字，默认模型为 `qwen3:8b`，可通过 `SMARTSTUDY_OUTLINE_MODEL` 指定本机已安装的模型。每节通过层级及页码检查后即可浏览，重试会从未完成的小节继续。完整导图保存后可直接重读。自动整理依赖可提取的文字。

## 个人档案公开浏览（2026-11-23）

演示身份仅保留**吴宇轩**一个样板，其他同学通过「新建学生档案」建立自己的课程空间并使用密码登录。旧的其他演示身份不再支持免密进入；这不会删除数据库内已有的个人课程与作答。

个人空间顶部提供「公开学习档案」开关，默认关闭。开启后，本档案全部课程（包括后续新增）、课件原文、例题与已生成讲解会直接展示在首页「公开学生档案」栏目中，供他人只读查看；学号、密码、会话和个人作答不公开。吴宇轩保留为单一样板体验卡片。关闭公开后，首页卡片及后续公开读取失效；已经被浏览器读取的内容无法撤回。

公开列表直接嵌入首页（`/#public-student-profiles`），已移除独立列表页和跳转链接。点击卡片在当前页面打开只读档案，支持 `/?public=share_...` 直接访问与刷新；返回首页即可继续选择其他档案。浏览不切换为档案所有者、不携带其登录会话，不提供上传、删除、生成、提问或提交作答。后端独立提供只读路由，所有原有修改接口继续校验登录人与课程所有者。公开设置保存在当前服务数据库，已有档案缺少公开字段时仍按私有处理。此功能不把学习内容提交到 GitHub；跨电脑分享仍需要共同访问同一个服务。

验证：`python3 -m pytest tests/test_public_profiles.py tests/test_auth.py tests/test_workspace.py -q`；前端使用现有 Node 回归命令。

## Learning data and team development (2026-11-23)

The screenshot's sidebar percentages, preset streak, daily count, ability radar and mastery scores have been removed from the learner UI. The legacy report view now states that personal statistics are not connected; it no longer requests sample reports or falls back to invented metrics. `/api/reports/summary` and `/api/reports/trend` remain development fixtures, explicitly marked `seed_baseline`. They are not personal reports.

Personal courses already persist accounts, materials and submitted answers in local SQLite. Course/material/exercise counts and saved answers remain available. Study duration is not recorded. Daily totals and streaks are not aggregated. Neither a page-open timer nor a successful model review establishes learning duration or mastery.

GitHub collaboration can continue while a separate shared test service is developed. See [learning data and deployment workflow](docs/learning-data-workflow.md) for the current limits and staged setup. No shared database or public deployment was created by this change.

## 知识精讲的失败恢复与模块覆盖（2026-11-23）

大纲完成不代表精讲完成。知识笔记直接展示已复核批次与模块完成数量；章节分别标记等待生成、正在生成、正在复核、草稿待复核、部分完成、校验失败和暂停。仅参考书目、封面等已处理章节标记为非正文，不显示为漏生成。公开访客看到相同的完成范围，但无法触发生成或查看任务错误详情。

模型输出违反 JSON 长度或结构要求时，同一步骤至多自动重试一次，提示压缩来源备注且继续严格校验，不截断讲解或放宽引用规则。持续失败的批次单独记录，其他章节继续处理；限流、鉴权或服务连接失败仍停止派发并保留已发请求的结果。所有批次完成复核后才进入课程汇总。再次点击继续生成会复用已完成的精讲和有效草稿。

同一模型配置下追加课件时，保留原资料未变化的批次、模块和有效草稿，只对新增资料扩展大纲并生成讲解。更新前页面明确显示旧笔记页数和当前资料页数。未完成真实模型运行时，不把大纲或测试结果当成已生成精讲。

## 知识点大全生成调度优化（2026-11-24）

大纲按来源窗口最多并行规划两段，仍按资料顺序合并；跨窗口只参考前文标题，模块前置引用仍限定在本窗口内。成功窗口立即缓存，遇到服务错误停止派发新窗口，保留已经发出的成功结果，继续生成时不重复规划。已有大纲、批次和草稿继续复用。

精讲从两批起步，草稿通过结构和来源校验后即可增加并行任务，最多四批，无需等待首批完整复核后再扩容。复核仍读取全部本批原文：只需修正个别知识点时返回其位置与完整替换知识点，由服务保留其余内容；需要修改公式、例题、覆盖范围或知识点顺序时才返回整章。合并后重新检查引用、公式索引、图解和原页证据，错误修正不能覆盖已保存草稿。

这些改动减少规划排队、复核阻塞和重复输出，不保证模型服务响应时间。测试使用模拟服务验证并行调度、失败恢复与局部修正，不能作为真实模型提速倍数。若服务端请求持续达到 150 秒上限，仍会暂停并保留进度；可在 API 设置检查服务通道与模型后继续。

后续补充：知识点请求对 `gpt-6.1-sol`、`gpt-6.2-sol` 及其日期后缀尝试 low 推理与 JSON 模式。模型名称可能是兼容服务的别名，不据此宣称服务一定支持；只有服务明确拒绝这些参数时，才在原来的 150 秒总时限内按旧参数回退一次。限流、鉴权失败、超时和其他请求错误不会触发此回退。请求记录包含参数回退次数、输入字符数，以及服务实际返回的推理 token / 缓存 token 用量；不估算服务未返回的用量。

结构化来源中与内容块逐字相同的正文只发送一次；无法完整重建的正文保留。模型请求内将页码与内容块的长 ID 映射为短引用，图片与复核草稿使用同一映射；输出先还原原始 ID，再按原规则检查所属页面、公式、图解及来源覆盖，未知引用仍被拒绝。复核只发送讲解正文，省去服务附加的展示字段及默认空值。继续生成优先复核已保存草稿，随后处理缺失批次，最终显示顺序保持不变。当前管理信息系统资料的来源序列化字符数实测由 148203 减少到 118681（约 19.9%），这不是整体请求 token 降幅或真实模型提速倍数。

## 本地文档理解接入（2026-11-15）

已接入独立本地运行的 MinerU 与 Docling。PDF / PPTX 上传后后台识别文档结构、公式和图形，完成后再衔接模型知识讲解；旧资料可在资料库点击「重新理解文档」。知识点可定位到原文区域，问课件使用内容块 BM25 并补齐邻近上下文。默认采用经本次课件实测的 MinerU；Docling 的公式识别保留复核限制。旧笔记保留并提示版本更新，不自动覆盖已生成内容。

安装、离线运行、安全边界、验证结果及许可说明见 [文档理解接入说明](docs/document-understanding.md)。原有轻量解析仍保留：模型未就绪时可保存文字和原图，但不宣称已经完成深度理解。

## 个人课程学习空间（2026-11-13）

运行 `python3 backend/run.py`，访问 `http://127.0.0.1:8000/`。在「学生登录 → 新建学生档案」填写姓名、自由填写专业并设置至少 6 位密码，新档案从零门课程开始。已有个人档案可在控制台顶部点击「填写 / 修改专业」，自由输入专业或学习方向；保存后立即更新当前档案与身份卡片，刷新、重新登录后仍保留。吴宇轩样板保留演示控制台；个人档案可从身份切换窗口进入。

1. 点击「添加课程」，填写课程名称和学习目标。
2. 点击「添加学科资料」，上传 PPTX、PDF、DOCX、TXT 或 MD，可多选或拖入；每份上限 12 MB、150 页、180000 字符。旧 PPT 请先另存为 PPTX；扫描件和图片暂不支持 OCR。
3. 在「学习大纲」选择资料，可切换列表或思维导图。添加知识点时填写内容，可指定上级知识点、关联原文页码并标记「已掌握」。导图的本地候选从课件正文筛选，点击可回查原页，选中「加入大纲」后保存。公开档案可只读浏览已保存的大纲，掌握进度仅本人可见。
4. 提交例题后保存作答、反馈及可用参考答案，刷新或后端重启后仍可恢复。资料库每份文件提供「删除资料」，顶部提供「清空课程知识库」；确认后删除所选原文、PDF 原文件、AI 讲解、例题及相关作答，并清除本课程知识点大全，保留课程与档案。操作无法在页面撤销，可重新上传。相关分析或课程总结进行中会阻止删除。新课程不再提供示例 TXT 添加入口。

PDF 先读取文字层；遇到损坏的 Unicode 映射时，依据嵌入字体 cmap 与 ssty 字形证据恢复数学符号，不按课程内容猜测。无法恢复的符号以 `�` 标记，相关页暂停参与 AI 解读、检索和例题提取。原文处的「核对原页（含公式）」显示原 PDF 渲染图，保留分式、根号、上下标和图表；纯文本用于检索，不能视为公式布局转写。当前未启用 OCR，不会把扫描件或公式图片标为识别完成。

AI 可使用服务器 `.env` 中的 `DASHSCOPE_API_KEY`（或 `QWEN_API_KEY`）与 `QWEN_MODEL`，也可使用页面「API 设置」中的公开 HTTPS、OpenAI-compatible 模型接口。课件按页分批分析并显示进度，讲解和学习任务关联来源页。没有模型时仍可整理原文、检索和作答，界面明确标注 AI 尚未生成；没有参考答案时不无依据判分。模型输出需结合原文核对。

展示结构：知识精讲按课件顺序直接列出中英文知识点、公式、符号和适用条件；不再在此展示分层活动、额外自测或例题解答。所有已提取例题及完成复核的 AI 来源例题统一放入「例题练习」，保留原题编号与已有作答；同源 AI 讲解作为折叠参考解答附在原题下，未匹配到原题的例题单独提供作答框。模型参考解答不会充当课件标准答案自动判分。原题或公式待核验时可保存思路，暂不自动判分。已有成果刷新即可采用新展示，无需重新调用模型。

自动图解：上传时在本机提取 PDF 图片 / 连通矢量区域、PPTX 内嵌 PNG/JPEG，并保留来源页码。每页最多四个候选；复杂矢量图、Office 原生图表等可能需要核对原文件，不能保证全部正确裁出。图解与对应知识点放在一起，提供中英文「这张图怎么看」与知识结论。模型可输出流程图、概念关系图、依据原文数值的柱形 / 折线 / 散点图，以及正态分布教学示意；页面只渲染受限数据结构，不执行模型脚本或 SVG。未提供图片、关系不完整、数值无法对应原文时标为待核对，隐藏不可靠的重绘；原图仍可在本机查看。图片页无文字且未启用图片输入时，不生成虚构知识。历史资料在明确重新生成时补提原图；旧笔记继续保留。原图接口与课程一样按所有者鉴权，图片只在可见时加载。

在「学习大纲」搜索课件文字并点击结果，即可查看对应的 PDF 原页或 PPTX 幻灯片。PPTX 预览使用本机 LibreOffice，若 `soffice` 不在 PATH 中，可通过 `SMARTSTUDY_SOFFICE` 指定可执行文件，或将课件另存为 PDF。点击「生成本页解读」仅处理当前页，结果按页和界面语言保存。开启原图辅助识别，或当前页无可读文字时，生成会使用该页图片。

知识讲解与数学排版：知识点按核心结论、定义、直觉、用途、条件与概念联系组织；只展示资料支持的条目。公式附符号释义与适用条件，来源例题的完整解答放在练习区。公式用本地 KaTeX 排版，支持分式、根号、希腊字母、上下标、积分和矩阵；无法排版时保留转义后的表达式供核对。每批先生成教学草稿，再单独调用模型对照原文检查来源、符号、解答和学习路径，最后汇总课程总览。界面展示实际阶段与复核摘要；这是资料整理与教学复核，不会训练模型权重，也不展示模型内部思维。复核仍可能出错，请结合原文判断。

含复杂公式的 PDF 可在 API 设置中开启「用课件原图辅助识别图解与公式」，并选用服务商明确支持图片输入的模型。此选项默认关闭；开启后，当前课程相关 PDF 原页或 PPTX 内嵌图片会随请求发送给所配置的模型，增加用量。连接测试只验证文字调用。分式、上下标等布局证据不足时，保留文字知识点继续生成，将相关公式、符号表、例题题干与确定解答暂存为待核验提示，附原页入口；不会因单处不确定公式丢弃整批文字，也不从扁平文字猜补。页面单独标明待核验页数和章节，模型复核不能将未核验的数学内容标为通过。文字整理完成不代表公式识别已完成。当前原页辅助适用于已保存原文件的 PDF 与可提取 PNG/JPEG 图片的 PPTX，不提供扫描件通用 OCR 或 Office 公式对象的完整结构转换。新版内容需重新生成后显示，历史结果仍可查看。短页每批最多合并 4 个片段，正文总量最多 10000 字符；先同时处理两批，草稿通过来源校验后即可逐步增加至最多四批，无需等复核完成；每批仍有整理与复核两次调用，另有课程汇总。通过结构校验的草稿会先显示并标注待复核，模型复核完成后更新。结果按资料顺序排列。失败可复用草稿及乱序完成的批次，避免重复生成；遇到限流停止派发新批次并保存其余已发请求的结果。旧任务继续时保留已完成章节，仅合并尚未处理的短页。页面展示本轮首份草稿、首批复核及总耗时；串行对照是同一组实测请求耗时相加的估算，不重复付费运行。当前 gpt-6.1-sol / gpt-6.2-sol 的知识点任务尝试 low 推理强度与 JSON 输出模式，并为推理预留额外 token；兼容接口明确拒绝参数时回退一次，其他模型保持原调用参数。知识点任务的单次模型请求设有 150 秒总时限，超时明确提示并保留已完成内容和草稿，避免长解答在旧的 55 秒上限被过早中断或连接长期不结束。

生成进度和每批结果会保存。模型限流、接口报错或服务重启后，重新打开同一课程并点击「继续生成」可复用已完成的批次。新增资料会自动更新笔记；模型配置与来源批次一致时复用已完成批次，只分析新增部分。自动启动失败可手动更新新增资料；明确点击已完成笔记的「重新生成」则重新分析全部资料。连通测试和生成请求均由后端转发；课程数据库不保存 API Key。`POST /api/workspace/courses/{course_id}/guide` 启动 / 继续任务，`GET /api/workspace/courses/{course_id}` 返回进度与结果，`POST /api/workspace/model/test` 测试自己的模型配置。

个人档案、课程、提取文字、分析结果和作答保存在本机 `.local/workspace.sqlite3`（已忽略提交），可用 `SMARTSTUDY_DB_PATH` 覆盖路径。上传的 PDF / PPTX 原文件保存在同一数据库，用于原图核对，原页 API 与课程资料一样按会话和所有者隔离；其他格式保留提取文字，不提供原文件下载。旧 PDF 若没有原文件，需要重新上传以启用原页核对。密码以盐化哈希存储，资料 API 使用随机会话并按档案隔离。浏览器保存最近登录档案与会话；非敏感模型设置保留在浏览器中；API Key 仅保存在当前标签页的 SessionStorage。旧版 LocalStorage 密钥在页面加载时迁移并移除；关闭标签页后可能需要重新填写。密钥会用于所选服务商调用，后端不把临时密钥写入个人数据库。

如果升级前创建的姓名仍显示演示学号（例如 `50106070`），先刷新页面。新版保留自定义姓名并显示「登录并恢复个人空间」，用原姓名、原密码登录即可读取服务器上的真实个人档案，无需重复注册。页面与脚本通过 HTTP `Cache-Control: no-store` 避免持续加载旧版资源。

本机安全边界：请通过 `http://127.0.0.1:8000/` 打开页面。后端限制 Host 与跨域来源，拒绝外部网站和 `file://` 的 API 请求；保留本机 3000、5500 开发端口。页面只执行本地脚本，图表依赖已按固定版本与 npm SHA-512 完整性核验后保存到本地。数据库文件使用 0600 权限，启动脚本为新运行文件设置私有权限。此加固不等于全机安全检测；具有网页读取权限的浏览器扩展仍属于用户信任边界。

专项回归：`python3 -m pytest tests/test_workspace.py tests/test_workspace_guide.py -q`。测试覆盖档案隔离、持久化、文件解析、全量知识点生成、引用验证、断点继续和模拟模型响应；真实外部模型效果需在配置有效密钥后验证。

## Cycle 4 — Hao Jiang's GraphRAG retrieval prototype

The [Cycle 4 assignment](reports/cycle4_task_assignment_2026-11-03.md) covers 3–30 November 2026. Hao Jiang's bounded retrieval slice was implemented and verified locally on 9 November 2026.

- **Try it:** start `python3 backend/run.py`, then open `http://127.0.0.1:8000/retrieval.html` or use **Concept learning** in the workspace sidebar. Choose a learning goal, read the bilingual authored explanation and worked example, then complete two practice questions with specific feedback.
- **Scope:** three computer architecture topics, 12 graph facts and 9 edges, with source references, graph paths and an optional developer comparison. The learning page selects fixed teaching cards; it does not answer arbitrary questions or require a model key.
- **Reproduce:** `python3 scripts/evaluate_retrieval.py --evaluate` and `python3 -m pytest tests/ -q --disable-warnings`.
- **Verified:** 43 retrieval tests and 42 learning-workflow tests; 317 project tests passed overall. Desktop/mobile learning and failure paths were checked. The original 12 research cases retain one missed relevant query and one irrelevant alias match; the learning page separately withholds explicit sales-pipeline queries. No model accuracy or learning improvement is claimed.
- **Learning revision:** [Problem, teaching workflow, acceptance checks and evidence](reports/final_report/ch05_jiang_hao/cycle4/learning_revision.md).
- **Delivery and limitations:** [Hao Jiang's Cycle 4 package](reports/final_report/ch05_jiang_hao/cycle4/README.md).
- **Individual understanding:** `NEEDS REVIEW` until Hao Jiang independently reviews, explains and demonstrates the work. Team-wide Cycle 4 completion is not claimed.

The Cycle 3 material below is historical context; its older counts are not a current test or corpus inventory.

### Local development checks

- Backend regression: `python3 -m pytest tests/ -q --disable-warnings`.
- Knowledge module runtime: Node.js 22+ and pinned OpenMAIC package; install with `pnpm install --frozen-lockfile --ignore-scripts` in `integrations/openmaic`. See [bridge setup](integrations/openmaic/README.md).
- Frontend request and workspace regression (Node.js 18+; no npm dependencies): `node --test tests/frontend_requests.test.cjs tests/frontend_workspace.test.cjs`.
- Quiz diagnosis requests time out after 10 seconds and use local question feedback. Changing or resetting a question cancels the previous request and prevents stale results from updating the page. The legacy report view makes no sample-statistics requests.







An intelligent study and misconception-diagnostic assistant powered by Knowledge Graphs and LLMs, developed for undergraduate STEM and professional exam preparation.







Course: **JC2001 Introduction to Software Engineering (Academic Year 2026–27)**  



Institution: **University of Aberdeen**  



Degree Programme: **BSc in Business Management and Information Systems (BSc BMIS)**  



Academic Supervisor: **Dr. Shahzad Mumtaz** (`[redacted]`)  







---







## 🧭 当前周期







> **Cycle 3 · Reports Cycle**——软件基线已冻结，本周期**不写新功能**，唯一目标是把 50% 权重的期末 Technical Report 从「0 页」推进到「可提交的初创级技术与落地报告」。



> 与 004 审计并行（见下方"并行周期"）。







| 项 | 事实（可核验） |



| :--- | :--- |



| 软件基线 | 8 个 API 端点 · **145 个 pytest 用例全绿** · 12 题 × 4 学科 × 36 陷阱 · 3 张 UML 图 |



| 报告硬指标 | 正文 40–60 页 · ≥18 张图表 · ≥25 条 Harvard 引用 · 10 人各署名 ≥3 页 · 正文禁贴源码 |



| 总纲文档 | [`reports/cycle3_master_plan.md`](reports/cycle3_master_plan.md) |



| 规范包 | [`specs/003-cycle3-startup-report/spec.md`](specs/003-cycle3-startup-report/spec.md) |







---







## 👥 Team Roster & 全周期团队分工全景 (Group 5)







本团队共 10 人，严格遵循 JC2001 软件工程全生命周期治理规范。下表记录全员在 **Cycle 1（概念与立项）**、**Cycle 2（需求、UML与MVP）** 与 **Cycle 3（期末大报告与交付）** 中的职责映射与产出归属：







| # | 姓名 / 学号 | 团队角色 | Cycle 1 · 概念与立项 (09-14 → 09-25) | Cycle 2 · 需求建模与 PoC MVP (09-28 → 10-16) | Cycle 3 · 期末大报告与交付收口 (10-17 → 12-14) | 任务包 / 章节归属 |



| :-: | :--- | :--- | :--- | :--- | :--- | :-: |



| 1 | **吴宇轩**<br>（学号已脱敏） | **Team Leader<br>& Project Manager** | 项目总治理、立项提案统筹、导师 Kick-off 会议组织、WBS 工时治理 | Sprint 迭代规划与风险登记、基线合并管理、UML 交叉审核、004 实证审计 | 前置页（Title/Decl/Abstract/TOC）+ **Ch7** 结论与未来展望 + **附录 A** 全员工时档案统筹 + 全篇总集成提交 | 组长统筹 / Ch7 |



| 2 | **林泳桐**<br>（学号已脱敏） | **Lead Business Analyst<br>& 联合课题奠基人** | **Phase 1 Lead**：课题构想发起、痛点调研、考点概念建模、提案背景与目标起草 | 需求规格深化、全局用例图建模、用户旅程图设计、需求追踪矩阵构建 | **Ch1** Introduction and Project Context（5–6 页：问题陈述、竞品矩阵、SMART 目标、认知架构） | [任务包 01](reports/cycle3_task_packs/01-ch1-introduction-lin-yongtong.md) |



| 3 | **王思鉴**<br>（学号已脱敏） | **System Architect<br>(UML & Knowledge Graph)** | 技术可行性分析、GraphRAG 拓扑设计、系统架构范围界定 | **Phase 2 Co-Lead**：UML 2.5 核心模型设计（Class图、Sequence时序图、Component组件图）、Neo4j 知识本体建模 | **Ch4** System Design and Architecture（9–11 页：四层架构、ADR 决策、上下文模型、图拓扑） | [任务包 04](reports/cycle3_task_packs/04-ch4-architecture-wang-sijian.md) |



| 4 | **江昊**<br>（学号已脱敏） | **PoC Lead Developer<br>(GraphRAG & Backend)** | 原型可行性预研、Neo4j AuraDB 云端连通性与 API 压测 | **Phase 3 Co-Lead**：FastAPI 后端脚手架、Pydantic CamelModel 规范契约、Cypher 遍历引擎实现 | **Ch5.1–5.2** 技术栈、软件结构、API 契约、领域模型 + **附录 D** 技术栈规格表（5–6 页） | [任务包 05](reports/cycle3_task_packs/05-ch5-1-2-implementation-jiang-hao.md) |



| 5 | **谢炜昕**<br>（学号已脱敏） | **Lead QA & Report Lead<br>& 联合课题奠基人** | **课题奠基人**：提案学术规范审核、格式合规检查、学术诚信声明签署 | 测试策略制定、UML 一致性审计、评测引擎基线对比（`systematic_eval_engine.py`） | **Ch3** Use Cases and Requirements Modelling（6–7 页）+ **附录 B** 全量用例规格书 + 全篇格式统稿 | [任务包 09](reports/cycle3_task_packs/09-ch3-use-cases-xie-weixin.md) |



| 6 | **张梓健**<br>（学号已脱敏） | **Business Analyst<br>(User Stories & NFR)** | 用户画像（Persona）定义、备考压力问卷分析、系统收益模型 | **Phase 2 Co-Lead**：用户故事拆解、Gherkin 验收标准、非功能需求（NFR）与 MoSCoW 边界矩阵 | **Ch2** Functional and Non-Functional Requirements（6–7 页：14 条 MoSCoW 规格、NFR 度量） | [任务包 02](reports/cycle3_task_packs/02-ch2-requirements-moscow-zhang-zijian.md) |



| 7 | **习羽赛**<br>（学号已脱敏） | **UI/UX Designer<br>& Frontend Engineer** | 初始交互线框草图绘制、交互流程设计、提案 UI 配图 | 高保真交互设计、Cyber Obsidian 深浅双主题、ECharts 五维认知雷达图集成、对比沙盒组件 | **Ch5.5** Graphical User Interface（4–5 页：设计哲学、组件状态机、响应式适配走查） | [任务包 03](reports/cycle3_task_packs/03-ch5-5-gui-xi-yusai.md) |



| 8 | **董思钦**<br>（学号已脱敏） | **PoC Logic Developer<br>(Diagnosis & Quiz)** | 诊断考点结构调研、SMART 目标细化、MMLU 基准题库收集 | **Phase 3 Co-Lead**：认知陷阱工程与诊断算法、12 题 36 陷阱矩阵设计、苏格拉底追问逻辑实现 | **Ch5.3–5.4** 题库陷阱工程与认知诊断算法（5–6 页：因果拓扑链、算法复杂度分析） | [任务包 06](reports/cycle3_task_packs/06-ch5-3-4-trap-diagnosis-dong-siqin.md) |



| 9 | **杨明杰**<br>（学号已脱敏） | **Software Testing Lead<br>& User Manual Author** | 质量度量与测试方案规划、pytest 工具链选型与评估 | 自动化测试用例编写、边界与负向测试、HTTP 429 容错与重试测试、**145 个用例全绿基线** | **Ch6** Testing and Evaluation（7–8 页）+ **附录 C** 测试日志 + 8–12 页 PoC User Manual PDF | [任务包 07](reports/cycle3_task_packs/07-ch6-testing-yang-mingjie.md) |



| 10 | **梁子铉**<br>（学号已脱敏） | **Deployment & Media Lead<br>(DevOps & Video)** | 团队协同环境搭建、演示时间线规划、媒体素材准备 | 环境容器化与部署脚本、Git 工作流守则执行监控、PoC 演示运行环境保障 | **Ch5.6** Deployment and Reproducibility（3–4 页，初稿已就绪）+ 15 分钟演示视频制作 + 演示 PPT | [任务包 08](reports/cycle3_task_packs/08-ch5-6-deployment-liang-zixuan.md) |







---







## 📦 文件周期归属







判定依据：git 提交时间 + 里程碑合并提交 + 各 `specs/0xx/spec.md` 创建日期（`reports/` 目录曾在 2026-10-09 被删除重建，因此**不采用文件修改时间**）。







### Cycle 1 · 概念、组队与可行性论证（2026-09-14 → 09-25 · 已结项）



**周期目标**：确立系统问题定义、团队治理破冰、可行性论证、竞品差异化分析与正式项目提案（Project Proposal）交付。这是回答"问题值不值得做"的周期。



#### 👥 Cycle 1 全员具体任务分工与交付明细



| 成员 | 角色 | 本周期要做与实际完成的事情 | 核心交付物与成果 |

| :--- | :--- | :--- | :--- |

| **吴宇轩** | PM / 组长 | 统筹组建团队、制定 4 阶段 WBS 分工矩阵；主持学术导师 Dr. Mumtaz Kick-off 线上会议；统稿并提交正式提案 PDF | [`reports/project_proposal.pdf`](reports/project_proposal.pdf)、[`docs/archive/practical1_deliverables.md`](docs/archive/practical1_deliverables.md) |

| **林泳桐** | Lead BA | **Phase 1 负责人**：发起"从被动死记硬背到 GraphRAG 认知排雷"课题构想；调研考点盲区与大学考前复习痛点；起草提案背景与目标 | 课题学术构想、问题陈述、提案背景章节起草 |

| **王思鉴** | 架构设计 | 评估 GraphRAG 结合知识图谱技术可行性；调研 Neo4j 云端 AuraDB 约束与 Cypher 性能边界；确定架构技术选型范围 | 技术可行性分析、系统三层架构初步范围定义 |

| **江昊** | 核心开发 | 搭建本地与云端 Neo4j 图数据库连接测试脚手架；验证阿里云百炼 Qwen-Turbo API 调用延迟与并发吞吐 | 数据库连通性脚本、API 压测报告 |

| **谢炜昕** | QA Lead | **课题联合奠基人**：主导提案学术合规性审查；执行全篇 Turnitin 原创性预审；统筹全员签署学术诚信声明与破冰档案 | 提案规范审查、学术诚信与全员破冰档案 |

| **张梓健** | 业务分析 | 建立 3 类典型用户画像（Persona A/B/C）；开展大学生备考焦虑与刷题习惯问卷调研；测算系统降本增效价值 | Persona 分析、用户备考痛点问卷数据报告 |

| **习羽赛** | UI/UX 设计 | 绘制第一代系统低保真草图与学生交互旅程图（User Journey）；设计 ECharts 认知五维能力雷达图构想 | 提案交互线框图、学习旅程图配图 |

| **董思钦** | 逻辑开发 | 梳理大二核心学科错题特征；将非结构化试题拆解为"核心考点-前置定理-易错陷阱"三元组；起草 5 项 SMART 量化指标 | SMART 指标体系、初步错题因果样本集 |

| **杨明杰** | 测试规划 | 制定项目质量保证（QA）度量指标方案；对比各类自动化测试工具（pytest / unittest），确立基于 pytest 的测试基准 | 质量管理方案、pytest 自动化测试选型论证 |

| **梁子铉** | 协同与媒体 | 搭建团队协同 GitHub 仓库、Teams 沟通协作频道；规划演示与音视频方案；统筹交付包格式规范 | 团队协同环境配置、提案中英多格式排版 |



#### 📂 Cycle 1 关联归档文件



| 路径 | 内容 |

| :--- | :--- |

| `docs/archive/practical1_deliverables.md` | Practical 1 破冰、角色分配与团队协作记录 |

| `docs/archive/ORIGINAL_REQUEST.md` | Cycle 1 原始需求存档（含交付验收清单） |

| `reports/project_proposal.md` / `.pdf` / `.docx` | 正式项目提案（9 月 25 日提交版） |

| `reports/week1_team_review_pack.pdf` / `_zh.docx` | Week 1 团队复盘包（中英两版） |

| `reports/competitor_analysis.md` | 六维竞品对比矩阵与认知架构分析（后续 Ch1 素材） |

| `reports/JC2001_Group5_项目规划书.pdf` / `.docx` | 项目规划书（中文版） |

| `scripts/verify_week1_deliverables.py` | Week 1 交付物一致性校验脚本 |

| `scripts/generate_proposal_docs.py` | 提案 docx / pdf 自动生成脚本 |

| `scripts/generate_project_plan_cn.py` | 中文规划书生成脚本 |

| `scripts/generate_review_pack.py` / `_zh.py` | 复盘包生成脚本 |



### Cycle 2 · 需求工程、系统建模与 PoC MVP（2026-09-28 → 10-16 · 已结项）



**周期目标**：确立 14 条 MoSCoW 需求基线、构建 UML 2.5 核心模型、实现全栈可交互的 PoC MVP 软件、沉淀 145 个自动化测试用例，并通过 Cycle 2 进度报告与导师简报验收。这是回答"把东西做出来并证明可行"的周期。



#### 👥 Cycle 2 全员具体任务分工与交付明细



| 成员 | 角色 | 本周期要做与实际完成的事情 | 核心交付物与成果 |

| :--- | :--- | :--- | :--- |

| **吴宇轩** | PM / 组长 | 组织 Sprint 迭代周会、维护风险登记表；领导 Cycle 2 进度报告（936 行）汇编；主导导师简报与中英双语材料验收 | [`reports/phase2_cycle2_progress_report.pdf`](reports/phase2_cycle2_progress_report.pdf)、导师双语简报 |

| **林泳桐** | Lead BA | 深度解析官方实验与讲义；构建全局系统上下文模型（System Context Model）与全局用例图（Use Case Diagram）；制定需求追踪矩阵（RTM） | 全局用例模型、需求来源表、[`reports/figures/fig_use_case_diagram.svg`](reports/figures/fig_use_case_diagram.svg) |

| **王思鉴** | 架构设计 | **Phase 2 Co-Lead**：主导系统 UML 2.5 建模（类图、排雷时序图、组件架构图）；规范四层逻辑拓扑与 ADR 技术决策矩阵 | 上下文模型图、[`reports/figures/fig_seq_diagnose.svg`](reports/figures/fig_seq_diagnose.svg)、ADR 架构决策表 |

| **江昊** | 核心开发 | **Phase 3 Co-Lead**：设计 FastAPI 后端体系；建立 Pydantic `CamelModel` 双命名自动化校验；实现 8 个 RESTful API 端点与 Cypher 遍历 | [`backend/app/`](backend/app/) 后端服务、8 端点契约实现、`backend/run.py` |

| **谢炜昕** | QA Lead | 主导 UML 模型与需求基线一致性审查；编写基线测试评测引擎（`systematic_eval_engine.py`）；统筹 Cycle 2 质量门禁与导师问答库 | UML 一致性审计报告、MMLU 12 学科评估流水线 |

| **张梓健** | 业务分析 | **Phase 2 Co-Lead**：拆解 14 条 MoSCoW 需求（Must 6、Should 4、Could 2、Won't 2）；制定 5 大类可量化非功能需求（NFR）与验收用例 | 14 行 MoSCoW 矩阵表、NFR 规格度量标准 |

| **习羽赛** | UI/UX 设计 | 构建 Cyber Obsidian 深色现代学习控制台风格；设计无打包依赖的零构建原生前端（HTML/CSS/JS）；集成 ECharts 5.5.1 五维能力雷达图 | [`frontend/`](frontend/) 交互系统（深浅主题、推理折叠手风琴、沙盒对比器） |

| **董思钦** | 逻辑开发 | **Phase 3 Co-Lead**：设计 12 题 × 4 学科 × 36 陷阱矩阵；研发认知排雷诊断算法（查表匹配 + 因果溯源）；实现苏格拉底式启发式追问提示词 | [`backend/app/data/seed_questions.py`](backend/app/data/seed_questions.py)（36 陷阱因果树） |

| **杨明杰** | 测试工程 | 编写 9 大测试套件模块、78 个测试函数、通过参数化展开为 **145 个自动化用例**；覆盖正常流、边界异常、负向用例及 HTTP 429 容错 | [`tests/`](tests/) 测试套件（**145 passed 100% 全绿**） |

| **梁子铉** | 部署与媒体 | 编写本地与容器化一键部署脚本；实施 Git 提交守则与分支策略审查；编制 Week 6 UML 实验报告与前备演示素材 | [`reports/week6_lab_submission_guide.md`](reports/week6_lab_submission_guide.md)、单进程离网部署包 |



#### 📂 Cycle 2 关联归档文件



| 路径 | 内容 |

| :--- | :--- |

| `backend/` | FastAPI 后端（`app/models`、`app/routers`、`app/services`、`app/data/seed_questions.py`、`run.py`） |

| `frontend/` | 零构建前端（`index.html` / `style.css` / `app.js`），深色控制台 + 双语 |

| `tests/` | 9 个测试文件、78 个 test 函数、参数化展开后 **145 个用例全绿** |

| `specs/001-landing-and-auth-portal/` | 门户与学号登录规范包 |

| `specs/002-frontend-visual-overhaul/` | Cyber Obsidian 视觉体系规范包 |

| `reports/phase2_tasks/` | 四路并行任务包（需求 / 架构 / 后端 / QA 报告） |

| `reports/week2_execution_guide.md` | Phase 2 第 2 周团队执行计划 |

| `reports/week3_plan.md` + `week3_supervisor_briefing_and_qa.*` | Week 3 计划与导师简报问答 |

| `reports/phase2_cycle2_progress_report.md` / `.docx` / `.pdf` | **Cycle 2 里程碑进度报告**（936 行 / 9 节） |

| `reports/phase2_supervisor_briefing_bilingual.docx` + `_check.json` | 中英双语导师简报 + 校验结果 |

| `reports/api_frontend_mapping.md` + `api_frontend_mapping/` | 前端–后端 API 全量映射（md / mmd / png / svg） |

| `reports/figures/` | 上下文模型图、全局用例图、排雷时序图（`.mmd` / `.png` / `.svg` 三件套） |

| `reports/diagrams/` | `JC2001_Week6_UML_Lab_Practices.drawio` 与 drawio 打开页 |

| `reports/assumptions.md` / `report_data_contract.md` | 假设登记表与报告数据契约 |

| `reports/week6_lab_submission_guide.md` | Week 6 UML 实验提交指南 |

| `scripts/verify_poc.py` | PoC 端到端自检脚本 |

| `scripts/generate_phase2_briefing.py` | 导师简报生成脚本 |

| `graphrag（终）/` | GraphRAG 自建管线（`auto_builder.py`、`real_graph_engine.py`、`systematic_eval_engine.py`、`ragas_evaluator.py`）+ MMLU 12 学科 CSV |

| `.env.example` / `requirements.txt` / `.gitignore` | 环境与依赖基线 |



### Cycle 3 · Reports Cycle（2026-10-17 起，当前周期）







**产出**：期末大报告 7 章正文 + 4 附录、9 份组员任务包、导师问答库、部署与视频素材。软件基线冻结。







| 路径 | 内容 | 状态 |



| :--- | :--- | :-: |



| `reports/cycle3_master_plan.md` | **Cycle 3 总纲**：报告蓝图、分工矩阵、三周里程碑、风险登记 | ✅ |



| `specs/003-cycle3-startup-report/` | Cycle 3 规范包（spec / plan / tasks） | ✅ |



| `reports/cycle3_task_packs/` | 9 份组员任务包（Ch1–Ch7 逐章拆解）+ README | ✅ |



| `reports/supervisor_qa_defense_library.md` | 组会问答防身库 | ✅ |



| `reports/final_report/ch05_liang_zixuan/` | Ch5.6 部署与可复现性初稿、图 5.5、演示大纲、来源清单 | 🟡 初稿 |



| `README.md`（本文件） | 周期归属清单 + 当前周期任务看板 | 🟡 本次更新 |







> 说明：其余章节（Ch1–Ch4、Ch5.1–5.5、Ch6、Ch7、附录 A–D）尚未在仓库落地，责任人见下方待办表。







### 并行周期 004 · 画像与幻觉主张实证审计（2026-10-18 起）







**产出**：一组可复现的审计证据 + 诚实结论 + 报告句子级改写清单。**不新增产品功能。**







| 路径 | 内容 | 状态 |



| :--- | :--- | :-: |



| `specs/004-persona-hallucination-audit/spec.md` | 审计规格（E0–E3 证据等级 / L1–L4 幻觉分级 / V0–V3 结论等级） | ✅ |



| `specs/004-persona-hallucination-audit/tasks.md` | T001–T024 任务清单 | ✅ |



| `specs/004-persona-hallucination-audit/contracts/` | 四份契约（audit-result schema / online-experiment / report-claim-contract / quickstart） | ✅ |



| `specs/004-persona-hallucination-audit/plan.md` | 实现计划（含本次 README 整理的周期判定依据） | ✅ |



| `scripts/audit_hallucination_l1_l3.py` | L1 内容 / L2 归因 / L3 泄漏审计器 | ✅ |



| `scripts/audit_persona_claims.py` | 画像断言溯源与需求映射审计器 | ✅ |



| `scripts/audit_online_baseline.py` | 在线 LLM 基线对照脚手架（无 Key 时退出码 0 跳过） | ✅ |



| `reports/audit/*.csv` + `verdict.json` | 审计产物（L1 84 行 / L2 36 行 / L3 12 行） | ✅ |







### 课程输入（非周期产物，仅作依据）







仓库内已 tracked：`docs/course/2026-27-GroupProjectDescription-and-Requirements.txt`（官方 Brief）、`docs/course/2026-27-Week1-Lecture1-Introduction&CourseOverview.txt`、`docs/course/2026-27-Week1-Practical1-IntroductionsGroups&Projects.txt`。







其余讲义（`JC2001-GroupProject-SupervisorAllocation.pdf`、`(Week1/4/5/6/7)-*.pdf`、`Lecture 4.pdf`、`1-Scenario Based Architecture.pdf`、`UML Draw Practices.pdf`、`User-Case-Diagram-Lab.pdf`、`project_proposal-SM.pdf`）按 `.gitignore` 的 `/*.txt`、`/*.pdf` 规则**不入库**，留在本地 `docs/course/` 即可。







### 根目录清理与工作区卫生治理（已于 2026-10-23 全面完成）







严格遵循宪章原则 V「根目录零污染」，已实现工作区 100% 洁净基线：







| 类别 / 原位置 | 现位置 / 处置 | 治理意义 |



| :--- | :--- | :--- |



| `practical1_deliverables.md` | → `docs/archive/practical1_deliverables.md` | 历史立项存档，已同步更新自动化验证路径 |



| `ORIGINAL_REQUEST.md` | → `docs/archive/ORIGINAL_REQUEST.md` | 原始需求凭据归档 |



| `project-proposal-draft.md` | 物理删除 | 清理重复无用的未定稿草稿 |



| `(Week1)*.txt`、`JC2001-GroupProjectDescription*.txt` | → `docs/course/` | 官方课程说明规范归位 |



| 根目录 14 份课程 PDF 讲义与实验材料 | → `docs/course/` | 课件全部移入子目录，根目录不再散落讲义 |



| `scraped_*.js/html`、`_extract_*.py`、`_unpack.py`、`_week5_*` | 彻底物理删除 | 清理爬虫临时反编译碎屑与缓存，消除根目录垃圾 |



| `graphrag（终）/` 与 `backend/` 泄露密钥 | 环境变量脱敏 (`os.getenv`) | 杜绝凭证泄露风险，符合学术诚信与代码安全准则 |



| `.gitignore` 规则固化 | 固化 `/*.pdf`、`/*.txt`、临时脚本过滤 | 彻底防止未来会话再次产生根目录污染 |







---







## 🎯 当前周期（Cycle 3 · Reports Cycle）全员任务执行总览



> **⚠️ 本周期核心原则**：软件代码基线已全面冻结，**本周期不写新功能代码**！唯一核心使命是全力将占期末成绩 **50% 权重** 的 **Technical Report（40–60页，官方固定七章）**、演示视频（20%）及用户手册（30%软件随附）推进至高质量交付。

> 

> **分工模式**：10 位组员一人负责一章，素材全部源自仓库已有文件与实测数据，绝不无中生有，严禁正文贴源码！



### 👥 Cycle 3 全员具体撰写任务与图表指标清单（责权到人）



| 成员 | 负责章节与角色 | 目标页数 | 本周期必须撰写的具体小节与核心内容 | 必须包含的图表（已锁死） | 必须引用的仓库源素材 | 专属任务包入口 |

| :--- | :--- | :-: | :--- | :--- | :--- | :-: |

| **林泳桐** | **Ch1** Introduction & Project Context<br>*(Lead BA)* | 5–6 页 | **1.1** 考前复习盲点与被动记忆痛点；**1.2** 现有通用 LLM 剧透式作答与学术幻觉；**1.3** 竞品横向分析（≥5 竞品）；**1.4** 三类目标用户画像；**1.5** 5 大 SMART 量化目标；**1.6** 核心特性与商业落地价值 | **Fig 1.1** 价值主张画布<br>**Fig 1.2** 竞品二维定位图<br>**Tab 1.1** 竞品对比矩阵<br>**Tab 1.2** SMART 目标表<br>**Tab 1.3** 3类用户画像表 | [`reports/competitor_analysis.md`](reports/competitor_analysis.md)<br>[`reports/project_proposal.md`](reports/project_proposal.md)<br>004 画像审计结论 | [任务包 01](reports/cycle3_task_packs/01-ch1-introduction-lin-yongtong.md) |

| **张梓健** | **Ch2** Functional & Non-Functional Requirements<br>*(BA)* | 6–7 页 | **2.1** 需求捕获来源与局限性分析；**2.2** 14 条 MoSCoW 需求规格清单（重点论证 **Won't 为什么主动砍掉**）；**2.3** 五大类非功能需求（易用性、性能、可靠性、安全性、可维护性）的可度量指标；**2.4** 精益范围界定（Lean Scoping） | **Fig 2.1** MoSCoW 分布柱状图<br>**Tab 2.1** 需求来源表<br>**Tab 2.2** 14 行 MoSCoW 矩阵<br>**Tab 2.3** 5 类 NFR 量化规格表 | [`reports/assumptions.md`](reports/assumptions.md)<br>Cycle 2 进度报告 §2<br>[`backend/app/models/`](backend/app/models/) | [任务包 02](reports/cycle3_task_packs/02-ch2-requirements-moscow-zhang-zijian.md) |

| **谢炜昕** | **Ch3** Use Cases & Requirements Modelling<br>*(QA & 报告统稿)* | 6–7 页<br>+ 附录 B | **3.1** 系统边界与参与者（Student / Supervisor）；**3.2** 全局用例图解析；**3.3** 6 大核心用例规范表（作答、排雷诊断、雷达分析、登录、注册、学科切换，含前置/主流程/异常流/后置）；**3.4** 答题状态机模型；**3.5** 需求追踪矩阵与附录 B 编纂 | **Fig 3.1** 全局用例图（复用既有图）<br>**Fig 3.2** 答题状态机时序图<br>**Tab 3.1** 6 大用例规格摘要表<br>**附录 B** 全量需求追踪矩阵（RTM） | [`reports/figures/fig_use_case_diagram.svg`](reports/figures/fig_use_case_diagram.svg)<br>[`specs/001-*/data-model.md`](specs/001-landing-and-auth-portal/data-model.md) | [任务包 09](reports/cycle3_task_packs/09-ch3-use-cases-xie-weixin.md) |

| **王思鉴** | **Ch4** System Design and Architecture<br>*(系统架构师)* | 9–11 页 | **4.1** 系统四层分层架构详解；**4.2** 系统上下文模型与排雷时序图；**4.3** UML 2.5 系统类图（新画规范类图）；**4.4** ADR 架构决策矩阵（≥6 行，每行必须给出被否决备选与否决代价）；**4.5** 认知排雷控制流图；**4.6** 架构对 5 类 NFR 的支撑设计 | **Fig 4.1** 四层架构拓扑图<br>**Fig 4.2** 上下文模型图<br>**Fig 4.3** UML 类图（新绘制）<br>**Fig 4.4** 诊断时序图<br>**Tab 4.1** 6 行 ADR 决策权衡表 | [`reports/figures/fig_context_model.svg`](reports/figures/fig_context_model.svg)<br>[`reports/figures/fig_seq_diagnose.svg`](reports/figures/fig_seq_diagnose.svg)<br>[`backend/app/routers/`](backend/app/routers/) | [任务包 04](reports/cycle3_task_packs/04-ch4-architecture-wang-sijian.md) |

| **江昊** | **Ch5.1–5.2** Implementation: Architecture & Contracts<br>*(后端 Lead)* | 5–6 页<br>+ 附录 D | **5.1** 技术栈选型理由（Python 3.13 + FastAPI + 零构建前端理由）、软件代码目录物理结构、入口脚本；**5.2** 8 个核心 RESTful API 接口契约说明、5 个核心领域模型字段与 CamelModel 命名同步机制；附录 D 编纂 | **Fig 5.1** 软件物理包结构图<br>**Tab 5.1** 技术栈版本清点表<br>**Tab 5.2** 8 端点 API 契约表<br>**Tab 5.3** 5 大领域模型字段表<br>**附录 D** 术语表与 OpenAPI 快照 | [`backend/app/models/`](backend/app/models/)<br>[`backend/app/routers/`](backend/app/routers/)<br>[`reports/api_frontend_mapping.md`](reports/api_frontend_mapping.md) | [任务包 05](reports/cycle3_task_packs/05-ch5-1-2-implementation-jiang-hao.md) |

| **董思钦** | **Ch5.3–5.4** Implementation: Traps & Algorithms<br>*(逻辑开发)* | 5–6 页 | **5.3** 试题陷阱工程（4 学科 12 题 36 陷阱教学法因果设计、TrapDetail 四字段设计目的）；**5.4** 认知诊断算法（**核心立论："诊断是查表匹配而非黑盒推理"**、查表 vs LLM 生成对抗对比、算法复杂度 $O(1)$ 分析） | **Fig 5.2** 陷阱因果链路三段式结构<br>**Tab 5.4** 12 题学科陷阱分布表<br>**Tab 5.5** TrapDetail 四字段解析表<br>**Tab 5.6** 查表与 LLM 胜负对比矩阵 | [`backend/app/data/seed_questions.py`](backend/app/data/seed_questions.py)<br>[`reports/audit/`](reports/audit/) 审计产物 | [任务包 06](reports/cycle3_task_packs/06-ch5-3-4-trap-diagnosis-dong-siqin.md) |

| **习羽赛** | **Ch5.5** Implementation: Graphical User Interface<br>*(UI/UX 设计)* | 4–5 页 | **5.5.1** 设计哲学（Cyber Obsidian 控制台视觉系统、色彩变量系统）；**5.5.2** 核心组件交互（深浅主题切换、推理折叠手风琴、Trap Drawer 抽屉排雷卡片、ECharts 雷达图集成、沙盒对比器）；**5.5.3** 响应式与可访问性走查 | **Fig 5.3** 排雷抽屉 Trap Drawer 截图<br>**Fig 5.4** 学生端主控制台全景截图<br>**Fig 5.5** 五维雷达图与沙盒状态机 | [`frontend/index.html`](frontend/index.html)<br>[`frontend/app.js`](frontend/app.js)<br>[`frontend/style.css`](frontend/style.css) | [任务包 03](reports/cycle3_task_packs/03-ch5-5-gui-xi-yusai.md) |

| **梁子铉** | **Ch5.6** Deployment & Reproducibility + 演示视频<br>*(DevOps & 媒体)* | 3–4 页<br>+ 视频/PPT | **5.6.1** 部署拓扑与运行要求；**5.6.2** 可复现性保障（单进程离网一键运行 ZIP、零外部构建依赖）；**5.6.3** 安全事件复盘（Neo4j / API 凭证脱敏与轮换治理）；制作 15 分钟 MP4 演讲视频（全员出镜）与答辩演示文稿 | **Fig 5.6** 离网一键部署拓扑图<br>**Tab 5.7** 部署环境依赖要求表<br>独立交付：**15 分钟录屏演讲视频**<br>独立交付：**演示 PPT（.pptx）** | [`reports/final_report/ch05_liang_zixuan/`](reports/final_report/ch05_liang_zixuan/)（初稿已就绪）<br>[`backend/run.py`](backend/run.py) | [任务包 08](reports/cycle3_task_packs/08-ch5-6-deployment-liang-zixuan.md) |

| **杨明杰** | **Ch6** Testing and Evaluation + 用户手册<br>*(测试 Lead)* | 7–8 页<br>+ 附录 C<br>+ 用户手册 | **6.1** 测试策略与测试金字塔（145 用例清点与运行证明）；**6.2** 对抗性测试（6 大异常测试组分析）；**6.3** MMLU 12 学科实测评估（诚实披露 Base vs Ours，包含 3 平 2 负的客观学术归因）；**6.4** RAGAS 框架度量；**6.5** 对照 Ch2 需求达标逐条结账；**6.6** 效度威胁；编撰 8–12 页独立 User Manual PDF | **Fig 6.1** 测试金字塔模型<br>**Fig 6.2** MMLU Δ 12 学科柱状图<br>**Tab 6.1** 9 测试文件 145 用例表<br>**Tab 6.2** 6 组对抗性测试用例表<br>**Tab 6.3** MMLU 评测全量矩阵<br>**Tab 6.5** 需求逐条验收评估表<br>**附录 C** 145 用例全量清单<br>独立交付：**8–12页 User Manual (PDF)** | [`tests/`](tests/) 测试套件<br>[`graphrag（终）/*.csv`](graphrag（终）/) 评估数据<br>MMLU 评测日志 | [任务包 07](reports/cycle3_task_packs/07-ch6-testing-yang-mingjie.md) |

| **吴宇轩** | 前置页 + **Ch7** Conclusions + 附录 A + 终审提交<br>*(组长 / PM)* | 6–7 页<br>+ 附录 A<br>+ 全篇集成 | **前置页**（Title Page、Declarations、Abstract、TOC）；**7.1** 项目成果总述（对账 5 个 SMART 目标）；**7.2** 系统学术与工程局限性（≥5 条）；**7.3** 务实的未来工作与商业化路径；**7.4** 团队反思（3 项成功 + 3 项失败与教训）；编纂附录 A 工时档案（10 人签字）；全篇 Turnitin 查重与 PDF 导出提交 | **Fig 7.1** 12 个月后续演进路线图<br>**Tab 7.1** 商业化情景假设分析表<br>**附录 A** Group Workload Profile（官方模板，10 人签名）<br>独立交付：**Technical Report 最终 PDF** | [`reports/cycle3_master_plan.md`](reports/cycle3_master_plan.md)<br>[`reports/supervisor_qa_defense_library.md`](reports/supervisor_qa_defense_library.md)<br>全组各章初稿 | 组长总集成 |



### 三道关卡







**Week A · 骨架与素材（门禁 G1）**



- [ ] 每人提交 `reports/final_report/chXX/outline.md`（≥12 行三级标题）+ 素材清单，说明用了哪些仓库文件 / 图 / 数据



- [ ] 吴宇轩：全篇图表编号表（Figure 1.1–7.1 / Table 1.1–6.4 预分配，见总纲 §2.3）



- [ ] 谢炜昕：统一模板 `reports/final_report/_template/`（Times New Roman 12pt / 1.5 倍行距 / 页边距 2.54 cm / A4 单栏）



- [ ] 全员：组内 30 分钟答辩，每人讲自己那章 3 分钟；讲不出来 → 打回重认领







**Week B · 初稿（门禁 G2）**



- [ ] 各章初稿达到目标页数 60% 以上，图表已就位，引用已标注



- [ ] 交叉审校：每位审稿人对被审章节给出 ≥5 条书面意见，落 `reports/final_report/reviews/`



- [ ] 全员：能回答 `supervisor_qa_defense_library.md` 中自己章节相关 ≥5 个问题



- [ ] 文风扫描：检索总纲 §3 禁用词清单，命中数为 0；任一段落无法被作者口述解释则退回重写







**Week C · 合稿与提交**



- [ ] 谢炜昕统稿：统一术语、图表编号、Harvard 引用、英式拼写



- [ ] 吴宇轩导出 DOCX + PDF，核对目录 / List of Figures / List of Tables / 页码为自动域



- [ ] 全篇朗读检查 + 随机抽 10 个数字核对源文件







### 交叉审校配对







| 审稿人 | 被审章节 |



| :--- | :--- |



| 谢炜昕 | Ch5（全） |



| 林泳桐 | Ch2、Ch3 |



| 张梓健 | Ch1、Ch7 |



| 王思鉴 | Ch4 自审 + Ch6 |



| 江昊 | Ch5.3–5.6 |



| 杨明杰 | Ch4.6、Ch6.5 |







### 提交前必做清单（一个都不能漏）







- [x] **已完成凭证脱敏与轮换**：`real_graph_engine.py`、`auto_builder.py`、`frontend/index.html` 的硬编码 Key / 密码已全面替换为 `os.getenv()` 环境变量动态注入与空缺占位，避免安全泄露。



- [x] **已完成根目录彻底清理与课件归位**：14 份课程 PDF 已归入 `docs/course/`，所有临时反编译/抓取碎屑已全部物理删除，经 `python -m pytest tests/ -q` 验证 145 用例零回归全绿。



- [ ] 报告 PDF 内不含任何真实 API Key / 密码 / 学号以外的隐私数据



- [ ] **正文无源码**（官方硬性禁止）；伪代码 ≤20 行；JSON 示例不算源码



- [ ] 格式合规：A4 / 四边 2.54 cm / 单栏 / 12 pt / Arial 或 Times New Roman / 1.5 倍行距



- [ ] 目录、List of Figures、List of Tables、页码为 Word 自动域，导出 PDF 后逐页检查



- [ ] 正文页数落在 **40–60 页**（不含前置页、References、附录）



- [ ] Harvard 引用与正文一一对应，无孤立引用



- [ ] **Appendix A 使用 MyAberdeen 官方模板**，10 人全部签署



- [ ] 全文检索禁用词清单，命中数为 0



- [ ] 视频（20% 权重，15 分钟，MP4 且必须出镜）脚本与 Ch1 / Ch6 / Ch7 口径一致



- [ ] PoC 软件 ZIP 含：源码 + 可运行版本 + 依赖 + **User Manual（PDF，8–12 页）**







---







## 🔬 并行周期 004 待办（画像与幻觉主张审计）







任务清单全文见 [`specs/004-persona-hallucination-audit/tasks.md`](specs/004-persona-hallucination-audit/tasks.md)。当前进度：**T001–T021 已落地**（审计脚本与产物已在 `reports/audit/`），待收尾项：







- [ ] T022 用 `contracts/audit-result.schema.json` 对 `reports/audit/verdict.json` 做全模式强校验



- [ ] T023 复跑 `python -m pytest tests/ -q`，确认 145 用例零回归



- [ ] T024 根目录零污染审查（与上方提交前清单最后一项合并执行）



- [ ] 把审计结论 V1（离线消除生成面）与改写对照表回灌 Ch1 / Ch2 / Ch6 正文







命令：







```powershell



python scripts/audit_hallucination_l1_l3.py



python scripts/audit_persona_claims.py



python scripts/audit_online_baseline.py     # 无 QWEN_API_KEY 时以退出码 0 跳过



```







---







## 🚀 Quickstart for Team Members

首次运行请按[运行环境声明](docs/environment.md)创建 Python 3.12 虚拟环境并安装依赖。随后用该环境的 Python 执行以下命令。

```sh
python backend/run.py
```

在浏览器访问 <http://127.0.0.1:8000/>。后端回归使用 `python -m pytest tests/ -q`，前端回归使用 `node --test tests/frontend_*.test.cjs`。

---

## 📜 Git 工作流（主仓库分支 + PR）







主仓库：`https://github.com/YuxuanWuCN/jc2001-group5-smart-study-assistant`（协作者权限为 **Write** 即可直接推分支）。







```powershell



# 开始每一项新工作前（这一步取代 "sync fork"）



git switch main



git pull origin main







# 从最新 main 切特性分支（命名参考：feature/<姓名拼音>-<内容>）



git switch -c feature/ch06-testing-yangmingjie







# 提交



git add -A



git commit -m "docs(ch6): outline and draft"







# 推送并开 PR



git push -u origin feature/ch06-testing-yangmingjie



```







规则：



- 直接在**主仓库**开分支，不再使用个人 fork 中转（`my-first-github` 上那两份 fork 仅作个人备份）。



- 绝不要提交凭证（`.env`、API token）或临时缓存。



- 提交前必须 `python -m pytest tests/ -q` 全绿（章程原则 III）。



- 根目录零污染（章程原则 V）：临时脚本放仓库外。




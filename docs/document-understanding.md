# 本地文档理解与知识讲解

## 已接入的流程

PDF / PPTX 上传先完成原文件保存，随后由后台任务运行本机解析器。页面轮询显示排队、识别、完成或失败，不让浏览器等待整个识别过程。解析成功后，上传页面可使用当前已配置的模型自动开始双语知识讲解；识别失败保留原资料，停止自动生成，允许手动重试。

- **MinerU 4.2.2**：默认解析器，使用本地 basic 档、CPU ONNX，包含版面、PP-OCR 和 PP-FormulaNet。PDF 强制读取原页像素，避免重新读入损坏字体映射。关闭 image_analysis，不连接 VLM 服务器。
- **Docling 2.150.1**：另一种本地结构解析器，启用全文 OCR，禁用远程服务与外部插件。实际课件抽查发现其数学增强会遗漏负号，因此它输出的独立公式始终标为需复核，不直接作为确定公式的依据。可在资料库“切换文档识别方式”中选择。
- **知识讲解**：保留标题、正文、公式、图形区域的稳定 ID 与原页坐标，按内容块边界组织上下文。知识点必须引用实际内容块；公式只能采用匹配的结构化转写或已提供的原页图。明确的课件例题引用题目和条件后，可生成 AI 解答；依赖未提供图形的题目仍暂停解答。AI 解答不等于课件参考答案或数学证明。
- **问课件**：本课程范围内的内容块 BM25，补入所属标题和相邻解释。保留页级引用及命中的内容块。当前没有部署向量模型、语义重排或独立 RAGFlow 服务。

采用 MinerU 的 OCR/公式组件，而不是再并行运行一套 PaddleOCR 服务。RAGFlow 是完整知识库应用，本项目继续使用现有账号、课程与个人数据隔离，不引入第二套账号和存储。

## 运行环境

后端仍可使用当前 Python 3.9 环境。解析器分别运行于独立的 Python 3.12 虚拟环境，避免模型依赖影响原后端。需要约数 GB 的磁盘空间；实际占用随依赖与模型版本变化。

```sh
python3.12 -m venv .local/document-runtime
.local/document-runtime/bin/python -m pip install -r requirements-documents.txt
.local/document-runtime/bin/python scripts/prepare_document_models.py

python3.12 -m venv .local/mineru-runtime
.local/mineru-runtime/bin/python -m pip install -r requirements-mineru.txt
mkdir -p .local/documents/mineru
```

在 `.local/documents/mineru/config.yaml` 保存以下配置（JSON 也是合法 YAML），使用本地 CPU ONNX，避免默认选择其他模型服务：

```json
{"model":{"source":"local","small_backend":"onnx","onnx_device":"cpu"}}
```

下载公开 MinerU 模型，可选择项目注册的 ModelScope 来源：

```sh
MINERU_HOME="$PWD/.local/documents/mineru" .local/mineru-runtime/bin/mineru-kit models download --tier basic --small-backend onnx --source modelscope
```

Docling 默认从 Hugging Face 下载。若官方站无法连接，本次开发使用 `HF_ENDPOINT=https://hf-mirror.com` 仅下载公开模型资产；不传输课程文件、用户资料或 API Key。应用运行时不使用这个镜像变量，解析子进程使用离线环境和白名单环境变量。

下载完成后必须用真实文件运行检查，成功才启用：

```sh
python3 scripts/check_document_runtime.py --engine docling --source /absolute/path/course.pdf --first-page 3 --last-page 4 --enable
python3 scripts/check_document_runtime.py --engine mineru --source /absolute/path/course.pdf --first-page 3 --last-page 4 --enable
```

最后一次启用的解析器成为默认值，可在 `.local/documents/runtime.json` 中调整 `default_engine`。检查脚本输出、权重、临时文件均在 Git 忽略的 `.local/` 内，输入临时文件为私有文件并在任务结束后清理。不把机器路径与运行配置返回前端。

## 来源与状态

`material.understanding` 保存引擎、任务 ID、状态、耗时、内容块/公式片段数量及识别疑点。`pages[].blocks[]` 保存类型、转写文字、原页归一化坐标、识别状态和稳定引用。原文件保留供鉴权后的原页、公式区域和图形预览使用。

知识点大全以模块知识卡组织教学。每个模块包含概念、双语讲解、公式、符号解释与适用条件；`points[].reading_blocks[].formula_indices` 用从零开始的索引引用同模块 `formulas[]`，将公式放在实际解释它的段落之后。后端检查索引及来源归属，原有公式证据校验仍生效；待核验公式不会因段落引用而展示为确定表达式。旧笔记缺少段落关联时，前端按来源页和内容块将公式放入最相关概念一次，不改写保存的讲解或核验记录。重新生成后采用新的模块教学结构。

同一课程生成讲解时不能重新解析；解析过程中不能生成讲解。数据库提交核对任务 ID、所有者及资料内容版本，防止旧任务覆盖新结果。删除资料后，迟到的解析结果不能重新写回。服务重启使未完成的解析进入可重试状态。

重新解析保留已经付费生成的知识笔记，课程将标明资料版本已更新；旧逐页讲解也有旧版本提示。学生点击更新知识点大全后，新的讲解才采用结构化来源。

“结构化转写”表示模型读取的原文，并非人工核验或事实正确性保证。零乱码不意味着公式零错误。来源 ID 校验也只验证引用存在，不能证明引用支持整个结论。原图提取不等于自动理解所有坐标、阴影和图中关系；发往用户配置模型的原页图仍遵守原有显式开关。

## 验证

```sh
SMARTSTUDY_DB_PATH=/tmp/smartstudy-test.sqlite3 python3 -m pytest tests/ -q
node --test tests/frontend*.test.cjs
```

测试隔离真实课程数据库和真实模型请求。实际课件比较结果保存在本机 `.local/benchmarks/document-understanding/`，不提交用户原课件。2026-11-15 的 45 页正态分布 PDF 本地 MinerU OCR 耗时 111.0 秒，返回 324 个内容块、129 个公式片段、18 个图形区域，输出中无 U+FFFD。公式片段包括内嵌符号，不能当成独立知识点数量；这些结果不代表所有公式均已核验，也不包含后续云端讲解耗时。

## 上游与许可

- Docling：<https://github.com/docling-project/docling>
- MinerU：<https://github.com/opendatalab/MinerU>
- PaddleOCR：<https://github.com/PaddlePaddle/PaddleOCR>
- RAGFlow：<https://github.com/infiniflow/ragflow>

代码通过已固定版本的 Python 包调用上游，不复制其仓库到本项目。正式分发或商用前核对选定版本、模型权重及依赖的许可证；本项目不对上游许可证作重新授权。

## 课程教学组件（pipeline 7）

正式安装 `@openmaic/generation@0.3.32`，版本与传递依赖锁在
`integrations/openmaic/pnpm-lock.yaml`。安装步骤见该目录的 README。
Node worker 实际调用 `generateSceneOutlinesFromRequirements`，运行上游模板组装、
JSON 解析和大纲后处理。Python 接管模型回调，使用学生已保存的接口配置，并去掉重复传输的资料目录；不向
JavaScript 传递 API Key，不增加云端中间服务。缺少组件时明确暂停，不退化为
仅使用提示词的生成模式。

DeepTutor 的 `_topological_sort` 以保留许可的代码接入，按模块前置关系稳定排序；
本地严格检查循环、未知引用、重复模块，以及每个可用资料片段恰好分配一次。
这是其图排序工具，并非完整 BookEngine。最终中英文精讲仍由本项目的来源约束
生成与复核流程负责，不使用 OpenMAIC 的演示文稿布局或交互脚本输出。

1. 构造所有可用片段的目录：标题、稳定引用、明确标为摘要的前 600 字。
2. 上游生成大纲，扩展字段包含双语目标、概念、资料索引、前置模块。
3. 图排序后核对完整覆盖；按照模块重新分组**完整原文片段**，提交精讲和复核。
4. 每段讲解关联概念、公式、图解和原页。例题集中在练习区。
5. 阅读器左侧选择模块，右侧逐章展示；支持先修与前后章跳转、全课程搜索，
   以及中文、英文、中英对照。旧版无大纲笔记仍可正常阅读。

每个规划窗口最多 32 个片段，超过上游 50,000 字输入范围时拒绝截断发送。
长资料按窗口规划；前窗口标题仅作为导航上下文，显式前置关系限于窗口内部。
因此它不是经过事实核验的全课程知识图谱。模块边界可能改变后续整理批次数量。

规划缓存包含组件身份；同一轮续作保留规划及付费草稿。旧笔记保留，可通过
“按知识模块重新生成”显式重建。旧版完成或部分生成记录不会被启动时静默改写。
仅刷新或切换模块不调用模型。资料或识别文字变化继续遵守原有缓存失效规则。

验证运行真实 npm 包和真实本地桥接，仅将外部模型响应替换为可重复测试数据；
检查引用、排序、覆盖、重试、取消回收、密钥隔离、公式显示和页面导航。
这些测试证明接入与数据流可用，不等于证明学生当前云端模型的讲解质量或 OCR
正确率。页面预览使用独立测试课程，不修改真实课程或消耗学生 API 额度。

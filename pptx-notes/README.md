# PPTX 课件转结构化笔记

当前交付覆盖第一阶段的步骤 1–3。独立应用使用 FastAPI、PostgreSQL 16、pgvector 和 Redis/RQ。打开上传页可查看逐页抽取结果和失败页。阶段由代码调度，模型仅返回当前分块的结构化抽取结果。

## 启动

在本目录执行以下命令。macOS 上 Docker Desktop 如果只安装了用户级命令，可执行 `export PATH="$HOME/.docker/bin:$PATH"`。

```sh
cp .env.example .env
# 在 .env 中配置抽取端点、模型、密钥
make up
make migrate
```

访问 `http://127.0.0.1:8010/` 上传 .pptx 文件，也可以运行 `make ingest FILE=/path/to/slides.pptx`。应用启动时会自动运行可重复执行的迁移。迁移文件在 `migrations/001_initial.sql`。PostgreSQL 和 Redis 持久卷由 Compose 管理，原始文件和逐页产物保存在本目录的 `storage/`。用 `make down` 停止服务并保留数据。

如果 Docker Hub 连接超时，可通过 `NOTES_PYTHON_IMAGE`、`NOTES_REDIS_IMAGE`、`NOTES_POSTGRES_IMAGE` 指向可访问的相同镜像。可通过 `NOTES_PIP_INDEX_URL` 指定依赖包镜像。端口可通过 `NOTES_PORT` 调整。已有数据库的密码由持久卷中的数据库管理，Compose 的 `POSTGRES_PASSWORD` 用于初次初始化。自定义密码时使用 URL 安全字符。

构建阶段会下载并校验 tiktoken 词表。离线构建时，可将事先下载的词表放到被 Git 忽略的 `.build-tokenizers/`。文件名使用原下载地址的 SHA-1，与 tiktoken 本地缓存一致。

## 抽取设置

| 环境变量 | 用途 |
|---|---|
| `EXTRACT_API_URL` | 完整的 OpenAI 兼容 `/v1/chat/completions` 地址，端点须支持 JSON mode |
| `EXTRACT_API_KEY`、`EXTRACT_MODEL` | 抽取端点的服务端凭据和模型名 |
| `EXTRACT_MODEL_REVISION` | 同一模型名称升级时手动更新，以隔离不同模型版本的结果 |
| `EXTRACT_CONCURRENCY`、`EXTRACT_RETRIES` | 默认 5 个页面并行，契约失败最多修复 2 次 |
| `CHUNK_TOKENS`、`TOKEN_ENCODING` | 默认 1200 token，支持预装的 `cl100k_base` 和 `o200k_base` |
| `MODEL_TIMEOUT_SECONDS`、`MODEL_MAX_OUTPUT_TOKENS` | 单次模型请求的时间和输出限制 |
| `NOISE_PATTERNS` | JSON 正则字符串数组，按整行匹配，可配置模板特有页眉或页脚 |
| `MAX_UPLOAD_MB`、`MAX_UNPACKED_MB`、`MAX_SLIDES` | 文件大小、展开大小和页数限制 |
| `JOB_TIMEOUT_SECONDS` | 任务最长运行时间 |

改用其他端点时，编辑 `EXTRACT_API_URL`、`EXTRACT_MODEL` 和 `EXTRACT_API_KEY`，再运行 `make up` 使容器使用新配置。新流程版本会识别已配置的抽取模型。密钥通过服务端环境变量加载，前端和数据库均不保留密钥。

## 验证和重跑

- `make test` 运行单元测试。 `make integration` 在临时 Compose 项目里使用真实 PostgreSQL/Redis、RQ 和本地模拟模型，验证去重、重试和幂等。
- `GET /api/jobs/{job_id}` 查看状态，`GET /api/jobs/{job_id}/events` 获取进度，`GET /api/jobs/{job_id}/metrics` 查看各阶段耗时、模型请求、首次通过数、token 与缓存命中数。
- `GET /api/documents/{document_id}/points` 返回每页状态和抽出的知识点。
- `POST /api/jobs/{job_id}/retry?stage=extract` 只重跑失败或未完成的页。解析或判重失败时，将参数换成状态接口报告的失败阶段。任务页也提供重跑按钮。
- 用 `docker compose logs worker` 对照同一个 `trace_id`，确认 `extract_chunk` 的 `outcome`、页码、耗时、首次通过率的分子分母及模型请求数。

重复上传相同字节时直接返回已有任务，完成解析后同时返回原文档 ID。同一流程版本内，字节不同但文字相同的课件通过文字指纹复用。改动非文字图片时仍可复用文字结果。纯图片页保留图片 key，缺少可抽取文本时跳过。修改两页文字只对未命中的分块调用模型。页面发生插入时，结果会按新页码重新关联。

500 ms 的重复上传目标以同一文件为准。30 页端到端耗时与首次校验通过率应使用配置的真实模型及冷缓存测量，模拟端点测试主要验证流程和请求数量。当前页面展示逐页知识点，章节标题、模板成稿和 Markdown 笔记接口属于确认后的步骤 4–7。

## TODO

- 余下第一阶段。按标题前缀规则切章、由成稿模型生成固定模板笔记、笔记阅读区及 Markdown 接口。
- 第二阶段。图片页分两步转写和理解，固化 `vision_caption`，用向量聚类替代规则切章，跨页去重合并，由代码计算重点。
- 第三阶段。MinIO、三层缓存、跨阶段的增量调度、五份课件评测和备份策略。源文件永久保留，向量索引从数据重建。

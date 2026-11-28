# 智学罗盘运行环境声明

主项目由 FastAPI 在本机同一端口提供网页和接口。基础功能使用静态 HTML、CSS 和 JavaScript，学习数据存入 Python 自带的 SQLite。浏览器直接访问本地服务即可使用。

## 主项目启动

使用 **Python 3.12** 创建独立的虚拟环境。安装依赖时需要访问 Python 包源，安装完成后可以在本机使用账号、课程管理、基础课件阅读、手写大纲和预设概念卡。

在仓库根目录执行。macOS / Linux 使用以下命令。

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python backend/run.py
```

Windows PowerShell 使用以下命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe backend/run.py
```

在浏览器打开 <http://127.0.0.1:8000/>。<http://127.0.0.1:8000/api/health> 返回 `"status": "ok"` 表示主服务已启动。

## 按功能安装依赖

| 功能 | 运行条件 |
| --- | --- |
| 主网站、账号、课程与预设概念卡 | Python 和 [主依赖清单](../requirements.txt)。SQLite 随 Python 提供，前端由 FastAPI 直接托管。 |
| 生成学习导图和自动补译 | 启动本机 Ollama 服务（`127.0.0.1:11434`），再运行 `ollama pull qwen3:8b` 下载默认模型。使用已安装的其他模型时，设置 `SMARTSTUDY_OUTLINE_MODEL`。 |
| PDF 和 PPTX 原页预览 | PDF 通过 Python 依赖 `pypdfium2` 渲染。PPTX 原页还需要 LibreOffice 的 `soffice`。可用 `SMARTSTUDY_SOFFICE` 指定其路径。 |
| OCR、公式和版面识别 | MinerU 或 Docling，分别使用独立的 Python 3.12 环境与本机模型文件。见[本地文档理解说明](document-understanding.md)。 |
| 生成课程图文笔记 | Node.js 22 或以上、pnpm 11.25.0、OpenMAIC 桥接和有效的模型接口配置。见[桥接安装说明](../integrations/openmaic/README.md)。 |
| 生成本页解读 | 通过网页中的 API 设置填写模型服务地址、模型和密钥。 |
| 运行前端回归测试 | Node.js 18 或以上，可在仓库根目录运行 `node --test tests/frontend_*.test.cjs`。 |
| 运行独立的 PPTX 结构化笔记服务 | 在 `pptx-notes/` 使用支持 Compose 的 Docker、Make 和已配置的抽取模型。容器使用 Python 3.11、PostgreSQL 16（pgvector）和 Redis/RQ，默认入口为 `http://127.0.0.1:8010/`。见[子项目启动说明](../pptx-notes/README.md)。 |

## 配置与本地数据

| 配置 | 默认值和用途 |
| --- | --- |
| `HOST` / `PORT` | `127.0.0.1` / `8000`，用于主项目的本机监听。 |
| `SMARTSTUDY_DB_PATH` | `.local/workspace.sqlite3`（以仓库根目录为基准），存放账号、课程、笔记、学习记录及 PDF / PPTX 原文件。换运行目录时可用绝对路径指向已有数据库。 |
| `SMARTSTUDY_OUTLINE_MODEL` | `qwen3:8b`，用于本地学习导图生成和翻译。 |
| `SMARTSTUDY_SOFFICE` / `SMARTSTUDY_NODE` | 可选，分别指定 LibreOffice 和 Node.js 的可执行文件路径。 |
| `QWEN_API_KEY` 或 `DASHSCOPE_API_KEY` | 可选，用于后端的 DashScope 实时诊断。按需参考 [.env.example](../.env.example) 配置根目录的 `.env`，省略不用的占位值。 |

账号与课程数据随 SQLite 文件保留，GitHub 用于同步代码。主服务当前限制本机访问。团队共享测试与生产环境的规划见[学习数据与部署说明](learning-data-workflow.md)。

## 复查

主服务启动后可检查首页和健康接口。要验证数据库写入与读取，可运行 `python -m pytest tests/test_workspace.py tests/test_public_profiles.py -q`，其中的 `python` 指虚拟环境中的解释器。

2026 年 11 月 28 日在 macOS 15.6.1（Apple 芯片）上使用全新的 Python 3.12.14 虚拟环境安装主依赖并启动服务，首页和健康接口均返回 HTTP 200，课程和公开档案相关的 73 项测试通过。

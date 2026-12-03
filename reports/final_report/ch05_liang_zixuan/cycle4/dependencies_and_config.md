# Dependencies and Configuration Notes — Cycle 4

**Owner:** Zixuan Liang (50106037) · **Date:** 23 November 2026

## 1. Runtime vs. optional dependencies (`requirements.txt`)

| Group | Packages in `requirements.txt` | Required for Cycle 4 PoC? | Notes |
| :--- | :--- | :-: | :--- |
| **Core API & server** | `fastapi>=0.110.0`, `uvicorn[standard]>=0.28.0`, `pydantic>=2.6.0`, `httpx>=0.27.0`, `python-dotenv>=1.0.0` | **Yes** | Required to boot `backend.app.main:app`, run `validate_question_pack.py`, and run `pytest`. |
| **Testing** | `pytest>=8.0.0` | **Yes** | Executes all automated unit, integration, parser, GraphRAG, and flow checks. |
| **Legacy offline graph scripts** | `neo4j>=5.18.0`, `requests>=2.31.0`, `streamlit>=1.32.0`, `streamlit-agraph>=0.0.45` | Optional | Only needed for legacy scripts under `graphrag（终）/`. Not imported by `backend/app` or `scripts/run_graphrag_prototype.py`. |
| **Document tooling** | `python-docx>=1.1.0`, `pypdf>=4.1.0` | Optional | Used only for report inspection/conversion scripts. |

## 2. Environment variables (`.env.example`)

No `.env` file is required for offline execution, testing, or grading. Optional variables are read via `os.getenv(...)` in `backend/app/config.py`:

| Variable | Default | Purpose | Security rule |
| :--- | :--- | :--- | :--- |
| `QWEN_API_KEY` | unset (`""`) | Enables optional DashScope Socratic phrasing in `DiagnosticService` and live probes in `/api/health/llm`. | Never commit to Git; `/api/health/llm` masks configured keys (`tests/test_llm_health.py`). |
| `QWEN_MODEL` | `qwen-turbo` | Target DashScope model name when `QWEN_API_KEY` is configured. | Non-secret configuration. |
| `DASHSCOPE_URL` | DashScope text-generation URL | Endpoint for optional Socratic wording and health probe. | Non-secret configuration. |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` | unset | Used only by optional legacy scripts in `graphrag（终）/`. | Must remain outside Git; never required by runtime API. |

## 3. Known packaging constraints

- **Zero binary archives in Git**: `.gitignore` blocks `*.zip` so pre-remediation snapshots cannot re-enter history.
- **No Node.js build step**: Neither `package.json` nor `node_modules` is required (`AD-2`).
- **Python version warning**: Pydantic v2 emits deprecation warnings on `Field(..., example=...)` in `backend/app/models/auth.py` (16 warnings during `pytest`); these do not fail requests or tests but represent a third-party framework evolution risk (Lecture 15) that should be migrated to `json_schema_extra` in a later maintenance sprint.

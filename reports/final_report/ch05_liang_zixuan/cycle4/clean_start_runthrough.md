# Clean-Start Run-Through — Cycle 4 Prototype

**Owner:** Zixuan Liang (50106037) · **Verified on:** 23 November 2026 (`Windows-11-10.0.26200-SP0`, Python `3.13.14`)  
**Raw evidence:** [`evidence/clean_start_report.json`](evidence/clean_start_report.json)

## 1. Environment verified

- **Python**: `3.13.14` (compatible with Python `3.10+`)
- **Core packages observed**: `fastapi 0.142.4`, `uvicorn 0.54.0`, `pydantic 2.13.5`, `httpx 0.28.1`, `pytest 9.1.1`
- **External services running**: None (no `.env` file, no `QWEN_API_KEY`, no Neo4j instance, no Node.js toolchain)

## 2. Step-by-step verification summary

| Step | Check executed | Observed result |
| :-: | :--- | :--- |
| 1 | `GET /` (static SPA mount) | HTTP `200` (`350.07 ms` cold TestClient mount) |
| 2 | `GET /api/health` | HTTP `200` (`17.26 ms`) |
| 3 | `GET /api/health/llm` (no API key) | HTTP `200` (`3.99 ms`, `ok: false`, `kind: "no_key"`) |
| 4 | `GET /api/quiz`, `?subject=law`, `?subject=unknown_dept` | HTTP `200` (`17` questions total; `3` in `law`; `[]` for unknown subject) |
| 5 | `POST /api/diagnose` (`law_1`, `A`) | HTTP `200` (`4.84 ms`, `fallback_mode: true`, `radar_dimension: "trapDefense"`) |
| 6 | `GET /api/reports/summary`, `/trend`, `/api/auth/demo-users` | HTTP `200` across all three routes |
| 7 | `scripts/validate_question_pack.py ... valid_pack.json --diagnose law_1:A` | Exit `0` (`verdict: OK`, `2 accepted`, `0 error(s), 0 warning(s)`) |
| 8 | `scripts/validate_question_pack.py ... invalid_pack.json` | Exit `1` (`verdict: REJECTED`, `12 error(s), 1 warning(s)`) |
| 9 | `scripts/run_graphrag_prototype.py --demo --json` | Exit `0` (`17` questions, `85` nodes, `68` edges, MMLU `7W/3T/2L`) |
| 10 | Hygiene check (`*.zip` and `.env` presence) | `0` `.zip` archives in tree; `0` `.env` files at root; flagged `main_spa_has_external_cdn_echarts_gap: true` |

## 3. Release package structure (text specification — no binary `.zip` in Git)

Following security remediation commit `e9ae9b0`, binary `.zip` archives (`jc2001-group5-poc.zip`, `graphrag(终).zip`) are permanently excluded via `.gitignore` (`*.zip`). When creating a submission bundle outside Git, include:

- `backend/` (FastAPI routers, services, models, `seed_questions.py`)
- `frontend/` (static HTML/CSS/JS; note ECharts CDN gap below)
- `scripts/` (`validate_question_pack.py`, `run_graphrag_prototype.py`, `audit_*.py`)
- `tests/` (full `pytest` regression suite)
- `graphrag（终）/final_systematic_report.csv` and bounded CSVs (no `.env` or keys)
- `requirements.txt`, `.env.example`, `README.md`, and Cycle 4 report folders under `reports/final_report/`

## 4. Configuration Management & Release Reproducibility Basis (Lecture 14)

Following **Lecture 14 (Configuration Management — System Building, Release Components & Release Reproduction)**:

- **Baseline & release tracking**: All runs anchor to Git mainline `master` commit `5687727e903311a081896208e800e1d0f6c322cf` plus tracked Cycle 4 additions, with exact interpreter (`Python 3.13.14`), OS (`Windows-11-10.0.26200-SP0`), and package versions (`fastapi 0.142.4`, `uvicorn 0.54.0`, `pydantic 2.13.5`, `httpx 0.28.1`, `pytest 9.1.1`) recorded automatically in `evidence/clean_start_report.json`.
- **Reproducible release components**: Separates source code, zero-secret `.env.example`, documentation, and `requirements.txt` while keeping built `.zip` binaries out of version control (`*.zip` in `.gitignore`) so every release can be rebuilt deterministically from the mainline.

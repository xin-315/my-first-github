# Understanding Checkpoint Notes — Packaging & Reproducibility

**Owner:** Zixuan Liang (50106037) · **Status:** `NEEDS REVIEW` (owner must explain and demonstrate live in English before changing to `UNDERSTOOD`)

## 1. What problem does this work address?
Examiners need to run the Cycle 4 prototype from a clean checkout with no `.env` file, no cloud credentials, and no binary `.zip` files committed to Git. This work verifies the exact startup path, separates required from optional dependencies, and documents every fallback mode and remaining offline limitation.

## 2. How does the clean-start verification work?
`verify_clean_start.py` imports core packages, exercises all key FastAPI endpoints in-process via `TestClient` (static root, health, LLM health without a key, quiz filtering, diagnosis fallback, reports, demo users), runs the Cycle 4 parser and GraphRAG CLIs with `QWEN_API_KEY` stripped from the subprocess environment, checks for `.zip`/`.env` hygiene, and writes structured evidence to `evidence/clean_start_report.json`.

## 3. Why a Python verification script rather than a shell-only README?
Written commands drift silently when routes or filenames change. A runnable script executes the exact startup contract on any OS (Windows/macOS/Linux) and fails with a non-zero exit code if a route, CLI exit code, or `.zip` hygiene rule breaks.

## 4. What does it demonstrate and not demonstrate?
It demonstrates that all backend routes, the parser CLI, and the GraphRAG prototype execute cleanly offline without credentials and that no `.zip` or `.env` file is present in the checkout. It does **not** demonstrate installing dependencies from scratch inside an isolated fresh virtual environment with no cached wheels, nor does it fix the ECharts CDN script still referenced in `frontend/index.html`.

## 5. One limitation or open issue
`frontend/index.html` line 45 still loads ECharts from `fastly.jsdelivr.net`, which breaks radar rendering on an uncached air-gapped browser until a local vendor copy is bundled.

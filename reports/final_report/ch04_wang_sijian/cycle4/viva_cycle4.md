# Understanding Checkpoint Notes — Architecture & Data-Flow Review

**Owner:** Sijian Wang (50106045) · **Status:** `NEEDS REVIEW` (owner must explain and demonstrate live in English before changing to `UNDERSTOOD`)

## 1. What problem does this review address?
Earlier Cycle 3 diagrams contained stale components (`POST /api/answer`, `server.py`, `questions.json`, `12 items / 36 traps`) and did not reflect Cycle 4 additions (`question_parser.py`, `DiagnosticService(quiz_repo=...)`, `graphrag_prototype.py`, and `GET /api/health/llm`). Cycle 4 requires diagrams to reflect implemented behaviour only.

## 2. How does the implemented architecture work?
The runtime remains a single-process FastAPI monolith (`backend/app/main.py`) exposing 9 REST endpoints backed by `SEED_QUESTIONS` (17 questions, 9 subjects, 51 traps, 932 lines). Cycle 4 adds two offline-verifiable CLI/service slices: `question_parser.py` validates JSON authoring packs and injects parsed questions into `DiagnosticService(quiz_repo=...)`, while `graphrag_prototype.py` traverses the 85-node / 68-edge local graph in memory without touching the live `/api/diagnose` route.

## 3. Why keep the new Cycle 4 slices decoupled from live HTTP routes?
Adding an unauthenticated `POST /api/quiz/upload` endpoint or live Neo4j queries into `/api/diagnose` would introduce security exposure (`AD-6`, `AD-7`) and runtime network/noise failures (`High School Physics -1.32 pp`). Keeping them as tested service/CLI paths honours Working Rule 2 (small, reviewable, verifiable changes).

## 4. What does this walkthrough demonstrate and not demonstrate?
It demonstrates 1:1 traceability from every box and arrow in `cycle4/diagrams/` to checked-in files and symbols, and flags remaining debts (`GET /api/quiz` answer exposure, static report baselines, `frontend/index.html` CDN ECharts tag, `stat_1` vs. `prob_stat_1`). It does not claim that those architectural debts have been fixed in production code.

## 5. One unresolved architectural question
When moving from Cycle 4 PoC to a persistent multi-user release, should validated Question Packs be persisted in local SQLite behind an authenticated authoring route, or compiled into a read-only release bundle?

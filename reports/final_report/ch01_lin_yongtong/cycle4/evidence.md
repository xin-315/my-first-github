# Cycle 4 Verification Evidence

- **Date:** 30 November 2026
- **Baseline:** `master` at `5687727e903311a081896208e800e1d0f6c322cf`
- **Environment:** Python 3.12.14, FastAPI 0.141.1, pytest 9.2.0 and Chromium 158.0.8127.0 on Linux. The local app ran without an LLM API key. Browser checks used a fresh English profile at a 1440 × 900 viewport. For the main cases, the browser was supplied with the unmodified ECharts 5.5.1 script at its configured URL. The clean offline case instead blocked all external assets.

## Browser and API observations

| Check | Reproduction and observed result |
|---|---|
| Open and submit | Run `python backend/run.py` from the repository root and open `http://127.0.0.1:8000/` using the default port. Set English, select **Enter Study Workspace**, open the practice view and select Law. The question about discovering fraud showed four options and an item counter. |
| Loading | Hold the `POST /api/diagnose` response using browser request interception after selecting A. The drawer reported that the answer was being analysed and all four option cards were disabled. Release the actual response to continue. |
| Wrong answer | Select A on `law_1`. The real local API returned HTTP 200 with `trap_law_1`, a false correctness flag and a true fallback flag. A was marked wrong and B correct. The drawer displayed a misconception heading, prerequisite and explanation. In the English session, their contents were in Chinese. |
| Next item | Select **NEXT ITEM** after the wrong-answer result. The stem changed to Operations Research, the old drawer closed and the four new options were selectable. The counter for the English Law item was 1 / 1. |
| Correct answer | Select Law again and choose B. The real API returned HTTP 200 and a true correctness flag. B was highlighted without a wrong marker. The English success heading was followed by a Chinese explanation. Operations Research `or_1:B` showed the same correct state and mixed-language result. |
| Failed diagnosis | In an already-open Law quiz, intercept `POST /api/diagnose` and return HTTP 503, then choose A. The browser replaced loading with English local feedback and marked A wrong and B correct. The fallback badge was present in the DOM and hidden by CSS. **NEXT ITEM** remained visible and advanced the quiz while clearing the drawer. |
| Bank with no items | Open `/api/quiz?subject=empty-review-case` on the local server. It returned HTTP 200 and `[]`. While using the student quiz, the browser sent no requests to `/api/quiz`. The empty response could be verified at API level. |
| Clean offline startup | In a new browser context with external origins blocked and the loopback server reachable, load the homepage and try **Enter Study Workspace**. The console reported `echarts is not defined`. The workspace did not open and no options were rendered. |
| Demo activity count | The English counter displayed “18 Items Practiced Today” on entry and after navigating. `frontend/app.js` constructs the label with a literal 18 in `loadQuestion()`. |

## Command-line verification

Run from the repository root with the project dependencies installed:

```sh
python -m pytest tests/ -q --disable-warnings
python scripts/validate_question_pack.py reports/final_report/ch05_dong_siqin/cycle4/samples/valid_pack.json --diagnose law_1:A
python scripts/validate_question_pack.py reports/final_report/ch05_dong_siqin/cycle4/samples/invalid_pack.json
```

- Full suite: **232 passed, 18 warnings**, exit 0. This is the automated suite for the checked commit.
- Valid pack: **2 accepted**, 0 errors and 0 warnings, exit 0. Diagnosis of `law_1:A` returned incorrect, correct key B, a prerequisite, `trapDefense` and fallback mode. The authored fallback explanation included an unsupported student-prevalence statement.
- Invalid pack: **0 accepted**, 12 errors and 1 warning, exit 1. The errors included an unknown subject and a distractor whose trap record was missing.
- Seed-bank inspection via `quiz_service.get_questions()`: **17 items, 9 subjects and 51 trap records**, including the 12 items and 36 traps across the four original subjects.

The checks cover a local technical walkthrough, one simulated HTTP failure and one external-asset failure. They provide no timing benchmark or finding about how real students learn. The evidence reflects the stated `master` commit.

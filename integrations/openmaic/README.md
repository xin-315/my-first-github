# OpenMAIC teaching bridge

Requires Node.js 22+ and pnpm 11.25.0. Install the pinned dependency tree:

```sh
cd integrations/openmaic
pnpm install --frozen-lockfile --ignore-scripts
pnpm check
```

Python locates Node on PATH or the Codex bundled runtime. Optionally set
`SMARTSTUDY_NODE` to an absolute Node executable path. No second HTTP service
is required. Restart the Python backend after updating the bridge.

`worker.mjs` really imports `@openmaic/generation@0.3.32` and executes
`generateSceneOutlinesFromRequirements`. Upstream prompt assembly, JSON parsing
and outline enrichment run locally. The injected AI callback sends generated
prompts over JSON-lines to Python; the student's existing provider generates
`OpenMAICCurriculum` (the bridge transmits the source inventory once in the
provider sources field instead of duplicating it in the rendered prompt). Extended outline fields carry bilingual goals, concepts,
source indexes and prerequisite IDs through upstream processing. Python runs
the licensed DeepTutor dependency-order utility, validates complete source
coverage and builds full-text teaching batches for the existing drafting/review
pipeline. The package does not generate our final explanatory prose or UI.

Workers receive only a minimal environment and source/prompt JSON. They receive
no model credentials or URLs. The only model HTTP request happens in the existing
Python provider adapter. Node's fetch is disabled. The bridge never executes
generated scripts, HTML or media requests. Workers have bounded input, output
and time limits and are terminated/reaped on success, failure or cancellation.
This is a subprocess boundary, not an OS security sandbox.

No silent prompt-only fallback: missing Node/dependencies produces a recoverable
error before model spending. Planning-window checkpoints include the engine
identity; older paid drafts remain readable/resumable and can be explicitly
regenerated with the new engine. No private key is persisted with the plan.

Licenses and pinned upstream source references: `third_party/teaching/NOTICE.md`.

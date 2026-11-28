# Teaching runtime integration and adaptations

The project runs the published `@openmaic/generation@0.3.32` package via
`integrations/openmaic/worker.mjs` and a licensed extracted DeepTutor graph
ordering function in `backend/app/services/deeptutor_order.py`. It also retains
adapted instructional prompts. It does not install either complete upstream app,
DeepTutor's full BookEngine, or OpenMAIC's slide/interactive scene generator.
Final grounded explanations and evidence review use our local Python pipeline.

The published package and all transitive versions/integrities are pinned in
`integrations/openmaic/pnpm-lock.yaml`; install scripts are disabled. The package
ships its own MIT LICENSE, additionally retained here for attribution.

## DeepTutor

- Repository: https://github.com/HKUDS/DeepTutor
- Revision: `4c1e000d8563c5ac3b231baaaf149dc4dc4d2406`
- Upstream files: `deeptutor/book/prompts/en/spine_synthesizer.yaml`,
  `deeptutor/book/prompts/en/page_planner.yaml`
- License: Apache-2.0, retained in `DeepTutor-LICENSE`.
- Additional code: `_topological_sort` from
  `deeptutor/book/agents/spine_synthesizer.py`; function body retained unchanged,
  standalone imports/deferred annotations added. Local adapters supply one
  concept node per module and reject unknown references/cycles after ordering.
- Prompt changes: selected chapter coverage, dependency ordering and block transition
  instructions; replaced upstream book/scene contracts with bilingual curriculum,
  exact fragment references, existing knowledge cards and evidence gates. Removed
  autonomous revision loops, animations and executable interactive blocks.

## OpenMAIC

- Repository: https://github.com/THU-MAIC/OpenMAIC
- Revision: `b133169d93f2471c52676bb281fd1790a203d571`
- Runtime: npm `@openmaic/generation@0.3.32`, installed and executed locally.
  Calls `generateSceneOutlinesFromRequirements` with a provider-injected AI
  callback. The Python bridge supplies a source-bound bilingual outline schema;
  upstream parsing and enrichment execute before local validation. No upstream
  hosted service, account, media generation or direct API-key access is used.
- Reference source file:
  `packages/@openmaic/generation/templates/requirements-to-outlines/system.md`
- Copyright (c) 2026 THU-MAIC
- License: MIT, retained in `OpenMAIC-LICENSE`.
- Changes: selected clear teaching purpose, logical progression and beginner
  scaffolding instructions; adapted to source-bound bilingual knowledge modules.
  Removed multimedia generation, time defaults and assumptions about missing facts.

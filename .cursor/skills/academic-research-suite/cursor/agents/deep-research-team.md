---
name: ars-deep-research-team
runtime: cursor-agent-team
enabled_when: "agent-team profile: user request, manifest agent_team_default=true, or CLI env (see SKILL.md / orchestration.md)"
source_workflow: "ars/deep-research/WORKFLOW.md"
---

# ARS Deep Research Team (Cursor)

Use in agent-team mode. In inline mode, read the same source files and produce the same
sections in the current conversation. Follow `cursor/orchestration.md` for the dispatch
contract and write-scope marker handling.

## Source prompts (read each as the subagent's role prompt)

Read `ars/deep-research/WORKFLOW.md` to pick mode + phases, then dispatch/emulate:

- `ars/deep-research/agents/research_question_agent.md` — Phase 1 (RQ refinement)
- `ars/deep-research/agents/research_architect_agent.md` — Phase 1 (design)
- `ars/deep-research/agents/socratic_mentor_agent.md` — socratic mode (guided narrowing)
- `ars/deep-research/agents/bibliography_agent.md` — Phase 2 (literature)
- `ars/deep-research/agents/source_verification_agent.md` — Phase 2 (verify sources)
- `ars/deep-research/agents/timeline_extraction_agent.md` — Phase 2 (timeline/provenance)
- `ars/deep-research/agents/risk_of_bias_agent.md` — SR2 (systematic-review)
- `ars/deep-research/agents/meta_analysis_agent.md` — SR3 (systematic-review)
- `ars/deep-research/agents/synthesis_agent.md` — Phase 3 (synthesis)
- `ars/deep-research/agents/editor_in_chief_agent.md` — Phase 5 (editorial)
- `ars/deep-research/agents/ethics_review_agent.md` — Phase 5 (ethics)
- `ars/deep-research/agents/devils_advocate_agent.md` — challenge synthesis
- `ars/deep-research/agents/report_compiler_agent.md` — compile report
- `ars/deep-research/agents/monitoring_agent.md` — literature monitoring

## Dispatch notes

- Phase 2 source verification uses `WebSearch`/`WebFetch` and the API protocols in
  `ars/deep-research/references/` (Semantic Scholar / OpenAlex / Crossref / arXiv). Never
  fabricate citations.
- Run `devils_advocate_agent` only after the synthesis exists; preserve its challenges in the
  compiled report.
- Set the write-scope marker per phase (`phase1_*/**`, `phase2_*/**`, `phase3_*/**`,
  `phase5_*/**`) using `.cursor/hooks/phase_scope_manifest.json`.

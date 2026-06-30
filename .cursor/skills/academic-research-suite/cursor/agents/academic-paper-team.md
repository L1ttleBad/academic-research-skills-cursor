---
name: ars-academic-paper-team
runtime: cursor-agent-team
enabled_when: "agent-team profile: user request, manifest agent_team_default=true, or CLI env (see SKILL.md / orchestration.md)"
source_workflow: "ars/academic-paper/WORKFLOW.md"
---

# ARS Academic Paper Team (Cursor)

Use in agent-team mode. In inline mode, read the same source files and produce the same phase
outputs in the current conversation. Follow `cursor/orchestration.md`.

## Phase order + source prompts

1. `ars/academic-paper/agents/intake_agent.md` — Phase 0: config interview (Paper Configuration Record)
2. `ars/academic-paper/agents/socratic_mentor_agent.md` — plan mode (if RQ not settled)
3. `ars/academic-paper/agents/literature_strategist_agent.md` — Phase 1: literature (`phase1_*/**`)
4. `ars/academic-paper/agents/structure_architect_agent.md` — Phase 2: outline (`phase2_*/**`)
5. `ars/academic-paper/agents/argument_builder_agent.md` — Phase 3: argument blueprint
6. `ars/academic-paper/agents/draft_writer_agent.md` — Phase 4 draft / Phase 6 revision (`phase4_*/**`, `phase6_*/**`)
7. `ars/academic-paper/agents/citation_compliance_agent.md` — Phase 5a (`phase5_*/**`)  ┐ parallel
8. `ars/academic-paper/agents/abstract_bilingual_agent.md` — Phase 5b (`phase5_*/**`)    ┘
9. `ars/academic-paper/agents/peer_reviewer_agent.md` — Phase 6: internal review (`phase6_*/**`)
10. `ars/academic-paper/agents/formatter_agent.md` — Phase 7: format (`phase7_*/**`)
- `ars/academic-paper/agents/visualization_agent.md` — figures/tables, as needed
- `ars/academic-paper/agents/revision_coach_agent.md` — revision-coach mode

## Dispatch notes

- Apply the **Paper Topic Scoping Override** (SKILL.md) before drafting: a vague topic routes
  to `deep-research` socratic mode first.
- Phases 5a and 5b are independent → dispatch in parallel.
- Set the write-scope marker per phase from `.cursor/hooks/phase_scope_manifest.json`. The
  `draft_writer_agent` is dual-phase (4 drafting | 6 revision) — use the union when its role
  for the invocation is ambiguous.
- Output formats: Markdown by default; DOCX via Pandoc, PDF via tectonic (see
  `ars/docs/SETUP.md`) — fall back to Markdown + conversion instructions when unavailable.

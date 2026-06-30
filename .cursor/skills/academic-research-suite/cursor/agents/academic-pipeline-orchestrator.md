---
name: ars-academic-pipeline-orchestrator
runtime: cursor-agent-team
enabled_when: "agent-team profile: user request (e.g. full pipeline), manifest agent_team_default=true, or CLI env (see SKILL.md / orchestration.md)"
source_workflow: "ars/academic-pipeline/WORKFLOW.md"
---

# ARS Academic Pipeline Orchestrator (Cursor)

The root agent plays orchestrator. Read `ars/academic-pipeline/WORKFLOW.md` and
`ars/academic-pipeline/agents/pipeline_orchestrator_agent.md` for the authoritative 10-stage
flow, then drive it with the dispatch contract in `cursor/orchestration.md`.

## Stage flow (research → write → review → revise → finalize)

deep-research → academic-paper → integrity gate → academic-paper-reviewer → revision →
re-review → final integrity → finalize. Use the `deep-research-team`, `academic-paper-team`,
and `paper-reviewer-panel` templates for the sub-teams.

## Orchestrator source prompts

- `ars/academic-pipeline/agents/pipeline_orchestrator_agent.md` — stage sequencing + escalation
- `ars/academic-pipeline/agents/state_tracker_agent.md` — Material Passport state
- `ars/academic-pipeline/agents/integrity_verification_agent.md` — integrity gate
- `ars/academic-pipeline/agents/claim_ref_alignment_audit_agent.md` — L3 claim-faithfulness (`ARS_CLAIM_AUDIT=1`)
- `ars/academic-pipeline/agents/collaboration_depth_agent.md` — advisory observer

## Gating (run vendored validators via Shell at stage transitions)

```bash
python3 ars/scripts/check_pipeline_integrity.py
python3 ars/scripts/check_v3_9_2_phase_boundary.py
python3 ars/scripts/temporal_integrity_audit.py
python3 ars/scripts/claim_audit_pipeline.py        # when ARS_CLAIM_AUDIT=1
```

Treat a failing gate as blocking: surface findings, re-dispatch the producing agent with a
revision prompt, and follow the orchestrator prompt's escalation rules (ship_with_known_residue
/ another_round / abort_stage) only after the configured round cap.

## State / resume

- The Material Passport is the cross-stage state object. "fresh Claude Code session" in the
  upstream text = "a new Cursor conversation"; reset semantics still apply.
- Mode B (phase-by-phase resume) uses `resume_from_passport=<hash>` — see
  `ars/academic-pipeline/references/passport_as_reset_boundary.md`.

## Write-scope markers

Set/clear `.ars/active_scope.json` around every file-writing phase (globs from
`.cursor/hooks/phase_scope_manifest.json`). This is what makes the preToolUse guard's phase
fence active during the pipeline.

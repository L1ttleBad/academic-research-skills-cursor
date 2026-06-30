# ARS Orchestration on Cursor

How the named multi-agent ARS workflows run on Cursor's `Task` subagent tool. This is the
piece Claude Code gets from auto-registered `.claude/agents/`; Cursor has no agent registry,
so the **root agent acts as orchestrator** and dispatches subagents explicitly.

## Two execution modes

| Mode | When | Behavior |
|---|---|---|
| **Inline** (default) | normal requests | The root agent reads each `ars/<workflow>/agents/<name>.md` as a role prompt and executes the phase itself, in order, in the current conversation. |
| **Agent-team** (opt-in) | see *Enabling agent-team mode* below | The orchestrator dispatches one Cursor `Task` subagent per agent/phase, seeded with that agent's prompt file, and assembles the results. |

Inline mode already produces correct outputs; agent-team mode adds parallelism, per-phase
context isolation, and reviewer independence. Pick inline unless the request clearly benefits
from delegation.

## Enabling agent-team mode

The Cursor **app cannot set environment variables** for the agent, so do not rely on
`ARS_CURSOR_AGENT_TEAM`. Resolve the mode in this priority order:

1. **Per request (highest priority, either direction).** If the user's message asks for it
   — "use the agent team", "run subagents / in parallel", "dispatch the reviewer panel",
   "跑完整流水线 / 用子代理并行" — run agent-team for this request. If they ask to keep it
   simple / single-agent, run inline even if the persistent default is on.
2. **Persistent default (app-friendly, no env var).** Read
   `cursor/runtime-manifest.json` → `adapter.agent_team_profile.agent_team_default`. If `true`,
   default to agent-team. The user edits this one boolean by hand (the write-scope guard blocks
   the *agent* from editing `cursor/**`, but the user can edit it freely).
3. **CLI only.** `export ARS_CURSOR_AGENT_TEAM=1` before launching `cursor-agent`.

If none apply, run inline.

## Dispatch contract (agent-team mode)

For each phase agent listed by a `cursor/agents/*-team.md` template:

1. **Compose the subagent prompt** = the contents of `ars/<workflow>/agents/<name>.md`
   (verbatim role prompt) + the concrete inputs for this phase + the expected output artifact
   + the relevant `ars/shared/handoff_schemas.md` section.
2. **Set the write-scope marker** before dispatch (see below) when the phase writes files.
3. **Launch** a `Task` subagent. Use `readonly: true` for pure analysis/review phases (no file
   writes). Set the subagent `model` from the upstream hint via the **model map** in
   `cursor/runtime-manifest.json` → `model_map`:
   - `opus`  → `claude-opus-4-8-thinking-high`
   - `sonnet` → `composer-2.5`
   - no hint → omit `model` (subagent inherits the active model).
   The upstream hint lives in the agent/command file's `model:` frontmatter. A user request for
   a specific model overrides the map. (In **inline** mode you cannot switch models mid-turn, so
   the hint is advisory only.)
4. **Collect** the subagent's returned artifact; persist it under the phase directory if the
   workflow uses file handoffs.
5. **Clear the marker** after the phase.
6. Pass artifacts forward per the workflow's handoff schema. Never hand a downstream agent more
   than its phase needs.

### Parallel vs sequential

- **Parallel** when phases are independent: e.g. the reviewer panel's independent reviewers,
  or `citation_compliance` + `abstract_bilingual` (academic-paper Phase 5a/5b). Launch multiple
  `Task` calls in one batch.
- **Sequential** when a phase consumes a prior phase's artifact (most pipeline stages).

### Nesting

Cursor subagents do not spawn their own subagents. The upstream "orchestrator → skill →
agent-team → agent" tree flattens to **root orchestrator → one `Task` per agent**. The
orchestrator owns all sequencing, gating, and handoffs.

## Write-scope marker (couples to the preToolUse guard)

When a phase agent writes files, the orchestrator fences it via
`<workspace>/.ars/active_scope.json` (read by `.cursor/hooks/ars_write_scope_guard.py`):

```json
{ "allowed_write_globs": ["phase4_*/**", "phase6_*/**"], "label": "academic-paper phase4 draft_writer" }
```

- Look up `allowed_write_globs` for the agent in `.cursor/hooks/phase_scope_manifest.json`.
- Write the marker **before** dispatch; delete it **after** the phase completes.
- While the marker is present, the guard denies any structured write outside those globs
  (except under `.ars/`). This reproduces the upstream Bucket-A phase fence without relying on
  a subagent-identity field Cursor's payload does not provide.
- Pure-analysis phases (`readonly` subagents) need no marker.

## Reviewer independence (academic-paper-reviewer)

The load-bearing integrity property. Enforce it structurally:

1. Dispatch the independent reviewers (methodology, domain, interdisciplinary/perspective,
   devil's advocate) **in parallel**, each `readonly`, each seeing only the manuscript + the
   public rubric — **never another reviewer's output**.
2. Only after all independent sections are complete, dispatch the editorial synthesizer with
   all sections.
3. The synthesizer builds a finding matrix and **must not erase** minority / dissenting /
   devil's-advocate / methodology findings by majority vote; it may downgrade by severity +
   evidence, recording the disposition (retained / downgraded / rejected + why).
4. If subagents are unavailable, fall back to inline but **preserve the same section ordering**
   and independence discipline; declare `agent_team_degraded: inline`.

## Integrity gates (academic-pipeline)

The orchestrator runs the upstream gates at stage transitions using vendored validators via
the Shell tool, e.g.:

- `python3 ars/scripts/check_pipeline_integrity.py` (phase-boundary / pipeline state)
- `python3 ars/scripts/temporal_integrity_audit.py`
- `python3 ars/scripts/claim_audit_pipeline.py` (when `ARS_CLAIM_AUDIT=1`)
- `python3 ars/scripts/check_v3_9_2_phase_boundary.py`

Treat a failing gate as blocking; surface findings and re-dispatch the producing agent with a
revision prompt, per the upstream orchestrator's escalation rules in
`ars/academic-pipeline/agents/pipeline_orchestrator_agent.md`.

## Cross-model verification

Off by default. Only when the user explicitly enables it: follow
`ars/shared/cross_model_verification.md` — identify provider/model/content class, obtain
explicit consent before any external upload, call only the configured provider. Never route a
"second model" through the active Cursor model or fabricate a cross-model section.

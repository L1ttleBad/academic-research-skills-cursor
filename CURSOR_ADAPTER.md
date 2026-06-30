# Cursor Adapter Guide

How the upstream Claude-Code-native ARS suite maps onto Cursor. This mirrors the Codex
distribution's `CODEX_FULL_RUNTIME_ADAPTER.md`, retargeted to Cursor primitives.

## Strategy

Vendor the entire upstream repo verbatim under
`.cursor/skills/academic-research-suite/ars/` (pinned to a commit in `manifest.json`), then
add a thin Cursor layer on top. Upstream content is **not** edited; only the "shell" layer
(packaging, routing file, command registration, hooks) is replaced with Cursor equivalents.

## Surface mapping

| Upstream / Claude Code | Cursor equivalent | Status |
|---|---|---|
| `.claude-plugin/`, marketplace | (dropped) — Cursor has no plugin marketplace | replaced |
| `.claude/CLAUDE.md` routing | `SKILL.md` router + `.cursor/rules/ars-routing.mdc` | replaced |
| Per-workflow `SKILL.md` | renamed to `WORKFLOW.md` so Cursor registers only the **root** skill | replaced |
| Root skill discovery | `.cursor/skills/academic-research-suite/SKILL.md` | done |
| `commands/ars-*.md` slash commands | **native** `.cursor/commands/ars-*.md` (recipes still vendored under `ars/commands/`) | done |
| `hooks/hooks.json` `SessionStart` | `.cursor/hooks.json` `sessionStart` announce (read-only) | done |
| `hooks/run_guard.sh` `PreToolUse` write-scope guard | `.cursor/hooks/ars_write_scope_guard.py` `preToolUse` (infra-protect + marker-driven phase fence) + tests | done (re-architected) |
| `scripts/*.py` validators/clients | unchanged; run via Cursor Shell tool | done (after vendor) |
| Task tool / subagent dispatch | Cursor `Task` agent-team profile (opt-in) + inline default; see `cursor/orchestration.md` | done |

## Runtime mapping (authoritative copy lives in SKILL.md)

| Upstream wording | Cursor behavior |
|---|---|
| Agent Team / agent / dispatch / handoff | Read the referenced `agents/*.md` as a role/phase prompt; perform that phase **inline**. |
| Agent tool / Task tool / subagent | Default inline; opt-in agent-team dispatch on Cursor's `Task` tool (a request in the message, or `agent_team_default=true` in `cursor/runtime-manifest.json` — env vars don't apply in the app). See `cursor/orchestration.md`. |
| AskUserQuestion | Use Cursor's `AskQuestion` tool. |
| WebSearch | Use Cursor `WebSearch` / `WebFetch` for current facts, source/citation verification. |
| Bash / Write / Edit | Cursor `Shell` / `Write` / `StrReplace`; respect approval + filesystem constraints. |
| Claude / Claude Code / model-specific | "the current Cursor agent". |
| `ARS_CROSS_MODEL`, `ARS_*_API_KEY` | No-op unless the user explicitly enables cross-model review with consent. Never silently simulate. |
| "fresh Claude Code session" | "a new Cursor conversation". Material Passport reset semantics still apply. |
| `opus` / `sonnet` model hints | Inline: advisory (active model). Agent-team: mapped to a concrete `Task` model — `opus`→`claude-opus-4-8-thinking-high`, `sonnet`→`composer-2.5` (`cursor/runtime-manifest.json` → `model_map`). User override wins. |

## Known degradations (relative to Claude Code)

- No native plugin marketplace install/update lifecycle.
- The write-scope guard's per-agent fence is **marker-driven** (orchestrator maintains
  `.ars/active_scope.json`) rather than payload-driven, because Cursor's `preToolUse` payload
  does not identify the dispatched subagent. Wholesale Bash deny for fenced agents is therefore
  not enforced by the guard; rely on Cursor's Shell approval gate.
- Cursor subagents do not nest; the upstream dispatch tree flattens to root → Task-per-agent.
- `opus`/`sonnet` hints are advisory in inline mode; concrete only when dispatching `Task`
  subagents in agent-team mode.
- Cross-model verification requires explicit provider config + user consent; never simulated.

## Enablement

Default inline use needs no configuration. To turn on agent-team dispatch (the Cursor **app
cannot set env vars**):

- **Per request:** just ask — "use the agent team", "run subagents in parallel", "跑完整流水线".
- **Persistent:** set `adapter.agent_team_profile.agent_team_default: true` in
  `cursor/runtime-manifest.json` (edit by hand — the guard blocks the agent, not you).
- **CLI only:** `export ARS_CURSOR_AGENT_TEAM=1`.

The write-scope guard and session announce are active in `.cursor/hooks.json`.

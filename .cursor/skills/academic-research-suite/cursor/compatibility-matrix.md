# ARS Cursor Compatibility Matrix

Tracks how each upstream capability maps onto Cursor. Parity levels: `full`, `near`, `partial`.

| Capability | Cursor status | Parity | Implementation location | Remaining risk |
|---|---|---|---|---|
| Install / update | Copy `.cursor/` surfaces into a project (or open this repo) | partial | `README.md`, `manifest.json` | No native plugin marketplace lifecycle |
| `ars-*` commands | Registered as native Cursor commands | full | `.cursor/commands/`, `SKILL.md` alias router | Client may reserve some `/`-prefixed tokens |
| Workflow routing | Root skill router by intent | near | `SKILL.md` | Natural-language routing is heuristic |
| Vague paper-topic routing | Socratic scoping override | near | `SKILL.md`, `ars/deep-research/...` | Heuristic outside clear triggers |
| Routing discipline file | Re-homed from `.claude/CLAUDE.md` | near | `SKILL.md`, `.cursor/rules/ars-routing.mdc` | Some upstream scripts assumed CLAUDE.md inputs |
| Agent prompts | Read inline as role/phase prompts | near | `ars/*/agents/*.md` | Inline runs rely on faithfully preserving phase boundaries |
| Multi-agent (subagent) dispatch | Inline default; native `Task` agent-team profile (opt-in) | near | `cursor/orchestration.md`, `cursor/agents/*.md` | Subagents don't nest; tree flattened to root→Task-per-agent |
| Reviewer independence | Parallel `readonly` subagents before synthesis; inline fallback preserves ordering | near | `cursor/agents/paper-reviewer-panel.md`, `cursor/orchestration.md` | Inline fallback relies on section discipline |
| Hooks | `sessionStart` announce + `preToolUse` write-scope guard, both active | near | `.cursor/hooks.json`, `.cursor/hooks/` | Per-agent fence is marker-driven (no subagent id in payload) |
| Write-scope enforcement | Infra self-protection (always) + phase fence (marker-driven) | near | `.cursor/hooks/ars_write_scope_guard.py`, `phase_scope_manifest.json` | No wholesale Bash deny; Cursor payload schema probed defensively |
| Python validators / API clients | Run via Cursor `Shell` after vendoring | full | `ars/scripts/*` | External API checks need configuration |
| Citation / claim / temporal integrity | Vendored validators runnable on demand | partial | `ars/scripts/*claim*`, `ars/scripts/temporal_integrity_audit.py` | External metadata/API config required |
| Cross-model verification | Disabled by default; explicit consent required | partial | `SKILL.md`, `ars/shared/cross_model_verification.md` | Provider availability depends on user credentials |
| Material Passport | Prompt/procedure + vendored validators | near | `ars/scripts/check_passport_reset_contract.py` | Context isolation is procedural, not sandboxed |
| Upstream provenance | `manifest.json` pins a commit | near | `manifest.json`, `scripts/vendor_ars.sh` | Future syncs require deliberate manifest updates |

## Exact degradations relative to Claude Code

- No native plugin marketplace install/update.
- Multi-agent orchestration runs on Cursor's `Task` tool but subagents do not nest; the
  upstream multi-level dispatch tree is flattened to root-orchestrator → one Task per agent.
- The write-scope guard's per-agent fence is **marker-driven** (the orchestrator maintains
  `.ars/active_scope.json`) rather than payload-driven, because Cursor's `preToolUse` payload
  does not identify the dispatched subagent. Consequently the upstream wholesale Bash deny for
  fenced agents is not enforced by the guard; rely on Cursor's Shell approval gate.
- `opus` / `sonnet` model hints are advisory; Cursor uses the active model unless the user
  permits an override.
- External cross-model verification is never simulated silently.

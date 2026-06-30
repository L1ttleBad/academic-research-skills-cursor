# Academic Research Skills — Cursor adapter (skeleton)

A Cursor-native port of the [Academic Research Skills (ARS)](https://github.com/Imbad0202/academic-research-skills)
suite, modeled on the official [Codex distribution](https://github.com/Imbad0202/academic-research-skills-codex).

It follows the same **"vendor upstream verbatim + thin adapter layer"** strategy:
the full upstream content is vendored under `ars/` (via a pinned clone), and a small
Cursor-specific layer routes into it.

> **Status: working.** Content is vendored, the `/ars-*` commands are registered, the routing
> rule and both hooks (session announce + write-scope guard) are wired, and the multi-agent
> orchestration runs on Cursor's `Task` tool. Default runtime is **inline role-prompt
> execution**; agent-team dispatch is opt-in — just ask in the message, or set
> `agent_team_default: true` in `cursor/runtime-manifest.json` (the Cursor app can't set env vars).

## Layout

```
academic-research-skills-cursor/
├── VERSION
├── manifest.json                       # pins the upstream commit + lists Cursor surfaces
├── CURSOR_ADAPTER.md                   # how the port maps onto Cursor (the design doc)
├── scripts/
│   ├── vendor_ars.sh                   # clone upstream, rename SKILL.md→WORKFLOW.md, strip CC-only dirs
│   └── gen_commands.sh                 # (re)generate .cursor/commands from the alias table
└── .cursor/
    ├── skills/
    │   └── academic-research-suite/
    │       ├── SKILL.md                 # ← the root router (centerpiece)
    │       ├── ars/                      # vendored upstream (populated by vendor_ars.sh)
    │       └── cursor/                   # adapter layer
    │           ├── orchestration.md      # Task-tool dispatch protocol + markers + gates
    │           ├── compatibility-matrix.md
    │           ├── runtime-manifest.json
    │           └── agents/               # 5 agent-team templates (one per workflow)
    ├── commands/                         # native /ars-* commands (generated)
    ├── rules/
    │   └── ars-routing.mdc               # routing discipline (replaces upstream .claude/CLAUDE.md)
    ├── hooks.json                        # active: sessionStart announce + preToolUse guard
    └── hooks/
        ├── ars-session-announce.sh       # read-only session announce
        ├── ars_write_scope_guard.py      # write-scope guard (infra-protect + phase fence)
        ├── phase_scope_manifest.json     # per-agent write scopes (orchestrator reference)
        └── tests/                        # guard unit tests
```

## Setup

```bash
# 1. Populate the vendored upstream content (pins the Codex provenance commit)
bash scripts/vendor_ars.sh
#    or from a local Codex checkout:
#    bash scripts/vendor_ars.sh --src /path/to/academic-research-skills-codex

# Hooks ship active in .cursor/hooks.json. Disable by editing that file if you prefer.
```

Then open the folder in Cursor. The skill auto-loads on academic-research intents; the
`/ars-*` commands appear in the command palette.

```bash
# Run the guard tests
python3 .cursor/hooks/tests/test_write_scope_guard.py
```

## What is Cursor-native here (vs the Codex port)

| Concern | Codex port | This Cursor port |
|---|---|---|
| Slash commands | Not registrable → parsed as aliases | **Native `.cursor/commands/`** (real `/ars-plan` …) |
| Routing file | Re-implemented inside `SKILL.md` | `SKILL.md` router **+** `.cursor/rules/ars-routing.mdc` |
| Hooks | Manual, read-only, disabled by default | `.cursor/hooks.json` **active**: announce + **write-scope guard** |
| Subagent dispatch | Opt-in agent-team templates | **Opt-in agent-team on Cursor `Task`** + inline default |
| Write-scope guard | Marker / metadata only | **Ported + tested** (infra-protect always on; phase fence via marker) |

## Remaining degradations

See `cursor/compatibility-matrix.md`. In short: no plugin marketplace lifecycle; subagents
don't nest; the guard's per-agent fence is marker-driven (no subagent id in Cursor's hook
payload) so wholesale Bash deny isn't enforced; model hints are advisory inline and mapped to
concrete `Task` models (`opus`→`claude-opus-4-8-thinking-high`, `sonnet`→`composer-2.5`) only in
agent-team mode.

## License

Adapter scaffolding: CC-BY-NC-4.0 (matches upstream). Vendored `ars/` content retains its
upstream license.

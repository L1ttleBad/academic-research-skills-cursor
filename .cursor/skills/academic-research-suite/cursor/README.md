# Cursor adapter layer

Cursor-specific files that sit on top of the vendored upstream content under `../ars/`.

- `orchestration.md` — the `Task`-tool dispatch protocol: modes, write-scope markers,
  reviewer independence, integrity gates.
- `agents/` — 5 agent-team templates (one per workflow). See `agents/README.md`.
- `compatibility-matrix.md` — per-capability parity vs Claude Code.
- `runtime-manifest.json` — alias → workflow/mode map, workflow definitions, known degradations.

The default runtime is inline role-prompt execution driven by `../SKILL.md`. Agent-team
dispatch (opt-in) is driven by `orchestration.md` + `agents/`, and couples to the write-scope
guard at `../../../hooks/ars_write_scope_guard.py`.
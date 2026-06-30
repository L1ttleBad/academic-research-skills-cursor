# Cursor hooks

`.cursor/hooks.json` ships **active** with two hooks. Cursor watches the file and reloads on
save; confirm in the **Hooks** settings tab / output channel. Both are stdlib-only (`python3`)
and safe by default (deny-only, fail-open).

## sessionStart → `ars-session-announce.sh`

Read-only. Drains stdin, emits an `additional_context` note that ARS is available. No file
reads, no env reads, no network, never blocks.

## preToolUse → `ars_write_scope_guard.py`

Re-homed from the upstream Claude-Code write-scope guard. Matcher limits it to structured
write tools. Two layers, both computed purely from the write target's path:

1. **Infra self-protection (always on):** denies writes to the adapter's own enforcement
   files — `SKILL.md`, the whole `cursor/` adapter layer, `.cursor/hooks/*.py|*.sh`,
   `.cursor/hooks.json`, `.cursor/rules/ars-routing.mdc`. Tampering with these would neuter
   the guard.
2. **Phase-scope fence (active only with a marker):** when `<workspace>/.ars/active_scope.json`
   exists, structured writes must fall within that phase's `allowed_write_globs` (the `.ars/`
   dir is exempt). The orchestrator writes/clears the marker around each dispatched phase —
   see `../skills/academic-research-suite/cursor/orchestration.md`.

**Posture:** deny-only and fail-open. Unknown payload shape, missing path, or any error →
emits nothing and exits 0 (normal permission flow). A real violation →
`{"permission":"deny"}`. It never emits an explicit `allow` (which would skip other rules).

### Cursor payload tolerance

Cursor's `preToolUse` payload schema is probed defensively: the guard looks for the target
path under several keys (`file_path`, `path`, `target_file`, …) at the top level or nested
under `tool_input`/`input`/`args`/`arguments`. If none is found it fails open with a stderr
advisory. Verify the live shape in the Hooks output channel; tighten `PATH_KEYS` in the guard
if your Cursor version differs.

### Tests

```bash
python3 .cursor/hooks/tests/test_write_scope_guard.py     # or: python3 -m pytest .cursor/hooks/tests -q
```

### Known limitation (vs Claude Code)

Cursor's `preToolUse` payload does not identify the dispatched subagent, so per-agent fencing
is marker-driven (orchestrator-maintained) rather than payload-driven. Wholesale Bash/Shell
denial for fenced agents is therefore not enforced here; rely on Cursor's own Shell approval
gate. See `cursor/compatibility-matrix.md`.

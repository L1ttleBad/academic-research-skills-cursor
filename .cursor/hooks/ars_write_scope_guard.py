#!/usr/bin/env python3
"""ARS write-scope guard for Cursor — preToolUse hook.

A re-homing of the upstream Claude-Code guard (scripts/ars_write_scope_guard.py) onto
Cursor's hook model. Cursor's preToolUse payload does not carry a dispatched subagent's
identity (`agent_type`) the way Claude Code's does, so the per-agent fence is re-architected
around an explicit ACTIVE-SCOPE MARKER that the orchestrator maintains:

  Two independent layers, each computed purely from the write target's path:

  1. INFRA SELF-PROTECTION (always on): deny any structured write to this adapter's own
     enforcement files (the guard, its manifest, hooks.json, the skill router, the adapter
     layer, the routing rule). Tampering with these would neuter the guard, so no actor may
     write them. Path-based only — needs no agent identity.

  2. PHASE-SCOPE FENCE (active only when `<ws>/.ars/active_scope.json` exists): while the
     orchestrator has a phase in flight, deny structured writes whose workspace-relative path
     falls outside that phase's `allowed_write_globs`. The orchestrator writes the marker
     before dispatching a phase subagent and clears it after (see cursor/orchestration.md).
     The `.ars/` bookkeeping dir is always exempt so the orchestrator can set/clear the marker.

POSTURE (matches upstream): DENY-ONLY and FAIL-OPEN. On any unrecognized payload shape, a
missing path, or an internal error, the guard emits nothing and exits 0 (no opinion -> normal
permission flow). It never emits an explicit "allow" (that would skip other permission rules)
and never blocks on its own malfunction. A genuine policy violation -> {"permission":"deny"}.

The testable core is `evaluate(payload, workspace_root, adapter_root, manifest)` -> dict.
`main()` only wires stdin -> evaluate -> Cursor hook JSON on stdout.
"""

import fnmatch
import json
import os
import sys
from pathlib import Path

MANIFEST_FILENAME = "phase_scope_manifest.json"
MARKER_RELPATH = ".ars/active_scope.json"

# Cursor + Claude structured write/delete tool names we inspect. Anything else -> pass through.
STRUCTURED_WRITE_TOOLS = {
    "Write", "StrReplace", "Edit", "MultiEdit", "Delete", "EditNotebook",
}

# Candidate keys that may carry the target file path, at the top level or nested under one of
# the container keys. Probed in order; first string hit wins.
PATH_KEYS = ("file_path", "path", "target_file", "filePath", "targetFile", "file")
CONTAINER_KEYS = ("tool_input", "input", "args", "arguments", "params", "toolInput")
TOOL_NAME_KEYS = ("tool_name", "toolName", "tool", "name")

# Adapter-root-relative globs for files this guard protects from any write. These are the
# enforcement surface — anchored on the adapter root (the skill dir), resolved at runtime.
INFRA_PROTECTED_GLOBS = [
    "SKILL.md",
    "cursor/**",            # adapter layer: guard manifests, agent templates, matrices
]
# Workspace-relative infra globs (the hook + rule live outside the skill dir).
INFRA_PROTECTED_WS_GLOBS = [
    ".cursor/hooks/*.py",
    ".cursor/hooks/*.sh",
    ".cursor/hooks.json",
    ".cursor/rules/ars-routing.mdc",
]


def _first_path(payload):
    """Return the target file path string from a Cursor/Claude preToolUse payload, or None."""
    if not isinstance(payload, dict):
        return None
    # top-level keys
    for k in PATH_KEYS:
        v = payload.get(k)
        if isinstance(v, str) and v:
            return v
    # nested containers
    for ck in CONTAINER_KEYS:
        c = payload.get(ck)
        if isinstance(c, dict):
            for k in PATH_KEYS:
                v = c.get(k)
                if isinstance(v, str) and v:
                    return v
    return None


def _tool_name(payload):
    if not isinstance(payload, dict):
        return ""
    for k in TOOL_NAME_KEYS:
        v = payload.get(k)
        if isinstance(v, str) and v:
            return v
    return ""


def _match_segments(path_segs, pat_segs):
    """Segment-aware glob: `*`/`?`/`[...]` match within one segment; literal `**` matches one
    or more whole segments. Iterative (no recursion-limit blowups on deep paths)."""
    n, m = len(path_segs), len(pat_segs)
    stack = [(0, 0)]
    seen = set()
    while stack:
        i, j = stack.pop()
        if (i, j) in seen:
            continue
        seen.add((i, j))
        if j == m:
            if i == n:
                return True
            continue
        head = pat_segs[j]
        if head == "**":
            if i < n:
                stack.append((i + 1, j + 1))
                stack.append((i + 1, j))
            continue
        if i < n and fnmatch.fnmatch(path_segs[i], head):
            stack.append((i + 1, j + 1))
    return False


def _matches_any(rel_path, globs):
    if os.sep == "\\":
        rel_path = rel_path.replace("\\", "/")
    segs = [s for s in rel_path.split("/") if s not in ("", ".")]
    for g in globs:
        if _match_segments(segs, [s for s in g.split("/") if s != ""]):
            return True
    return False


def _rel_within(raw_path, cwd, root):
    """Resolve raw_path (abs or cwd-relative) and return its path relative to `root`, or None
    if it resolves outside `root`. Tolerates a not-yet-created leaf (realpath of the parent)."""
    rp = raw_path if os.path.isabs(raw_path) else os.path.join(cwd, raw_path)
    normalized = os.path.realpath(rp)
    real_root = os.path.realpath(root)
    try:
        common = os.path.commonpath([normalized, real_root])
    except ValueError:
        return None
    if common != real_root:
        return None
    rel = os.path.relpath(normalized, real_root)
    return None if rel == "." else rel


def _deny(reason):
    return {"decision": "deny", "reason": reason}


def _passthrough():
    return {"decision": "passthrough", "reason": ""}


def evaluate(payload, workspace_root, adapter_root, manifest=None):
    """Pure decision: -> {"decision": "deny"|"passthrough", "reason": str, ...advisory}."""
    if not isinstance(payload, dict):
        return _passthrough()
    tool = _tool_name(payload)
    if tool and tool not in STRUCTURED_WRITE_TOOLS:
        return _passthrough()  # not a structured write -> out of scope

    raw = _first_path(payload)
    if not raw:
        # Unknown shape / no path. Fail open with an advisory rather than wedge writes.
        return {"decision": "passthrough", "reason": "", "no_path_advisory": True}

    cwd = payload.get("cwd") or payload.get("workspace_root") or workspace_root

    # Layer 1a: adapter-root-relative infra protection.
    rel_adapter = _rel_within(raw, cwd, adapter_root) if adapter_root else None
    if rel_adapter is not None and _matches_any(rel_adapter, INFRA_PROTECTED_GLOBS):
        return _deny(f"ARS scope guard: {raw} is ARS adapter enforcement infrastructure and "
                     "may not be written.")
    # Layer 1b: workspace-relative infra protection (hook scripts, hooks.json, routing rule).
    rel_ws = _rel_within(raw, cwd, workspace_root)
    if rel_ws is not None and _matches_any(rel_ws, INFRA_PROTECTED_WS_GLOBS):
        return _deny(f"ARS scope guard: {raw} is ARS adapter enforcement infrastructure and "
                     "may not be written.")

    # Layer 2: phase-scope fence (only when the orchestrator's marker is active).
    marker = _read_marker(workspace_root)
    if marker is not None:
        if rel_ws is None:
            return _deny(f"ARS scope guard: write target {raw!r} escapes the workspace root "
                         "while a phase scope is active.")
        # Always allow the orchestrator's own bookkeeping dir.
        if _matches_any(rel_ws, [".ars/**", ".ars"]):
            return _passthrough()
        allowed = marker.get("allowed_write_globs") or []
        if not _matches_any(rel_ws, allowed):
            label = marker.get("label", "active phase")
            return _deny(f"ARS scope guard: {rel_ws} is outside the active phase scope "
                         f"({label}; allowed: {allowed}). Clear .ars/active_scope.json or write "
                         "within scope.")
    return _passthrough()


def _read_marker(workspace_root):
    path = os.path.join(workspace_root, MARKER_RELPATH)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError, ValueError):
        return None


def render(decision):
    """Cursor hook output. deny -> permission:deny (+ messages); else emit nothing."""
    if decision.get("decision") == "deny":
        reason = decision.get("reason", "")
        return json.dumps({
            "permission": "deny",
            "agent_message": reason,
            "user_message": reason,
        })
    return ""  # passthrough: no opinion -> normal permission flow


def _load_manifest():
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(here, MANIFEST_FILENAME), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None


def main():
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0  # malformed -> pass through silently (don't wedge the session)
    if not isinstance(payload, dict):
        return 0

    # Workspace root: prefer Cursor's env, then payload cwd, then process cwd.
    workspace_root = (os.environ.get("CURSOR_PROJECT_DIR")
                      or os.environ.get("CURSOR_WORKSPACE_ROOT")
                      or payload.get("workspace_root")
                      or payload.get("cwd")
                      or os.getcwd())
    # Adapter root = the skill directory two levels above this hook is NOT correct; the hook
    # lives at <ws>/.cursor/hooks/, the skill at <ws>/.cursor/skills/academic-research-suite.
    adapter_root = os.path.join(
        workspace_root, ".cursor", "skills", "academic-research-suite")

    decision = evaluate(payload, workspace_root, adapter_root, _load_manifest())

    if decision.get("no_path_advisory"):
        sys.stderr.write("[ARS write-scope guard] write tool fired with no recognizable "
                         "file path; passed through (fail-open).\n")

    out = render(decision)
    if out:
        sys.stdout.write(out + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

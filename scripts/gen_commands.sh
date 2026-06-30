#!/usr/bin/env bash
# Generate native Cursor command files (.cursor/commands/ars-*.md) from the adapter's
# runtime-manifest.json alias table. Each command is a thin wrapper that hands control to the
# academic-research-suite skill router with the right workflow + mode.
#
# Usage: bash scripts/gen_commands.sh

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MANIFEST="$REPO_ROOT/.cursor/skills/academic-research-suite/cursor/runtime-manifest.json"
OUT_DIR="$REPO_ROOT/.cursor/commands"

mkdir -p "$OUT_DIR"

python3 - "$MANIFEST" "$OUT_DIR" <<'PY'
import json, sys, os

manifest_path, out_dir = sys.argv[1], sys.argv[2]
with open(manifest_path) as f:
    manifest = json.load(f)

for entry in manifest["commands"]:
    # primary plain alias (no slash) becomes the command filename
    name = next(a for a in entry["aliases"] if not a.startswith("/"))
    workflow = entry["workflow"]
    mode = entry.get("mode", "")
    recipe = entry["recipe"]
    body = f"""---
description: ARS {name} — route to {workflow}{f" ({mode} mode)" if mode else ""}
---

Use the `academic-research-suite` skill. Read its `SKILL.md` router, then:

1. Read the prompt recipe `{recipe}` (under the vendored `ars/`).
2. Route to `ars/{workflow}/WORKFLOW.md`{f" in `{mode}` mode" if mode else ""}.
3. Apply the skill's Paper Topic Scoping Override first if the request body is a vague topic
   or title without a clear research question.

Task / arguments from the user follow:

$ARGUMENTS
"""
    with open(os.path.join(out_dir, f"{name}.md"), "w") as f:
        f.write(body)
    print(f"   wrote: .cursor/commands/{name}.md")

print(f"==> Generated {len(manifest['commands'])} commands.")
PY

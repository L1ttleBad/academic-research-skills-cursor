#!/usr/bin/env bash
# Vendor the Academic Research Skills content into the Cursor skill's ars/ directory.
#
# Source of truth: the Codex distribution's already-prepared `ars/` tree
# (https://github.com/Imbad0202/academic-research-skills-codex). That tree is the upstream
# Claude-Code suite, pinned to a commit, with the per-workflow SKILL.md already renamed to
# WORKFLOW.md, the Claude-Code-only packaging (.claude/, .claude-plugin/, nested skills/)
# stripped, large PDFs removed, and a 5th `experiment-agent` workflow added. Reusing it keeps
# this Cursor port consistent with what the adapter references.
#
# Usage:
#   bash scripts/vendor_ars.sh                 # clone the Codex repo, copy its ars/
#   bash scripts/vendor_ars.sh --src <path>    # copy from a local Codex checkout instead
#
# The local checkout path may be either the Codex repo root or its prepared ars/ dir.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$REPO_ROOT/.cursor/skills/academic-research-suite/ars"
MANIFEST="$REPO_ROOT/manifest.json"
CODEX_URL="https://github.com/Imbad0202/academic-research-skills-codex"
CODEX_ARS_SUBPATH="plugins/academic-research-skills/skills/academic-research-suite/ars"

SRC=""
if [ "${1:-}" = "--src" ]; then SRC="${2:-}"; fi

TMP=""
cleanup() { [ -n "$TMP" ] && rm -rf "$TMP"; return 0; }
trap cleanup EXIT

resolve_src_ars() { # echo the ars/ dir inside a Codex checkout (root or ars dir)
  local base="$1"
  if [ -d "$base/deep-research" ] && [ -f "$base/deep-research/WORKFLOW.md" ]; then
    echo "$base"; return 0
  fi
  if [ -d "$base/$CODEX_ARS_SUBPATH" ]; then
    echo "$base/$CODEX_ARS_SUBPATH"; return 0
  fi
  return 1
}

if [ -n "$SRC" ]; then
  echo "==> Using local source: $SRC"
  SRC_ARS="$(resolve_src_ars "$SRC")" || { echo "!! could not find a prepared ars/ under $SRC" >&2; exit 1; }
  PROVENANCE_SHA="$( (git -C "$SRC" rev-parse HEAD 2>/dev/null) || echo "local:$SRC" )"
else
  TMP="$(mktemp -d)"
  echo "==> Cloning $CODEX_URL"
  git clone --quiet --depth 1 "$CODEX_URL" "$TMP/codex"
  SRC_ARS="$TMP/codex/$CODEX_ARS_SUBPATH"
  PROVENANCE_SHA="$(git -C "$TMP/codex" rev-parse HEAD)"
  [ -d "$SRC_ARS" ] || { echo "!! prepared ars/ not found in clone at $SRC_ARS" >&2; exit 1; }
fi

echo "==> Source ars/: $SRC_ARS"
echo "==> Provenance:  $PROVENANCE_SHA"

echo "==> Resetting $DEST"
rm -rf "$DEST"
mkdir -p "$DEST"
( cd "$SRC_ARS" && tar --exclude=.git -cf - . ) | ( cd "$DEST" && tar -xf - )

# Idempotent safety: the Codex source is already prepared, but re-apply the transforms so the
# script is also correct if pointed at a raw upstream checkout.
echo "==> Safety: rename any per-workflow SKILL.md -> WORKFLOW.md"
find "$DEST" -maxdepth 2 -mindepth 2 -name SKILL.md -print | while IFS= read -r f; do
  mv "$f" "$(dirname "$f")/WORKFLOW.md"; echo "   renamed: ${f#"$DEST"/}"
done
echo "==> Safety: strip Claude-Code-only packaging"
for p in .claude .claude-plugin skills; do
  [ -e "$DEST/$p" ] && { rm -rf "$DEST/$p"; echo "   removed: $p"; }
done
find "$DEST/examples/showcase" -name '*.pdf' -delete 2>/dev/null || true

# Record provenance in manifest.json.
if command -v python3 >/dev/null 2>&1; then
  python3 - "$MANIFEST" "$PROVENANCE_SHA" <<'PY' || true
import json, sys
path, sha = sys.argv[1], sys.argv[2]
with open(path) as f: data = json.load(f)
up = data.setdefault("upstream", {})
up["vendored_via"] = "academic-research-skills-codex"
up["vendored_codex_ref"] = sha
with open(path, "w") as f:
    json.dump(data, f, indent=2); f.write("\n")
print(f"==> Recorded upstream.vendored_codex_ref = {sha}")
PY
fi

echo "==> Verify workflow entry files:"
ok=1
for w in deep-research academic-paper academic-paper-reviewer academic-pipeline experiment-agent; do
  if [ -f "$DEST/$w/WORKFLOW.md" ]; then echo "   ok: $w/WORKFLOW.md"; else echo "   MISSING: $w/WORKFLOW.md"; ok=0; fi
done
echo "==> Vendored file count: $(find "$DEST" -type f | wc -l | tr -d ' ')"
[ "$ok" -eq 1 ] && echo "==> Done." || { echo "!! Some workflows missing." >&2; exit 1; }

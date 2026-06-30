#!/bin/sh
# ARS Cursor session-start announce hook (read-only, opt-in).
#
# Disabled by default: this fires only if you copy ../hooks.json.example to
# ../hooks.json. It injects a short note that the Academic Research Suite is available.
#
# Posture: read-only. It does NOT read user files, secrets, or the environment, makes no
# network calls, and never blocks. It consumes the sessionStart JSON on stdin and emits an
# additional_context string.

cat >/dev/null 2>&1  # drain stdin; we don't need it

cat <<'JSON'
{
  "additional_context": "Academic Research Suite (ARS) is available. Aliases: /ars-plan, /ars-lit-review, /ars-outline, /ars-reviewer, /ars-full (16 total). Vague paper topics route to Socratic scoping first. Default runtime is inline role-prompt execution."
}
JSON

exit 0

---
description: ARS ars-unmark-read — route to academic-pipeline (unmark-read mode)
---

Use the `academic-research-suite` skill. Read its `SKILL.md` router, then:

1. Read the prompt recipe `ars/commands/ars-unmark-read.md` (under the vendored `ars/`).
2. Route to `ars/academic-pipeline/WORKFLOW.md` in `unmark-read` mode.
3. Apply the skill's Paper Topic Scoping Override first if the request body is a vague topic
   or title without a clear research question.

Task / arguments from the user follow:

$ARGUMENTS

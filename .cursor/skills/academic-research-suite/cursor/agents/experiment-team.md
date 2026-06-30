---
name: ars-experiment-team
runtime: cursor-agent-team
enabled_when: "agent-team profile: user request, manifest agent_team_default=true, or CLI env (see SKILL.md / orchestration.md)"
source_workflow: "ars/experiment-agent/WORKFLOW.md"
---

# ARS Experiment Team (Cursor)

Use in agent-team mode. In inline mode, read the same source files and produce the same
outputs in the current conversation. Follow `cursor/orchestration.md`.

## Source prompts

Read `ars/experiment-agent/WORKFLOW.md` to select mode (study-protocol / code-experiment /
statistical-interpretation / reproducibility), then dispatch/emulate:

- `ars/experiment-agent/agents/study_manager_agent.md` — study protocol, design, stats interpretation
- `ars/experiment-agent/agents/code_runner_agent.md` — code experiment execution plan / runs

## Dispatch notes

- `code_runner_agent` may use the Cursor `Shell` tool to run experiments; respect Cursor
  approval + filesystem constraints, and keep runs tied to the current task.
- For statistical interpretation, separate evidence, inference, and recommendation; keep
  uncertainty explicit.
- For reproducibility, prefer the vendored validators and reference protocols under
  `ars/experiment-agent/references/` and `ars/scripts/`.
- Set the write-scope marker per phase when the workflow writes artifacts to phase dirs.

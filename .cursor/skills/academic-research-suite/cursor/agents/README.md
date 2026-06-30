# Cursor agent-team templates

These templates map the upstream named `agents/*.md` personas onto Cursor's `Task` subagent
tool. Each lists its source prompts, dispatch notes, and (for the reviewer panel) the
independence contract.

| Template | Workflow |
|---|---|
| `deep-research-team.md` | `ars/deep-research/WORKFLOW.md` |
| `academic-paper-team.md` | `ars/academic-paper/WORKFLOW.md` |
| `paper-reviewer-panel.md` | `ars/academic-paper-reviewer/WORKFLOW.md` |
| `academic-pipeline-orchestrator.md` | `ars/academic-pipeline/WORKFLOW.md` |
| `experiment-team.md` | `ars/experiment-agent/WORKFLOW.md` |

**Default is inline execution** (root agent reads the persona files and runs phases itself).
Agent-team dispatch activates per the *Enabling agent-team mode* rules in `../orchestration.md`
(a request in the message, or `agent_team_default=true` in `../runtime-manifest.json` — the
Cursor app can't set env vars). That doc also covers the dispatch contract, write-scope marker
protocol, model map, reviewer-independence rules, and integrity gates.

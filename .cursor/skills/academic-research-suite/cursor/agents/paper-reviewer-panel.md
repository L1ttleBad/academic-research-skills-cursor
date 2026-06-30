---
name: ars-paper-reviewer-panel
runtime: cursor-agent-team
enabled_when: "agent-team profile: user request, manifest agent_team_default=true, or CLI env (see SKILL.md / orchestration.md)"
source_workflow: "ars/academic-paper-reviewer/WORKFLOW.md"
---

# ARS Paper Reviewer Panel (Cursor)

Use in agent-team mode. In inline mode, read the same source files and produce the same
sections in the same order. Follow `cursor/orchestration.md`.

## Source prompts

Read `ars/academic-paper-reviewer/WORKFLOW.md`, then dispatch/emulate:

1. `ars/academic-paper-reviewer/agents/field_analyst_agent.md`
2. `ars/academic-paper-reviewer/agents/eic_agent.md`
3. `ars/academic-paper-reviewer/agents/methodology_reviewer_agent.md`
4. `ars/academic-paper-reviewer/agents/domain_reviewer_agent.md`
5. `ars/academic-paper-reviewer/agents/perspective_reviewer_agent.md`
6. `ars/academic-paper-reviewer/agents/devils_advocate_reviewer_agent.md`
7. `ars/academic-paper-reviewer/agents/editorial_synthesizer_agent.md`

## Independence Contract (load-bearing)

- Dispatch the independent reviewers (methodology, domain, interdisciplinary/perspective,
  devil's advocate) **in parallel**, each as a `readonly` subagent. Each sees only the
  manuscript + the public rubric — **never another reviewer's draft** before its own section
  is complete.
- Dispatch `editorial_synthesizer_agent` **only after** all independent sections exist. It may
  see all completed sections.
- The synthesis must preserve minority / dissenting / devil's-advocate / methodology findings.
  It may downgrade by **severity + evidence**, never by majority vote. Record each concern's
  disposition: retained / downgraded / rejected + why.
- Reviews are read-only by default: do not modify the submitted manuscript.

## Output Contract (full mode — sections in this order)

1. `Independent Reviewer: Methodology`
2. `Independent Reviewer: Domain`
3. `Independent Reviewer: Interdisciplinary`
4. `Independent Reviewer: Devil's Advocate`
5. `Editorial Synthesis`
6. `Decision Letter`
7. `Revision Roadmap`

If Cursor subagents are unavailable, declare `agent_team_degraded: inline` and preserve the
same section ordering and independence discipline.

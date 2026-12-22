# skills

My personal agent skills and instructions, for any coding agent.

- `skills/`: one folder per skill, in the [Agent Skills](https://agentskills.io) format. Skills that only apply to the Sentry repo start with `sentry-`
- `AGENTS.md`: instructions that apply in every project
- `claude/`: settings, status line and push guard that only work in Claude Code

`./install.sh` symlinks everything to where each agent looks for it, so edits here are live. Rerun it after adding a skill.

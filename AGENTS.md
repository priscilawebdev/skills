# Worktrees

- A project's main checkout (e.g. `~/Projects/sentry`) is the orchestrator. Don't edit files there. Put each task in its own worktree.
- Worktrees live inside the project: `<project>/.claude/worktrees/<slug>`. If the repo doesn't already ignore that folder (`git check-ignore -q .claude/worktrees/x`), add `.claude/worktrees/` to `.git/info/exclude`.
- Inside Herdr (`HERDR_ENV=1`), create and open them through Herdr so they show up nested under the project's space:
  - New: `herdr worktree create --cwd <project> --branch <branch> --base origin/<default-branch> --path <project>/.claude/worktrees/<slug> --label "<task>" --no-focus`
  - Existing: `herdr worktree open --cwd <project> --branch <branch> --no-focus`
  - Then `herdr agent start <slug> --kind claude --pane <root pane id from the JSON>` and `herdr agent prompt <slug> "<task>"`.
- Outside Herdr, use `git worktree add <project>/.claude/worktrees/<slug> -b <branch> origin/<default-branch>`.

# Delegating to other agents

- Make each prompt self-contained: repo path, branch, scope, setup steps for a fresh worktree (from the repo's own docs), acceptance criteria, and what to report back.
- Say what you verified and how, and label the rest as assumptions.
- When an agent is blocked on a question or approval, summarize it and wait for my answer.
- Read a dev server's real port from its output before giving me the URL.

# Verifying behaviour

- Comments, docs and PR descriptions can be stale. Confirm behaviour in the code, or by running it, and cite `file:line`.

# Pull requests

- Push only to PRs I authored, or when I explicitly say to push. Otherwise, on anyone else's PR, suggest changes as inline comments. If a hook blocks a push, stop and tell me.
- To update a branch with an open PR, merge the default branch in, fix the conflicts, and push normally. Force-push only when I explicitly say to.

# Finishing code changes

- When the code works, run the `deslop` skill (from pstack) on the branch diff as the last step, then rerun the checks. If it isn't available, say so. Skip it when no code changed, such as when reviewing someone else's PR.

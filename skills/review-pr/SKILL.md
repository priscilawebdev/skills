---
name: review-pr
description: Review a GitHub pull request and leave short, casual inline comments. Use when asked to review a PR, to review one using a named skill ("review using [skill]"), or to comment on one.
---

# Review PR

Someone else's branch is read-only unless the user explicitly says to push: every suggestion becomes an inline comment, and fixes stay with the author.

## 1. Load the PR

Read the description, the diff, and the existing review threads with `gh`. Check out the PR head in its own worktree.

## 2. Review

**Review using [skill]**: the skill the user names, from any source. With none named, use pstack's `thermo-nuclear-code-quality-review`. If the skill is unavailable, use the repo's `code-review`, or review without one, and say which.

Run the whole review yourself in this session to keep it cheap; use subagents only when the user named a skill that needs them. Two passes over the diff:

1. **The chosen skill**, start to finish.
2. **Whatever it left out** of these:
   - **Bugs**: wrong behaviour, edge cases, missing tests.
   - **Repo conventions**: the `AGENTS.md` for each area the diff touches.

In `getsentry/sentry`, also run:

- `static/` changes: `sentry-javascript-bugs`, plus legacy UI in the changed lines that has an equivalent in the `sentry-scraps-migration` conversion table
- `src/` or `tests/` changes: `sentry-backend-bugs`

Done when every changed file has been through both passes.

## 3. Filter

Keep a finding when you confirmed it in the code, it sits on a line in the diff, and nobody has raised it yet. A structural finding also has to be worth the author's time in this PR; mention bigger redesigns to the user instead. Zero findings is a good result; report it as that.

## 4. Show the drafts

Always show the user the comments before posting, even when they asked for comments up front. Number them, most important first:

> **1. `static/app/foo.tsx:42`**
> Comment: i think this fires twice when `projectId` changes, is that on purpose?
> Why: the effect depends on both `projectId` and `query`, and `query` is rebuilt from `projectId`, so one change triggers two requests.

Comment voice, whatever tone the review skill asks for: lowercase, one or two lines, a question or a suggestion, one point per comment.

> could this be a `<Flex gap="md">` instead of the styled div?

"Why" is for the user only; say how sure you are if there's doubt. Then ask which numbers to post.

## 5. Post

Post only the numbers the user picked, with any wording changes they made.

Send one review through `gh api repos/{owner}/{repo}/pulls/{n}/reviews` with `event: COMMENT`, the `comments` array, and the `body` left out. An overall point goes inside the most relevant inline comment.

Posted comments are permanent: to reword one, show the user the new text and ask first.

Finish by giving the user the review link.

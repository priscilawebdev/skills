#!/usr/bin/python3
"""PreToolUse hook: ask before pushing to someone else's open PR, or force-pushing to any open PR.

Such a push needs the user's explicit OK, so the hook returns an "ask" decision and
the user confirms it. Exit 2 blocks and shows stderr to the agent: that happens when
the target of a GitHub push can't be determined. It is a guardrail against mistakes:
pushes made inside scripts, or through the GitHub API, are not seen.
"""
import json
import os
import re
import shlex
import subprocess
import sys

SEPARATORS = set(";&|()\n")
GIT_VALUE_OPTS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
PUSH_VALUE_OPTS = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}
ASSIGNMENT = re.compile(r"^([A-Za-z_]\w*)=(.*)$", re.S)
QUERY = """
query($owner: String!, $name: String!, $ref: String!) {
  repository(owner: $owner, name: $name) {
    ref(qualifiedName: $ref) {
      associatedPullRequests(states: OPEN, first: 20) {
        nodes { url viewerDidAuthor author { login } }
      }
    }
  }
}
"""


needs_ok = []


def block(reason):
    print(f"BLOCKED push: {reason}", file=sys.stderr)
    sys.exit(2)


def git(cwd, *args):
    try:
        out = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def segments(command):
    lexer = shlex.shlex(command.replace("\\\n", " "), posix=True, punctuation_chars=";&|()\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    current = []
    for token in lexer:
        if token and set(token) <= SEPARATORS:
            if current:
                yield current
            current = []
        else:
            current.append(token)
    if current:
        yield current


def expand(value, env):
    value = re.sub(
        r"\$\{?([A-Za-z_]\w*)\}?", lambda m: env.get(m.group(1), m.group(0)), value
    )
    return os.path.expanduser(value)


def resolve(cwd, path):
    if "$" in path or "`" in path:
        block(f"can't resolve the directory {path!r}. Rerun with a literal path.")
    return os.path.normpath(os.path.join(cwd, path))


def is_branch(cwd, name):
    return bool(
        git(cwd, "rev-parse", "--verify", "-q", f"refs/heads/{name}")
        or git(cwd, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{name}")
    )


def check_branch(owner, name, branch, forced):
    if "$" in branch or "`" in branch or "*" in branch:
        block(f"can't resolve the branch {branch!r}. Rerun with a literal branch name.")
    try:
        out = subprocess.run(
            ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"owner={owner}",
             "-f", f"name={name}", "-f", f"ref=refs/heads/{branch}"],
            capture_output=True, text=True, timeout=20,
        )
        repo = json.loads(out.stdout)["data"]["repository"]
        ref = repo["ref"]
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        block(f"couldn't check who owns the PR for {owner}/{name}:{branch}. Is `gh` logged in?")
    if not ref:
        return
    for pr in ref["associatedPullRequests"]["nodes"]:
        if not pr["viewerDidAuthor"]:
            author = (pr["author"] or {}).get("login", "unknown")
            needs_ok.append(f"{pr['url']} was authored by {author}, not you. Push to it anyway?")
        elif forced:
            needs_ok.append(f"{pr['url']} is open. Force-push to it instead of merging the default branch in?")


def check_push(cwd, args, branch):
    remote, positional, forced, i = None, [], False, 0
    while i < len(args):
        arg = args[i]
        if arg in ("-n", "--dry-run"):
            return
        if arg in ("--all", "--mirror", "--branches"):
            block(f"`{arg}` pushes many branches at once. Name the branch to push.")
        if re.match(r"^(--force(-with-lease(=.*)?)?|-[a-zA-Z]*f[a-zA-Z]*)$", arg):
            forced = True
        if arg.startswith("--repo="):
            remote = arg.split("=", 1)[1]
        elif arg in PUSH_VALUE_OPTS:
            if arg == "--repo" and i + 1 < len(args):
                remote = args[i + 1]
            i += 1
        elif re.match(r"^\d*[<>]", arg):
            if re.match(r"^\d*[<>]+$", arg):
                i += 1
        elif not arg.startswith("-"):
            positional.append(arg)
        i += 1

    branch = branch or git(cwd, "symbolic-ref", "--short", "-q", "HEAD")
    if positional:
        remote = positional[0]
    remote = (
        remote
        or git(cwd, "config", f"branch.{branch}.pushRemote")
        or git(cwd, "config", "remote.pushDefault")
        or git(cwd, "config", f"branch.{branch}.remote")
        or "origin"
    )
    url = git(cwd, "remote", "get-url", "--push", remote) or remote
    if "$" in url:
        block(f"can't resolve the remote {url!r}. Rerun with a literal remote.")
    match = re.search(r"github[^:/]*(?::\d+)?[:/]+([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    if not match:
        return

    targets, refspecs, i = {}, positional[1:], 0
    while i < len(refspecs):
        if refspecs[i] == "tag":
            i += 2
            continue
        dst = refspecs[i].lstrip("+").split(":")[-1]
        if dst in ("HEAD", "@"):
            dst = branch
        if dst and not dst.startswith("refs/tags/"):
            target = re.sub(r"^refs/heads/", "", dst)
            targets[target] = targets.get(target, forced) or refspecs[i].startswith("+")
        i += 1
    if not refspecs:
        merge = git(cwd, "config", f"branch.{branch}.merge")
        targets = {t: forced for t in (branch, re.sub(r"^refs/heads/", "", merge)) if t}
        if not targets:
            block("no branch is checked out, so the push target is unclear. Name the branch.")
    for target in sorted(targets):
        check_branch(match.group(1), match.group(2), target, targets[target])


def scan(command, cwd, env):
    branch = None
    for tokens in segments(command):
        while tokens:
            assignment = ASSIGNMENT.match(tokens[0])
            if assignment:
                env[assignment.group(1)] = expand(assignment.group(2), env)
            elif tokens[0] not in ("command", "env", "time", "sudo", "exec", "then", "do", "else", "if", "!", "{", "export"):
                break
            tokens = tokens[1:]
        if not tokens:
            continue
        tokens = [expand(t, env) for t in tokens]
        program, args = os.path.basename(tokens[0]), tokens[1:]

        if program == "cd" and args:
            # An unresolvable cd only matters if a push follows, so defer the failure.
            cwd = args[-1] if "$" in args[-1] else os.path.normpath(os.path.join(cwd, args[-1]))
            branch = None
        elif program in ("bash", "sh", "zsh") and "-c" in args[:-1] or program == "bash" and "-lc" in args[:-1]:
            flag = "-c" if "-c" in args else "-lc"
            scan(args[args.index(flag) + 1], cwd, dict(env))
        elif program == "eval":
            scan(" ".join(args), cwd, dict(env))
        elif program == "gh" and args[:2] == ["pr", "checkout"]:
            branch = "$PR_CHECKOUT"
        elif program == "git":
            where = cwd
            while args and args[0].startswith("-"):
                if args[0] == "-C" and len(args) > 1:
                    where = resolve(where, args[1])
                args = args[2:] if args[0] in GIT_VALUE_OPTS else args[1:]
            if not args:
                continue
            sub, rest = args[0], args[1:]
            if sub == "push":
                check_push(resolve(where, where), rest, branch)
            elif sub in ("checkout", "switch") and "--" not in rest:
                names = [a for a in rest if not a.startswith("-")]
                creates = {"-b", "-B", "-c", "-C"} & set(rest)
                if names and (creates or is_branch(where, names[0])):
                    branch = names[0]


def main():
    data = json.load(sys.stdin)
    command = (data.get("tool_input") or {}).get("command") or ""
    if "push" not in command:
        return
    cwd = data.get("cwd") or os.getcwd()
    try:
        scan(command, cwd, dict(os.environ))
    except ValueError:  # quoting shlex can't parse
        if re.search(r"\bgit\b[^\n]*\bpush\b", command):
            block("couldn't parse this command. Run the `git push` as its own simple command.")
    if needs_ok:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": " ".join(needs_ok),
        }}))


try:
    main()
except SystemExit:
    raise
except Exception as error:  # a crash would exit 1, which lets the push through
    block(f"the hook itself failed ({error!r}).")

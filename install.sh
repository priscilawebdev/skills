#!/bin/bash
# Symlinks this repo to where each agent looks. Safe to rerun; anything it replaces is backed up first.
set -euo pipefail
repo="$(cd "$(dirname "$0")" && pwd)"
backup="$HOME/.agents/backups/skills-$(date +%Y%m%d-%H%M%S)"

link() {
  local from="$repo/$1" to="$HOME/$2"
  if [ -L "$to" ] && [ "$(readlink "$to")" = "$from" ]; then
    echo "ok      ~/$2"
    return
  fi
  if [ -L "$to" ] && [[ "$(readlink "$to")" == "$repo/"* ]]; then
    rm "$to" # our own link, from an older layout
  elif [ -e "$to" ] || [ -L "$to" ]; then
    mkdir -p "$(dirname "$backup/$2")"
    mv "$to" "$backup/$2"
    echo "backup  ~/$2 -> $backup/$2"
  fi
  mkdir -p "$(dirname "$to")"
  ln -s "$from" "$to"
  echo "linked  ~/$2"
}

cd "$repo"

# Shared. ~/.agents/skills is the cross-agent folder; Claude Code only reads its own.
for skill in skills/*; do
  link "$skill" ".agents/$skill"
  link "$skill" ".claude/$skill"
done
link AGENTS.md .claude/CLAUDE.md
if [ -d "$HOME/.codex" ]; then link AGENTS.md .codex/AGENTS.md; fi

# Claude Code only
for path in claude/settings.json claude/statusline.sh claude/hooks/*; do
  link "$path" ".$path"
done

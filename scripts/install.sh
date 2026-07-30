#!/bin/zsh
# kuula bootstrap installer. Idempotent; safe to re-run.
# Usage: ./scripts/install.sh   (from a clone)
set -euo pipefail

say() { print -P "%B[kuula install]%b $1"; }

if [[ "$(uname -sm)" != "Darwin arm64" ]]; then
  say "kuula needs an Apple Silicon Mac. Aborting."
  exit 1
fi

if ! command -v brew >/dev/null; then
  say "Homebrew is required (https://brew.sh). Install it, then re-run."
  exit 1
fi

for pkg in uv ffmpeg; do
  if ! command -v $pkg >/dev/null; then
    say "Installing $pkg..."
    brew install $pkg
  fi
done

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
if [[ -f "$REPO_DIR/pyproject.toml" ]]; then
  say "Installing kuula from $REPO_DIR..."
  uv tool install --python 3.13 --force "$REPO_DIR"
else
  say "Installing kuula from PyPI..."
  uv tool install --python 3.13 kuula
fi

# Claude Code skill, if Claude Code is set up on this machine
if [[ -d "$HOME/.claude" && -d "$REPO_DIR/skills/kuula" ]]; then
  mkdir -p "$HOME/.claude/skills"
  ln -sfn "$REPO_DIR/skills/kuula" "$HOME/.claude/skills/kuula"
  say "Claude Code skill linked to ~/.claude/skills/kuula"
fi

say "Done. Now run:  kuula setup"

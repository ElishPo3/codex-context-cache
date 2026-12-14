#!/usr/bin/env bash
set -euo pipefail

PLATFORM="codex"
SCOPE="global"
PROJECT_PATH="$(pwd)"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --platform) PLATFORM="$2"; shift 2 ;;
    --scope) SCOPE="$2"; shift 2 ;;
    --project) PROJECT_PATH="$2"; shift 2 ;;
    -h|--help)
      echo "Usage: ./install.sh [--platform codex|antigravity|claude|all] [--scope global|project] [--project PATH]"
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLATFORMS_DIR="$REPO_ROOT/platforms"

if [[ ! -d "$PLATFORMS_DIR" ]]; then
  python3 "$REPO_ROOT/scripts/sync.py"
fi

install_for() {
  local plat="$1"
  local dest=""
  case "$plat" in
    codex)
      dest=$([[ "$SCOPE" == "global" ]] && echo "$HOME/.agents/skills" || echo "$PROJECT_PATH/.agents/skills")
      ;;
    antigravity)
      dest=$([[ "$SCOPE" == "global" ]] && echo "$HOME/.gemini/config/skills" || echo "$PROJECT_PATH/.agents/skills")
      ;;
    claude)
      dest=$([[ "$SCOPE" == "global" ]] && echo "$HOME/.claude/skills" || echo "$PROJECT_PATH/.claude/skills")
      ;;
    *)
      echo "Invalid platform: $plat" >&2; exit 1 ;;
  esac

  mkdir -p "$dest"
  for skill in context-cache token-saver; do
    rm -rf "$dest/$skill"
    cp -R "$PLATFORMS_DIR/$plat/$skill" "$dest/$skill"
  done
  echo "[$plat] Installed ($SCOPE) -> $dest"
}

if [[ "$PLATFORM" == "all" ]]; then
  install_for codex
  install_for antigravity
  install_for claude
else
  install_for "$PLATFORM"
fi

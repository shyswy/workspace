#!/usr/bin/env bash
# skills/* 를 에이전트의 skill 폴더에, (대상이 .claude/skills면) adapters/claude-code/agents/*.md 를 그 옆 agents/ 에 링크한다. 같은 이름이 이미 있으면 건너뛴다(덮어쓰지 않는다).
# 사용: scripts/install.sh [--dry-run] [대상 폴더 ...]   (기본 대상: ~/.claude/skills)
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd -P)
DRY=0; TARGETS=()
for a in "$@"; do
  case $a in
    --dry-run) DRY=1 ;;
    -h|--help) sed -n 2,3p "$0"; exit 0 ;;
    *) TARGETS+=("$a") ;;
  esac
done
[ ${#TARGETS[@]} -eq 0 ] && TARGETS=("$HOME/.claude/skills")

linked=0; same=0; skipped=0
for target in "${TARGETS[@]}"; do
  [ $DRY -eq 1 ] || mkdir -p "$target"
  for src in "$ROOT"/skills/*/; do
    name=$(basename "$src"); src=${src%/}; dest=$target/$name
    if [ -L "$dest" ] && [ "$(readlink -f "$dest")" = "$(readlink -f "$src")" ]; then
      same=$((same+1)); echo "same   $dest"
    elif [ -e "$dest" ] || [ -L "$dest" ]; then
      skipped=$((skipped+1)); echo "SKIP   $dest (이미 있음: $(readlink -f "$dest" 2>/dev/null || echo '?'))"
    else
      [ $DRY -eq 1 ] || ln -s "$src" "$dest"
      linked=$((linked+1)); echo "link   $dest -> $src"
    fi
  done
done
# agents: adapters/claude-code/agents/*.md (README 제외) -> 대상이 */.claude/skills 일 때만 그 옆 agents/ (Kiro 등 다른 도구의 agents 폴더는 형식이 달라 건너뛴다)
for target in "${TARGETS[@]}"; do
  case $target in */.claude/skills|*/.claude/skills/) ;; *) echo "skip   agents (Claude Code 대상 아님: $target)"; continue ;; esac
  adest=$(dirname "$target")/agents
  [ $DRY -eq 1 ] || mkdir -p "$adest"
  for src in "$ROOT"/adapters/claude-code/agents/*.md; do
    name=$(basename "$src"); [ "$name" = README.md ] && continue; dest=$adest/$name
    if [ -L "$dest" ] && [ "$(readlink -f "$dest")" = "$(readlink -f "$src")" ]; then
      same=$((same+1)); echo "same   $dest"
    elif [ -e "$dest" ] || [ -L "$dest" ]; then
      skipped=$((skipped+1)); echo "SKIP   $dest (이미 있음)"
    else
      [ $DRY -eq 1 ] || ln -s "$src" "$dest"
      linked=$((linked+1)); echo "link   $dest -> $src"
    fi
  done
done
echo "linked=$linked same=$same skipped=$skipped$([ $DRY -eq 1 ] && echo ' (dry-run)')"

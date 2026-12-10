#!/usr/bin/env bash
# 5분 체험: 임시 폴더에 가짜 작업 공간(그룹 1개, repo 1개, 작업 2개, 지식 노트 1개)을 만들고
# 작업 목록·조율 표·지식 노트 낡음 검사를 돌려 본다. 내 설정(~/.claude 등)은 건드리지 않는다.
# 사용: scripts/demo.sh [--keep]   (--keep: 끝나도 임시 폴더를 지우지 않고 경로를 알려 준다)
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd -P)
KEEP=0; [ "${1:-}" = "--keep" ] && KEEP=1
W=$(mktemp -d "${TMPDIR:-/tmp}/method-demo.XXXXXX")
[ $KEEP -eq 1 ] || trap 'rm -rf "$W"' EXIT
g(){ git -C "$1" -c user.name=demo -c user.email=demo@example.com "${@:2}" >/dev/null; }
say(){ printf '\n\033[1m== %s\033[0m\n' "$1"; }

# 1) 그룹 "shop" 아래 원본 repo "api" (기준 브랜치 main)
R=$W/shop/api; mkdir -p "$R/src"
git init -q -b main "$R"
printf 'def price(x):\n    return x\n' > "$R/src/price.py"; printf 'timeout: 30\n' > "$R/config.yml"
g "$R" add .; g "$R" commit -qm "init"
PLANNED=$(git -C "$R" rev-parse --short HEAD)

# 2) 작업 A: worktree에서 진행 중 (price.py를 고친다)
g "$R" worktree add -q -b feat/discount "$W/wt/discount"
printf 'def price(x, d=0):\n    return x - d\n' > "$W/wt/discount/src/price.py"
g "$W/wt/discount" commit -qam "feat(price): 할인 인자"

# 3) 그사이 main에 다른 사람이 같은 파일을 고친다 (base가 움직임)
printf 'def price(x):\n    return round(x, 2)\n' > "$R/src/price.py"
g "$R" commit -qam "fix(price): 반올림"
printf 'timeout: 60\n' > "$R/config.yml"; g "$R" commit -qam "chore: timeout 60"

# 4) task 폴더 (작업 문서는 git 밖, 그룹 옆)
T=$W/shop/_local/task; mkdir -p "$T/discount" "$T/retry"
cat > "$T/discount/SPEC.md" <<EOF
---
id: discount
title: 가격에 할인 인자 추가
size: S
status: active
repo: api
branch: feat/discount
worktree: $W/wt/discount
base: main
touches: src/price.py
---
EOF
cat > "$T/retry/SPEC.md" <<EOF
---
id: retry
title: 호출 재시도 (나중에)
size: M
status: todo
repo: api
base: main
planned-at: $PLANNED
touches: config.yml, src/price.py
depends: discount
---
EOF

# 5) 지식 노트 (코드 사실 + 맞춰 본 커밋)
K=$W/shop/_local/knowledge; mkdir -p "$K"
cat > "$K/timeout.md" <<EOF
---
kind: note
topic: api 기본 timeout은 몇 초인가?
updated: $(date +%F)
confidence: 확인
repo: api
base: main
verified-at: $PLANNED
sources: config.yml
---
# 30초 (config.yml)
EOF

say "작업 목록 (tasks.py --all)"
python3 -I "$ROOT/scripts/tasks.py" --all "$T"
say "조율 표 (tasks.py --sync): base가 움직였고, 충돌이 나고, 나중 작업 계획이 낡았다"
python3 -I "$ROOT/scripts/tasks.py" --sync "$T" || true
say "지식 노트 낡음 (kb.py --stale): 노트를 쓴 뒤 config.yml이 바뀌었다"
python3 -I "$ROOT/scripts/kb.py" --stale "$W/shop/_local" || true
say "실제로는"
echo "위 표를 보고 에이전트가 skill(task-sync)로 커밋마다 영향을 판단하고 rebase/merge/cherry-pick을 골라 통합한다."
echo "사람은 '할 일'을 말하고, 계획을 승인하고, push·merge만 한다. 시작하려면 README의 '시작하기'."
if [ $KEEP -eq 1 ]; then echo "체험 폴더: $W"; fi

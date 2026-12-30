#!/usr/bin/env bash
# repo 자체 검사. 커밋·push 전에 돌린다 (pre-push hook으로 걸어도 된다).
#  1. AGENTS.md 40줄 이하
#  2. skills/*/SKILL.md frontmatter에 name(폴더 이름과 같음)과 description이 있다
#  3. markdown 상대 링크가 가리키는 파일이 있다, templates/SPEC.md 머리말이 tasks.py와 맞는다, README 두 언어가 실제 repo와 맞는다(doc-check.py)
#  4. 금지어 검사: WS_DENYLIST(한 줄에 정규식 하나, 이 repo 밖의 private 파일)의 패턴이 tracked 파일과 커밋 작성자에 없다
#  5. 원본 보호 hook 테스트
#  6. tasks.py·backlog.py·night.py·kb.py·pages.py 자기 검사, skill 트리거 겹침, 추적 중인 바이트코드
# 사용: WS_DENYLIST=~/path/public-denylist.txt [WS_REQUIRE_NOREPLY=1] scripts/check.sh
#   WS_REQUIRE_NOREPLY=1: 커밋 이메일이 전부 GitHub noreply인지도 본다(공개 repo에 회사 이메일이 남지 않게)
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0; say(){ echo "$1"; }; bad(){ echo "FAIL $1"; fail=1; }

n=$(wc -l < AGENTS.md); [ "$n" -le 40 ] && say "ok   AGENTS.md ${n}줄" || bad "AGENTS.md ${n}줄 (40줄 초과)"

fm=$(python3 -I - <<'EOF'
import glob, os, re
for f in sorted(glob.glob("skills/*/SKILL.md")):
    d = os.path.basename(os.path.dirname(f))
    m = re.match(r"---\n(.*?)\n---\n", open(f, encoding="utf-8").read(), re.S)
    if not m:
        print(f"{f}: frontmatter 없음"); continue
    kv = dict(l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)
    if kv.get("name", "").strip() != d:
        print(f"{f}: name이 폴더 이름({d})과 다름")
    if len(kv.get("description", "").strip()) < 20:
        print(f"{f}: description 없음 또는 너무 짧음")
EOF
)
[ -z "$fm" ] || { bad "skills frontmatter:"; echo "$fm"; }
[ -z "$fm" ] && say "ok   skills frontmatter ($(ls -d skills/*/ | wc -l)개)"

links=$(python3 -I - <<'EOF'
import os, re, subprocess
files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.md"], capture_output=True, text=True).stdout.split()
for f in files:
    text = re.sub(r"```.*?```", "", open(f, encoding="utf-8").read(), flags=re.S)
    for m in re.finditer(r"\]\(([^)#\s]+)(#[^)]*)?\)", text):
        t = m.group(1)
        if re.match(r"^[a-z]+:", t):
            continue
        if not os.path.exists(os.path.join(os.path.dirname(f), t)):
            print(f"{f}: {t}")
EOF
)
[ -z "$links" ] && say "ok   상대 링크" || { bad "깨진 링크:"; echo "$links"; }

spec=$(python3 -I scripts/tasks.py --self-test)
[ -z "$spec" ] && say "ok   SPEC 양식 머리말, 조율 검사" || { bad "SPEC 양식:"; echo "$spec"; }
bl=$(python3 -I scripts/backlog.py --self-test)
[ -z "$bl" ] && say "ok   나중 일 모으기(backlog.py)" || { bad "backlog.py:"; echo "$bl"; }
nl=$(python3 -I scripts/night.py --self-test)
[ -z "$nl" ] && say "ok   밤샘 개선 한도·이어받기·끝 검사(night.py)" || { bad "night.py:"; echo "$nl"; }
note=$(python3 -I scripts/kb.py --self-test)
[ -z "$note" ] && say "ok   NOTE 양식 머리말, 낡음 검사" || { bad "NOTE 양식:"; echo "$note"; }
pg=$(python3 -I scripts/pages.py --self-test)
[ -z "$pg" ] && say "ok   페이지 목차 생성, live 대조" || { bad "pages.py:"; echo "$pg"; }
ov=$(python3 -I scripts/skill-overlap.py skills)
[ -z "$ov" ] && say "ok   skill 트리거 겹침 없음" || { bad "skill 트리거 겹침 (scripts/skill-overlap.py):"; echo "$ov"; }
[ -z "$(git ls-files '*.pyc' '*__pycache__*')" ] && say "ok   바이트코드 추적 안 함" || bad "추적 중인 .pyc/__pycache__"

if [ -n "${WS_DENYLIST:-}" ]; then
  if [ -r "$WS_DENYLIST" ]; then
    pat=$(grep -v '^\s*#' "$WS_DENYLIST" | grep -v '^\s*$' | paste -sd'|')
    [ -n "$pat" ] || { bad "금지어 패턴 0개: $WS_DENYLIST"; pat='$^'; }
    hits=$(git ls-files -co --exclude-standard -z | xargs -0 grep -niIE "$pat" -- 2>/dev/null | head -20)
    authors=$(git log --format='%an <%ae>%n%cn <%ce>' 2>/dev/null | sort -u | grep -iE "$pat")
    [ -z "$hits$authors" ] && say "ok   금지어 0건 (패턴 $(echo "$pat" | tr '|' '\n' | wc -l)개)" || { bad "금지어:"; echo "$hits"; echo "$authors"; }
    if [ "${WS_REQUIRE_NOREPLY:-0}" = 1 ]; then
      other=$(git log --format='%ae%n%ce' 2>/dev/null | sort -u | grep -v 'users.noreply.github.com$')
      [ -z "$other" ] && say "ok   커밋 이메일 noreply" || bad "noreply가 아닌 커밋 이메일: $other"
    fi
  else
    bad "WS_DENYLIST 파일을 읽을 수 없음: $WS_DENYLIST"
  fi
else
  say "skip 금지어 검사 (WS_DENYLIST 없음. 공개 push 전에는 반드시 설정)"
fi

doc=$(python3 -I scripts/doc-check.py --self-test && python3 -I scripts/doc-check.py) && say "ok   README가 실제 repo와 맞음" || { bad "README가 실제와 다름 (scripts/doc-check.py):"; echo "$doc"; }
bash adapters/claude-code/hooks/test-guard.sh >/dev/null && say "ok   hook 테스트" || bad "hook 테스트 (adapters/claude-code/hooks/test-guard.sh)"

exit $fail

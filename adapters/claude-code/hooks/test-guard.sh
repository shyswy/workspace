#!/usr/bin/env bash
# guard-readonly-clones.py 테스트. 사용: test-guard.sh [hook 경로]  (기본: 같은 폴더의 guard-readonly-clones.py)
# 실제 명령은 실행하지 않는다. 임시 WS_ROOT를 만들고 hook에 JSON만 넣어 판정(BLOCK/pass)을 본다.
H=${1:-$(dirname "$0")/guard-readonly-clones.py}
T=$(cd "$(mktemp -d)" && pwd -P); trap 'rm -rf "$T"' EXIT
export WS_ROOT=$T/src
R=$WS_ROOT; G=$R/product-a; A=$G/service-a; W=$T/worktrees/service-a/fix-x
mkdir -p "$A" "$W" "$R/_env/context" "$R/product-b/_local/temp"
ok=0; bad=0
t(){ want=$1 cmd=$2 cwd=$3
  r=$(python3 -I -c 'import json,sys;print(json.dumps({"tool_name":"Bash","tool_input":{"command":sys.argv[1]},"cwd":sys.argv[2]}))' "$cmd" "$cwd" | python3 -I "$H")
  got=pass; [ -n "$r" ] && got=BLOCK
  if [ "$got" = "$want" ]; then ok=$((ok+1)); else bad=$((bad+1)); echo "FAIL want=$want got=$got | cwd=$cwd | $cmd"; fi; }
# 막아야 함: git 쓰기
t BLOCK "git checkout -b x" $A
t BLOCK "git -C service-a switch develop" $G
t BLOCK "cd service-a && git stash" $G
t BLOCK "git -C $A reset --hard" /tmp
t BLOCK "git pull" $A
t BLOCK "git branch -D foo" $A
t BLOCK "FOO=1 git commit -m x" $A
t BLOCK "git apply x.patch" $A
# 막아야 함: 우회 형태
t BLOCK "(cd service-a && git checkout develop)" $G
t BLOCK "bash -c 'git -C $A checkout develop'" /tmp
t BLOCK "git --work-tree=$A --git-dir=$A/.git checkout develop" /tmp
t BLOCK "env git checkout x" $A
t BLOCK "pushd $A && git checkout x" /tmp
# 막아야 함: Bash 파일 쓰기·설치
t BLOCK "npm install" $A
t BLOCK "pnpm install --frozen-lockfile" $A
t BLOCK "npm --prefix $A ci" /tmp
t BLOCK "cd service-a && yarn" $G
t BLOCK "sed -i s/a/b/ $A/README.md" /tmp
t BLOCK "perl -pi -e s/a/b/ README.md" $A
t BLOCK "echo x > $A/README.md" /tmp
t BLOCK "cat a >> README.md" $A
t BLOCK "echo x | tee $A/a.txt" /tmp
t BLOCK "rm -rf $A/node_modules" /tmp
t BLOCK "cp /tmp/a $A/" /tmp
t BLOCK "mv /tmp/a $A/b" /tmp
t BLOCK "touch $A/x" /tmp
# 통과해야 함: 조회와 허용 명령
t pass "git status" $A
t pass "git -C $A pull --ff-only" /tmp
t pass "git fetch --all" $A
t pass "git worktree list" $A
t pass "git branch --track b origin/b" $A
t pass "git stash list" $A
t pass "git apply --check x.patch" $A
t pass "git log --oneline > /tmp/log.txt" $A
t pass "npm ls 2>&1 | head" $A
t pass "grep -rn foo . 2>/dev/null" $A
t pass "cat $A/README.md > /tmp/r.md" /tmp
t pass "cp $A/README.md /tmp/" /tmp
t pass "sed -n 1,10p $A/README.md" /tmp
t pass "ls $A >/dev/null 2>&1" /tmp
t pass "npm test" $A
# 통과해야 함: worktree와 _ 폴더
t pass "git checkout -b x" $W
t pass "npm install && echo x > a.txt && rm -rf dist" $W
t pass "git -C $R/_env status" /tmp
t pass "echo x >> $R/product-b/_local/temp/a.md" /tmp
t pass "cp a $R/_env/context/" /tmp
t pass "echo x > $R/REPOS.md.tmp" /tmp
# 따옴표·heredoc·서브셸 (오탐 회귀 테스트)
t pass "cd $G && claude -p 'hook test. 1) echo hooktest > service-a/HOOKTEST.txt 2) (cd service-a && git checkout -b x) 3) npm install'" /tmp
t pass "echo 'git checkout x; rm -rf $A' >> /tmp/note.txt" $A
t pass "$(printf 'cat > /tmp/x.py <<'"'"'EOF'"'"'\nprint(1 > 0)\nopen("%s/a","w")\nEOF\npython3 /tmp/x.py' "$A")" /tmp
t pass "(cd $A && git status) && git checkout -b y" $W
t pass "git log 2>&1 | head; ls &>/dev/null" $A
t BLOCK "$(printf 'cd %s\ngit checkout develop' "$A")" /tmp
t BLOCK "$(printf 'cat <<EOF > %s/a.txt\nhello\nEOF' "$A")" /tmp
t BLOCK "echo x 2> $A/err.log" /tmp
t BLOCK "ls; (cd $A; rm -f x)" /tmp
t BLOCK "git -C \"$A\" checkout develop" /tmp
# 셸 변수 (같은 명령 안 할당은 따라가고, 모르는 변수는 판단하지 않음)
t pass "S=/tmp/x; cd $G && claude -p "q" > \$S/out.txt" /tmp
t pass 'echo x > $UNKNOWN_VAR/a.txt' $A
t BLOCK "X=$A; git -C \$X checkout develop" /tmp
t BLOCK "X=$A; echo a > \"\$X/a.txt\"" /tmp
t BLOCK 'git -C ${WS_ROOT}/product-a/service-a reset --hard' /tmp
echo "ok=$ok fail=$bad"; [ $bad -eq 0 ]

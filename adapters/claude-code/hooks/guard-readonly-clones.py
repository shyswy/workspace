#!/usr/bin/env python3
"""Claude Code PreToolUse(Bash) hook: 원본 clone(<WS_ROOT>/<그룹>/<repo>)을 Bash로 바꾸는 명령을 막는다.

설정 (환경변수, hook 명령 앞에 붙인다):
- WS_ROOT: 원본 clone을 두는 루트. 기본 ~/work (README·프로필 예시와 같다). 구조는 <WS_ROOT>/<그룹>/<repo>.
- WS_WORKTREE_HINT: 막을 때 안내할 작업 폴더 위치 (예: "~/worktrees/<repo>/<작업>"). 없으면 "worktree".

- 원본 clone = <WS_ROOT>/<그룹>/<repo> 와 그 하위. 그룹이나 repo 이름이 `_` 또는 `.`로 시작하면 제외 (_env, _local 등 개인 문서 폴더).
- 막는 것:
  1. git 쓰기: 작업 트리나 브랜치를 바꾸는 명령 (BLOCK 목록, pull은 --ff-only 없을 때, branch는 -D/-m/-M/-c/-C/-f)
  2. 파일 쓰기: `>`/`>>` 리다이렉트 대상, sed/perl -i, tee·rm·touch 등의 인자, cp·mv 등의 마지막 인자
  3. 패키지 설치: npm/pnpm/yarn install·ci·add 등 (현재 폴더나 --prefix가 원본일 때)
- 허용: 조회(status/log/diff/show/branch 목록 등), fetch, pull --ff-only, worktree add/list/prune/remove,
        branch --track/-u/-d, apply --check, 원본을 읽어서 밖으로 쓰기, npm test 같은 실행.
- 명령은 셸 규칙대로 나눈다: 따옴표 안은 한 덩어리, heredoc 본문은 데이터라 뺀다, `( … )` 안의 cd는 괄호가 닫히면 되돌린다.
  `pushd`, `bash -c '…'`, `env git`, `--work-tree=`/`--git-dir=`도 해석한다.
- 해석에 실패하면 막지 않는다 (fail-open). 파일 수정 도구(Edit/Write)는 settings의 permissions.deny로 따로 막는다.
- 테스트: test-guard.sh
"""
import json, os, re, shlex, sys

ROOT = os.path.realpath(os.path.expanduser(os.environ.get("WS_ROOT", "~/work"))).rstrip("/")
ORIGINAL_RE = re.compile(r"^" + re.escape(ROOT) + r"/([^/_.][^/]*)/([^/_.][^/]*)(/|$)")
HINT = os.environ.get("WS_WORKTREE_HINT", "worktree")
BLOCK = {
    "checkout", "switch", "commit", "merge", "rebase", "reset", "revert", "cherry-pick",
    "stash", "am", "apply", "restore", "clean", "rm", "mv", "push", "submodule",
}
BRANCH_BAD = {"-D", "-m", "-M", "-c", "-C", "-f", "--force", "--move", "--copy"}
PREFIX = {"env", "command", "exec", "nohup", "time", "builtin"}
SHELLS = {"bash", "sh", "zsh", "dash"}
CD = {"cd", "pushd"}
WRITE_ANY = {"rm", "rmdir", "touch", "mkdir", "chmod", "chown", "truncate", "tee", "unlink", "shred"}
WRITE_DEST = {"cp", "mv", "install", "ln", "rsync"}  # 마지막 인자만 쓰기 대상
INPLACE = {"sed", "perl"}
PKG = {"npm", "pnpm", "yarn"}
PKG_WRITE = {"install", "i", "ci", "add", "update", "up", "upgrade", "remove", "rm", "uninstall", "un", "link", "dedupe", "prune"}
OPCHARS = "();<>|&\n"
OP_RE = re.compile(r"&&|\|\||>>|&>|>&|>\||\|&|[;|&()<>\n]")
SEPS = {"&&", "||", ";", "|", "|&", "&", "\n"}
REDIRS = {">", ">>", "&>", ">|"}
HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


VARS = {}  # 같은 명령 안에서 정한 셸 변수 (A=~/src/... ; git -C $A ...)
VAR_RE = re.compile(r"\$(\{)?([A-Za-z_][A-Za-z0-9_]*)(?(1)\})")


def expand(text):
    return VAR_RE.sub(lambda m: VARS.get(m.group(2), os.environ.get(m.group(2), m.group(0))), text)


def resolve(path, base):
    """경로를 절대 경로로 바꾼다. 풀 수 없는 $변수나 `…`가 남으면 None (판단하지 않음)."""
    path = os.path.expanduser(expand(path))
    if "$" in path or "`" in path:
        return None
    if not os.path.isabs(path):
        if base is None:
            return None
        path = os.path.join(base, path)
    return os.path.realpath(path)


def is_original(path):
    return path is not None and bool(ORIGINAL_RE.match(path + "/"))


def strip_heredocs(command):
    """heredoc 본문(<<EOF ... EOF)은 명령이 아니라 데이터라서 뺀다."""
    out, pos = [], 0
    while True:
        m = HEREDOC_RE.search(command, pos)
        nl = command.find("\n", m.end()) if m else -1
        if not m or nl == -1:
            out.append(command[pos:])
            return "".join(out)
        out.append(command[pos:nl + 1])
        end = re.compile(r"^\s*" + re.escape(m.group(2)) + r"\s*$", re.M).search(command, nl + 1)
        if not end:
            return "".join(out)
        pos = end.end()


def tokenize(command):
    """셸 규칙대로 나눈다: 따옴표 안은 한 토큰, 연산자(&&, ;, |, >, ( ) 등)는 따로."""
    lex = shlex.shlex(strip_heredocs(command), posix=True, punctuation_chars=OPCHARS)
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    toks = []
    for t in lex:
        if t and set(t) <= set(OPCHARS):
            toks.extend(OP_RE.findall(t))
        else:
            toks.append(t)
    return toks


def check(command, cwd, depth=0):
    try:
        toks = tokenize(command)
    except ValueError:
        return None  # 따옴표가 안 맞는 등 해석 실패: fail-open
    cur, stack, seg = cwd, [], []
    for tok in toks + ["\n"]:
        if tok == "(":
            stack.append(cur)
        elif tok in SEPS or tok == ")":
            hit, cur = check_segment(seg, cur, depth)
            if hit:
                return hit
            seg = []
            if tok == ")" and stack:
                cur = stack.pop()
        else:
            seg.append(tok)
    return None


def split_redirects(toks, cur):
    """리다이렉트를 떼어낸다. 원본으로 쓰는 리다이렉트가 있으면 그 경로를 돌려준다."""
    words, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t in REDIRS:
            if i + 1 < len(toks):
                dest = resolve(toks[i + 1], cur)
                if toks[i + 1] != "/dev/null" and is_original(dest):
                    return words, dest
            i += 2
        elif t in (">&", "<"):
            i += 2  # 2>&1 같은 fd 복제, 입력 리다이렉트
        elif t.isdigit() and i + 1 < len(toks) and toks[i + 1] in REDIRS | {">&"}:
            i += 1  # 2> 의 fd 번호
        else:
            words.append(t)
            i += 1
    return words, None


def check_segment(toks, cur, depth):
    """명령 하나를 본다. (막을 이유 또는 None, 바뀐 현재 폴더)를 돌려준다."""
    toks, redir = split_redirects([t for t in toks if t not in ("{", "}")], cur)
    if redir:
        return f"리다이렉트 > {redir}", cur
    assigns = []
    while toks and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[0]) or toks[0] in PREFIX):
        if "=" in toks[0]:
            assigns.append(toks[0].split("=", 1))
        toks = toks[1:]  # FOO=1 git ..., env git ...
    if not toks:
        for k, v in assigns:  # 할당만 있는 명령이면 이후 명령에서 쓰도록 기억한다
            VARS[k] = os.path.expanduser(expand(v))
        return None, cur
    cmd, args = os.path.basename(toks[0]), toks[1:]
    paths = [a for a in args if not a.startswith("-")]

    if cmd in CD:
        return None, ((resolve(args[0], cur) or cur) if args else cur)
    if cmd in SHELLS and "-c" in args[:-1] and depth < 3:
        return check(args[args.index("-c") + 1], cur, depth + 1), cur
    if cmd in WRITE_ANY:
        targets = paths
    elif cmd in WRITE_DEST:
        targets = paths[-1:]
    elif cmd in INPLACE and any(a.startswith("-i") or a.startswith("--in-place") or a == "-pi" for a in args):
        targets = paths
    else:
        targets = None
    if targets is not None:
        for a in targets:
            if is_original(resolve(a, cur)):
                return f"{cmd} (대상: {resolve(a, cur)})", cur
        return None, cur
    if cmd in PKG:
        target, rest, j = cur, [], 0
        while j < len(args):
            if args[j] in ("--prefix", "-C", "--dir", "--cwd") and j + 1 < len(args):
                target = resolve(args[j + 1], cur) or cur
                j += 2
                continue
            if not args[j].startswith("-"):
                rest.append(args[j])
            j += 1
        sub = rest[0] if rest else ("install" if cmd == "yarn" else "")
        if sub in PKG_WRITE and is_original(target):
            return f"{cmd} {sub} (대상: {target})", cur
        return None, cur
    if cmd != "git":
        return None, cur
    return check_git(toks, cur), cur


def check_git(toks, cur):
    target, i = cur, 1
    while i < len(toks) and toks[i].startswith("-"):
        opt = toks[i]
        if opt == "-C" and i + 1 < len(toks):
            target = resolve(toks[i + 1], target)
            i += 2
        elif opt.startswith(("--work-tree=", "--git-dir=")) or (opt in ("--work-tree", "--git-dir") and i + 1 < len(toks)):
            val = opt.split("=", 1)[1] if "=" in opt else toks[i + 1]
            p = resolve(val, target)
            target = os.path.dirname(p) if p and p.endswith("/.git") else p
            i += 1 if "=" in opt else 2
        elif opt in ("-c", "--namespace") and i + 1 < len(toks):
            i += 2
        else:
            i += 1
    if i >= len(toks) or not is_original(target):
        return None
    sub, args = toks[i], toks[i + 1:]
    if sub == "stash" and args[:1] in (["list"], ["show"]):
        return None
    if sub == "apply" and ("--check" in args or "--stat" in args):
        return None
    if sub in BLOCK or (sub == "pull" and "--ff-only" not in args) or (sub == "branch" and any(a in BRANCH_BAD for a in args)):
        return f"git {sub} (대상: {target})"
    return None


def main():
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") != "Bash":
            return 0
        cmd = (data.get("tool_input") or {}).get("command") or ""
        cwd = data.get("cwd") or os.getcwd()
        VARS.clear()
        hit = check(cmd, os.path.realpath(cwd))
    except Exception:
        return 0  # fail-open
    if hit:
        reason = (
            f"원본 clone은 읽기 전용이라 막았어: {hit}. "
            f"수정·브랜치 작업은 작업 폴더({HINT})에서 해. "
            "원본에서 허용되는 건 조회, fetch, pull --ff-only, worktree 관리, branch --track/-d야. "
            "원본 파일을 Bash로 쓰거나 설치를 돌리는 것도 막혀 있어."
        )
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

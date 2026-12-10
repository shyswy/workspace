#!/usr/bin/env python3
"""SessionStart hook: 지금 폴더(worktree)에 맞는 작업이 있으면 상태를 몇 줄로 세션에 넣는다 (읽기만, 네트워크 없음).

등록 예 (~/.claude/settings.json → hooks.SessionStart[].hooks[]):
  {"type": "command", "command": "python3 -I <방법론 repo>/adapters/claude-code/hooks/session-task-status.py <task-root> [<task-root> ...]"}
<task-root>는 tasks.py와 같다(셸 glob 가능). 맞는 작업이 없으면 아무것도 출력하지 않는다.
"""
import importlib.util
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True  # 공개 repo에 __pycache__를 만들지 않게
HERE = os.path.dirname(os.path.realpath(__file__))
spec = importlib.util.spec_from_file_location("tasks", os.path.join(HERE, "..", "..", "..", "scripts", "tasks.py"))
tasks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tasks)


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=5)
    return r.stdout.strip() if r.returncode == 0 else ""


def next_steps(path, n=3):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return []
    m = re.search(r"^#+\s*다음[^\n]*\n(.*?)(?=^#+\s|\Z)", text, re.S | re.M)
    body = m.group(1) if m else ""
    return [l.strip() for l in body.splitlines() if re.match(r"\s*([-*]|\d+\.)\s+", l)][:n]


def main(argv):
    roots = [os.path.expanduser(a) for a in argv]
    if not roots:
        return 0
    cwd = os.getcwd()
    top = git(cwd, "rev-parse", "--show-toplevel") or cwd
    here = os.path.realpath(top)
    found, _ = tasks.collect(roots)
    match = [t for t in found
             if t["fm"].get("worktree") and os.path.realpath(os.path.expanduser(t["fm"]["worktree"])) == here
             and t["fm"].get("status") in tasks.LIVE]
    if not match:
        return 0
    t = match[0]
    fm, d = t["fm"], t["dir"]
    home = os.path.expanduser("~")
    rel = lambda p: "~/" + os.path.relpath(p, home) if p.startswith(home) else p
    print(f"[작업 상태] {t['group']}/{fm['id']} ({fm.get('status')}, {fm.get('size', '?')}) — {fm.get('title', '')}")
    files = [f for f in ("SPEC.md", "README.md", "handoff.md", "HANDOFF.md", "RESUME.md", "REPORT.md") if os.path.isfile(os.path.join(d, f))]
    print(f"- 작업 폴더: {rel(d)} ({', '.join(files)})")
    base = tasks.base_ref(top, fm.get("base") or "main")
    if base:
        behind = git(top, "rev-list", "--count", f"HEAD..{base}") or "?"
        ahead = git(top, "rev-list", "--count", f"{base}..HEAD") or "?"
        dirty = len(git(top, "status", "--porcelain").splitlines())
        msg = f"- git: {base}보다 {ahead}개 앞, {behind}개 뒤(마지막 fetch 기준), 미커밋 {dirty}개"
        if behind not in ("0", "?"):
            msg += " → 이어가기 전에 task-sync로 영향 확인"
        print(msg)
    for name in ("handoff.md", "HANDOFF.md", "RESUME.md"):  # 대문자·RESUME.md: 옛 형식 인계 파일도 읽는다
        steps = next_steps(os.path.join(d, name))
        if steps:
            print(f"- {name} 다음 할 일: " + " / ".join(s.lstrip('-*0123456789. ') for s in steps))
            break
    print("- 이어서 하려면 task-start(이어가기). 상태값은 skill만 바꾼다.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:  # hook이 세션 시작을 막지 않게
        print(f"[작업 상태] hook 오류(무시해도 됨): {e}", file=sys.stderr)
        sys.exit(0)

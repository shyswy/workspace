#!/usr/bin/env python3
"""지식 노트(머리말 `kind: note`, 양식 templates/NOTE.md)의 색인과 낡음 검사. 읽기만 한다(--fetch 빼고).

사용:
  python3 -I kb.py <root> [<root> ...]            # 색인: 주제, 갱신일, 확신, 낡음 표시
  python3 -I kb.py --stale <root> ...             # 낡은 것만 (exit 0: 있음, 1: 없음)
  python3 -I kb.py --find <단어> <root> ...        # 주제·본문에 단어가 있는 노트 (대소문자 무시)
  python3 -I kb.py --days 120 ...                 # 이 날수보다 오래 안 고친 노트를 "오래됨"으로 (기본 180)
  python3 -I kb.py --fetch ...                    # 검사 전에 repo마다 git fetch
  python3 -I kb.py --self-test
<root>는 노트가 들어 있는 폴더다(하위 폴더까지 본다, 셸 glob 가능: ~/work/*/_local).
낡음:
  코드  repo·verified-at·sources(repo 안 경로)가 있고, verified-at 뒤 origin/<base>에서 그 경로를 바꾼 커밋이 있다
  오래됨 updated가 --days보다 오래됐다
  확인  confidence가 "확인 필요"
repo는 노트가 `<그룹>/_local/...`(또는 `_reference/...`) 아래면 `<그룹>/<repo>` 원본 clone에서 찾는다.
머리말이 없는 .md는 세기만 한다(지식 노트로 만들 후보).
"""
import datetime
import os
import re
import subprocess
import sys
import tempfile

LOCAL_DIRS = ("_reference", "_local")
SKIP_DIRS = {"task", ".git", "node_modules", "__pycache__"}  # task 폴더는 작업 기록이라 지식 색인에서 뺀다


def parse(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    out = {}
    for line in m.group(1).splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        k, v = line.split(":", 1)
        out[k.strip()] = re.sub(r"(^|\s+)#.*$", "", v).strip()
    return out


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def group_dir(path):
    parts = os.path.normpath(path).split(os.sep)
    for i in range(len(parts) - 1, 0, -1):
        if parts[i] in LOCAL_DIRS:
            return os.sep.join(parts[:i])
    return None


def walk(roots):
    notes, plain = [], 0
    for root in roots:
        for d, dirs, files in os.walk(root):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for f in sorted(files):
                if not f.endswith(".md"):
                    continue
                p = os.path.join(d, f)
                try:
                    text = open(p, encoding="utf-8").read()
                except (OSError, UnicodeDecodeError):
                    continue
                fm = parse(text)
                if fm is None or fm.get("kind") != "note":
                    plain += 1
                    continue
                notes.append({"path": p, "fm": fm, "text": text})
    return notes, plain


def stale(n, days, today):
    fm, why = n["fm"], []
    try:
        age = (today - datetime.date.fromisoformat(fm.get("updated", ""))).days
        if age > days:
            why.append(f"오래됨 {age}일")
    except ValueError:
        why.append("오래됨 updated 없음")
    if fm.get("confidence", "").replace(" ", "") == "확인필요":
        why.append("확인 필요")
    repo_name, at = fm.get("repo"), fm.get("verified-at")
    paths = [s.strip() for s in fm.get("sources", "").split(",") if s.strip() and not re.match(r"^[a-z]+:", s.strip())]
    if repo_name and at and paths:
        g = group_dir(n["path"])
        repo = os.path.join(g, repo_name) if g else None
        if not repo or not os.path.exists(os.path.join(repo, ".git")):
            why.append(f"코드 확인불가 (repo `{repo_name}` 원본 clone 없음)")
        else:
            base = fm.get("base") or "main"
            ref = next((r for r in (f"origin/{base}", base) if git(repo, "rev-parse", "--verify", "-q", r)[0] == 0), None)
            if ref is None or git(repo, "rev-parse", "--verify", "-q", at + "^{commit}")[0] != 0:
                why.append(f"코드 확인불가 (base `{base}` 또는 verified-at `{at}` 없음, fetch 필요?)")
            else:
                hit = git(repo, "log", "--format=%h %s", f"{at}..{ref}", "--", *paths)[1].splitlines()
                if hit:
                    why.append(f"코드 {len(hit)}커밋 바뀜: " + "; ".join(hit[:3]) + (" …" if len(hit) > 3 else ""))
    return why


def fetch(notes):
    seen = set()
    for n in notes:
        g, r = group_dir(n["path"]), n["fm"].get("repo")
        if g and r and (g, r) not in seen and os.path.exists(os.path.join(g, r, ".git")):
            seen.add((g, r))
            subprocess.run(["git", "-C", os.path.join(g, r), "fetch", "-q", "origin"], capture_output=True, timeout=60)


def self_test():
    here = os.path.dirname(os.path.realpath(__file__))
    fm = parse(open(os.path.join(here, "..", "templates", "NOTE.md"), encoding="utf-8").read())
    need = ["kind", "topic", "updated", "confidence", "repo", "base", "verified-at", "sources", "from-task"]
    if not fm or fm.get("kind") != "note" or any(k not in fm for k in need):
        print("templates/NOTE.md 머리말이 kb.py와 맞지 않음")
        return 1
    with tempfile.TemporaryDirectory() as d:
        repo = os.path.join(d, "grp", "r")
        os.makedirs(repo)
        def g(*a):
            subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
        g("init", "-q", "-b", "main")
        open(os.path.join(repo, "a.txt"), "w").write("1\n")
        g("add", "."); g("commit", "-qm", "one")
        first = git(repo, "rev-parse", "--short", "HEAD")[1]
        open(os.path.join(repo, "a.txt"), "w").write("2\n")
        g("commit", "-qam", "two")
        kd = os.path.join(d, "grp", "_local", "knowledge")
        os.makedirs(kd)
        today = datetime.date.today().isoformat()
        open(os.path.join(kd, "n.md"), "w").write(
            f"---\nkind: note\ntopic: t\nupdated: {today}\nconfidence: 확인\nrepo: r\nbase: main\nverified-at: {first}\nsources: a.txt\n---\n")
        notes, _ = walk([os.path.join(d, "grp", "_local")])
        why = stale(notes[0], 180, datetime.date.today()) if notes else []
        if not any(w.startswith("코드 1커밋") for w in why):
            print(f"kb.py 낡음 검사 실패: {why}")
            return 1
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    mode, word, days, do_fetch, roots = "index", None, 180, False, []
    it = iter(argv)
    for a in it:
        if a == "--stale":
            mode = "stale"
        elif a == "--find":
            mode, word = "find", (next(it, "") or "").lower()
        elif a == "--days":
            days = int(next(it, "180"))
        elif a == "--fetch":
            do_fetch = True
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        elif a.startswith("-"):
            print(f"모르는 옵션: {a}\n" + __doc__, file=sys.stderr)
            return 2
        else:
            roots.append(os.path.expanduser(a))
    if not roots:
        print(__doc__)
        return 2
    notes, plain = walk(roots)
    if do_fetch:
        fetch(notes)
    today = datetime.date.today()
    home = os.path.expanduser("~")
    rows = []
    for n in notes:
        if mode == "find" and word not in n["text"].lower():
            continue
        why = stale(n, days, today)
        if mode == "stale" and not why:
            continue
        rel = "~/" + os.path.relpath(n["path"], home) if n["path"].startswith(home) else n["path"]
        rows.append((n["fm"].get("topic", ""), n["fm"].get("updated", ""), n["fm"].get("confidence", ""),
                     " · ".join(why) or "-", rel))
    print("| 주제 | 갱신 | 확신 | 낡음 | 파일 |")
    print("|---|---|---|---|---|")
    for r in sorted(rows, key=lambda r: r[1], reverse=True):
        print("| " + " | ".join(r) + " |")
    print(f"\n지식 노트 {len(rows)}개" + (f" (전체 {len(notes)}개)" if mode != "index" else "")
          + f". 머리말 없는 md {plain}개 (task 폴더 제외, 노트로 만들 후보)")
    if mode == "stale":
        return 0 if rows else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

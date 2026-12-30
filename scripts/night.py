#!/usr/bin/env python3
"""밤샘 개선(night-loop skill)의 기계 판단. 시간·반복 한도, 이어받기, 끝 검사를 에이전트의 느낌이 아니라 파일과 git으로 정한다.

사용:
  python3 -I night.py init <실행 폴더> --until HH:MM [--repo <worktree> --base origin/main] [--profile <파일>]
                      [--backlog <backlog.py --json 결과>] [--max-branches 5] [--max-open 8] [--max-lines 400] [--wrap 60]
      실행 폴더에 run.json(상태), LEDGER.md(할 일 판정표), log.jsonl(시도 기록)을 만들고 주인 번호를 찍는다.
      같은 부모 아래 지난 실행에서 남은 일(결정 필요·막힘·나중)을 이어 넣고, 아직 머지 안 된 밤 브랜치가 --max-open에 차면 새 브랜치를 줄인다
  python3 -I night.py check <실행 폴더> --owner <번호>
      다음 일을 시작하기 전마다. GO(종료 코드 0) / WRAP(3, 새 일 금지·마무리) / STOP(4, 바로 멈춤)
  python3 -I night.py note <실행 폴더> --owner <번호> --item <이름> --result kept|retry|dropped|blocked [--branch B] [--text "한 줄"]
      시도 하나가 끝날 때마다. 같은 항목 retry 2번이면 버리라고 알린다
  python3 -I night.py take <실행 폴더>            # 죽은 실행을 이어받는다. 새 주인 번호를 찍고, 옛 세션은 다음 check에서 STOP
  python3 -I night.py stale <실행 폴더의 부모> ... [--minutes 90]
      끝나지 않았는데 신호가 끊긴 실행을 찍는다. 있으면 0, 없으면 1 (예약 실행의 사전 검사용)
  python3 -I night.py audit <실행 폴더>           # 끝 검사 표. 고칠 것이 있으면 1
  python3 -I night.py finish <실행 폴더> --owner <번호>   # audit을 통과하고 MORNING.md가 있어야 끝난다
  python3 -I night.py --self-test
사람이 멈추려면 실행 폴더에 STOP 파일을 만든다(내용은 까닭).
repo가 없는 실행(git이 아닌 폴더)은 사본에서 고치고 patches/ 에 남긴다. git 검사는 건너뛴다.
"""
import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid

VERDICTS = ["함", "이미 됨", "안 맞음", "결정 필요", "막힘", "나중"]
RESULTS = ["kept", "retry", "dropped", "blocked"]
RETRY_MAX = 2      # 같은 항목을 다시 고치는 횟수. 넘으면 버리고 다음(agents/README.md R1과 같은 값)
IDLE_MAX = 4       # 남긴 것 없이 이어진 시도 수. 넘으면 헛도는 것으로 본다
TESTS = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+$|[._-](test|spec)\.[^/]+$")
HEAD = "| 번호 | 출처 | 내용 | 판정 | 까닭·근거 | 브랜치 |"


def now():
    return datetime.datetime.now().replace(microsecond=0)


def stamp(t):
    return t.isoformat()


def parse(s):
    return datetime.datetime.fromisoformat(s)


def load(d):
    with open(os.path.join(d, "run.json"), encoding="utf-8") as f:
        return json.load(f)


def save(d, run):
    tmp = os.path.join(d, "run.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(run, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(d, "run.json"))


def notes(d):
    p = os.path.join(d, "log.jsonl")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def cell(s):
    return " ".join(str(s).split()).replace("|", "/")


def ledger(d):
    """LEDGER.md의 줄들. 칸 안의 | 는 쓰지 않는다."""
    p, out = os.path.join(d, "LEDGER.md"), []
    if not os.path.exists(p):
        return out
    with open(p, encoding="utf-8") as f:
        for line in f:
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if line.startswith("|") and c[0] not in ("번호", "") and not set(c[0]) <= set("-: "):
                out.append((c + [""] * 6)[:6])
    return out


def deadline(until, start):
    h, m = (int(x) for x in until.split(":"))
    t = start.replace(hour=h, minute=m, second=0)
    return t if t > start else t + datetime.timedelta(days=1)


def earlier(d):
    """같은 부모 아래 지난 실행들, 옛것부터."""
    runs = [os.path.dirname(p) for p in glob.glob(os.path.join(os.path.dirname(d), "*", "run.json"))]
    return sorted((x for x in runs if x != d), key=lambda x: load(x)["start"])


def still_open(repo, base, runs):
    names = {n["branch"] for x in runs for n in notes(x) if n["result"] == "kept" and n.get("branch")}
    return sorted(b for b in names if git(repo, "rev-parse", "--verify", b + "^{commit}")[0] == 0
                  and any(line.startswith("+") for line in git(repo, "cherry", base, b)[1].splitlines()))


def init(a):
    d = os.path.abspath(a.dir)
    if os.path.exists(os.path.join(d, "run.json")):
        return 2, f"이미 있는 실행: {d} (이어가려면 take)"
    base = ""
    if a.repo:
        code, dirty = git(a.repo, "status", "--porcelain", "--untracked-files=no")
        if code or dirty:
            return 2, f"작업 폴더가 git이 아니거나 커밋 안 한 변경이 있다: {a.repo}\n{dirty}"
        code, base = git(a.repo, "rev-parse", "--verify", a.base + "^{commit}")
        if code:
            return 2, f"기준이 없다: {a.base}"
    rows = []
    if a.backlog:
        with open(a.backlog, encoding="utf-8") as f:
            rows = json.load(f)
    runs = earlier(d)
    seen = {cell(r.get("text", "")) for r in rows}
    if runs:
        rows += [{"where": f"지난 실행 {os.path.basename(runs[-1])} {no}번({verdict})", "text": text}
                 for no, _, text, verdict, _, _ in ledger(runs[-1]) if verdict in ("결정 필요", "막힘", "나중") and text not in seen]
    opened = still_open(a.repo, a.base, runs) if a.repo else []
    os.makedirs(d, exist_ok=True)
    t = now()
    end = deadline(a.until, t)
    if end - datetime.timedelta(minutes=a.wrap) <= t:
        return 2, f"끝나는 시각까지 {a.wrap}분이 안 남았다: {stamp(end)}"
    run = {"owner": uuid.uuid4().hex[:8], "start": stamp(t), "end": stamp(end), "wrap": a.wrap, "beat": stamp(t),
           "repo": os.path.abspath(a.repo) if a.repo else "", "base": a.base if a.repo else "", "base_commit": base,
           "profile": a.profile or "", "max_branches": max(0, min(a.max_branches, a.max_open - len(opened))), "open": opened, "max_lines": a.max_lines, "status": "running", "takes": 0}
    save(d, run)
    with open(os.path.join(d, "LEDGER.md"), "w", encoding="utf-8") as f:
        f.write("# 할 일 판정표\n\n> 모든 줄에 판정과 까닭을 채운다: " + " / ".join(VERDICTS)
                + "\n> `함`은 브랜치도 채운다. 밤에 새로 찾은 것은 N1부터 이어 적는다. 칸 안에 세로줄을 쓰지 않는다.\n\n"
                + HEAD + "\n|---|---|---|---|---|---|\n")
        for i, r in enumerate(rows, 1):
            f.write(f"| {i} | {cell(r.get('where', ''))} | {cell(r.get('text', ''))} |  |  |  |\n")
    return 0, f"주인 {run['owner']}\n끝 {run['end']} (마무리 시작 {stamp(end - datetime.timedelta(minutes=a.wrap))})\n옮긴 할 일 {len(rows)}개\n아직 안 머지된 밤 브랜치 {len(opened)}개, 새 브랜치 {run['max_branches']}개까지"


def judge(d, run, owner, t):
    if os.path.exists(os.path.join(d, "STOP")):
        with open(os.path.join(d, "STOP"), encoding="utf-8") as f:
            return 4, "STOP 사람이 멈췄다: " + (f.read().strip() or "까닭 없음")
    if run["status"] != "running":
        return 4, "STOP 이미 끝난 실행"
    if owner != run["owner"]:
        return 4, "STOP 다른 세션이 이어받았다. 아무것도 쓰지 말고 끝낸다"
    end, log = parse(run["end"]), notes(d)
    if t >= end:
        return 3, "WRAP 끝나는 시각이 지났다. 지금 있는 것만 정리한다"
    if t >= end - datetime.timedelta(minutes=run["wrap"]):
        return 3, "WRAP 마무리할 시간"
    tail = log[-IDLE_MAX:]
    if len(tail) == IDLE_MAX and not any(n["result"] == "kept" for n in tail):
        return 3, f"WRAP 최근 {IDLE_MAX}번 동안 남긴 것이 없다"
    used = sorted({n["branch"] for n in log if n["result"] == "kept" and n.get("branch")})
    left = int((end - t).total_seconds() // 60) - run["wrap"]
    msg = f"GO 마무리까지 {left}분, 브랜치 {len(used)}/{run['max_branches']}"
    if len(used) >= run["max_branches"]:
        msg += " (새 브랜치는 그만. 지금 브랜치를 다듬거나 마무리)"
    return 0, msg


def check(a):
    run = load(a.dir)
    code, msg = judge(a.dir, run, a.owner, now())
    if code != 4:
        run["beat"] = stamp(now())
        save(a.dir, run)
    return code, msg


def note(a):
    run = load(a.dir)
    if a.owner != run["owner"]:
        return 4, "STOP 다른 세션이 이어받았다"
    line = {"at": stamp(now()), "item": a.item, "result": a.result, "branch": a.branch or "", "text": a.text or ""}
    with open(os.path.join(a.dir, "log.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    run["beat"] = line["at"]
    save(a.dir, run)
    n = sum(1 for x in notes(a.dir) if x["item"] == a.item and x["result"] == "retry")
    if a.result == "retry" and n >= RETRY_MAX:
        return 0, f"적음. {a.item}: 다시 고치기 {n}번째 = 마지막. 이번에도 안 되면 되돌리고 '막힘'으로 적는다"
    return 0, "적음"


def take(a):
    run = load(a.dir)
    if run["status"] != "running":
        return 4, "이미 끝난 실행"
    run.update(owner=uuid.uuid4().hex[:8], beat=stamp(now()), takes=run["takes"] + 1)
    save(a.dir, run)
    return 0, f"주인 {run['owner']}\n끝 {run['end']}\n이어받은 횟수 {run['takes']}"


def stale(a, t=None):
    t, out = t or now(), []
    for root in a.dirs:
        for p in glob.glob(os.path.join(root, "*", "run.json")):
            d = os.path.dirname(p)
            run = load(d)
            if (run["status"] == "running" and not os.path.exists(os.path.join(d, "STOP")) and t < parse(run["end"])
                    and t - parse(run["beat"]) > datetime.timedelta(minutes=a.minutes) and run["takes"] < 5):
                out.append(d)
    return (0 if out else 1), "\n".join(out) or "끊긴 실행 없음"


def audit_git(run, branches):
    repo, base, bad, rows = run["repo"], run["base_commit"], [], []
    code, dirty = git(repo, "status", "--porcelain")
    if dirty:
        bad.append("작업 폴더에 커밋 안 한 것이 있다:\n" + dirty)
    code, tip = git(repo, "rev-parse", run["base"])
    for b in branches:
        code, head = git(repo, "rev-parse", "--verify", b + "^{commit}")
        if code:
            bad.append(f"브랜치가 없다: {b}")
            continue
        # 앞 브랜치 위에 쌓은 것이면 그 앞 브랜치부터의 차이만 센다
        under = [o for o in branches if o != b and git(repo, "merge-base", "--is-ancestor", o, b)[0] == 0
                 and git(repo, "rev-parse", o)[1] != head]
        start = max(under, key=lambda o: int(git(repo, "rev-list", "--count", f"{base}..{o}")[1] or 0)) if under else base
        n = git(repo, "rev-list", "--count", f"{start}..{b}")[1]
        add = rem = 0
        touched = []
        for line in git(repo, "diff", "--numstat", "--no-renames", f"{start}...{b}")[1].splitlines():
            x, y, path = line.split("\t", 2)
            x, y = (0 if v == "-" else int(v) for v in (x, y))
            if TESTS.search(path):
                if y:
                    touched.append(f"{path}(-{y})")
            else:
                add, rem = add + x, rem + y
        mark = []
        if n == "0":
            bad.append(f"{b}: 커밋이 없다")
        if add + rem > run["max_lines"]:
            mark.append(f"시험 뺀 {add + rem}줄, 기준 {run['max_lines']}줄 넘음")
        if touched:
            mark.append("기존 시험 줄이 빠짐: " + ", ".join(touched[:5]))
        rows.append(f"| {b} | {start if under else run['base']} | {n} | +{add} -{rem} | {'; '.join(mark) or '-'} |")
        # 순서대로 합쳐 본다. 작업 폴더와 브랜치는 건드리지 않는다
        code, out = git(repo, "merge-tree", "--write-tree", "--name-only", tip, b)
        if code:
            bad.append(f"{b}: 최신 기준에 순서대로 합치면 충돌: " + ", ".join(out.splitlines()[1:4]))
            continue
        code, made = git(repo, "-c", "user.name=night", "-c", "user.email=night@localhost", "commit-tree", out.splitlines()[0],
                         "-p", tip, "-p", b, "-m", "try")
        tip = made if code == 0 else tip
    if rows:
        rows = ["| 브랜치(머지 순서) | 아래 | 커밋 | 줄(시험 뺌) | 사람이 볼 것 |", "|---|---|---|---|---|"] + rows
    return bad, rows


def audit(d):
    run, bad, rows, count = load(d), [], ledger(d), {}
    branches = []
    if not rows:
        bad.append("LEDGER.md에 줄이 없다")
    for no, _, text, verdict, why, branch in rows:
        count[verdict or "빈칸"] = count.get(verdict or "빈칸", 0) + 1
        if verdict not in VERDICTS:
            bad.append(f"{no}번 판정이 없거나 다르다: '{verdict}' — {text[:40]}")
        elif not why:
            bad.append(f"{no}번 까닭·근거가 비었다 — {text[:40]}")
        elif verdict == "함" and run["repo"] and not branch:
            bad.append(f"{no}번은 '함'인데 브랜치가 없다")
        if verdict == "함" and branch and branch not in branches:
            branches.append(branch)
    order = [n["branch"] for n in notes(d) if n["result"] == "kept" and n.get("branch")]
    branches = sorted(dict.fromkeys(branches + order), key=lambda b: order.index(b) if b in order else len(order))
    out = ["판정: " + ", ".join(f"{k} {v}" for k, v in sorted(count.items(), key=lambda x: -x[1]))]
    if run["repo"]:
        b, r = audit_git(run, branches)
        bad += b
        out += r
    out += ["", "고칠 것:"] + ["- " + x for x in bad] if bad else ["", "끝 검사 통과"]
    return (1 if bad else 0), "\n".join(out)


def finish(a):
    run = load(a.dir)
    if a.owner != run["owner"]:
        return 4, "STOP 다른 세션이 이어받았다"
    if not os.path.exists(os.path.join(a.dir, "MORNING.md")):
        return 1, "MORNING.md가 없다"
    code, msg = audit(a.dir)
    if code:
        return code, msg
    run.update(status="done", finished=stamp(now()))
    save(a.dir, run)
    return 0, msg + "\n끝냄 " + run["finished"]


def self_test():
    fails = []

    def eq(name, got, want):
        if got != want:
            fails.append(f"{name}: got {got!r}, want {want!r}")

    def ns(**k):
        return argparse.Namespace(**k)
    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.join(tmp, "repo")
        os.makedirs(os.path.join(repo, "tests"))

        def g(*args):
            subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@localhost"] + list(args), check=True, capture_output=True)

        def put(path, text, branch=None, start="main"):
            if branch:
                g("checkout", "-q", "-B", branch, start)
            with open(os.path.join(repo, path), "w") as f:
                f.write(text)
            g("add", path)
            g("commit", "-q", "-m", path)
        subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
        put("a.py", "1\n")
        put("tests/test_a.py", "assert 1\nassert 2\n")
        put("a.py", "2\n", "fix/a")
        put("b.py", "x\n" * 50, "fix/b", "fix/a")
        put("tests/test_a.py", "assert 1\n", "fix/c")
        put("a.py", "3\n", "fix/d")
        g("checkout", "-q", "main")
        bl = os.path.join(tmp, "bl.json")
        with open(bl, "w") as f:
            json.dump([{"where": "inbox.md:1", "text": "칸 | 안"}, {"where": "inbox.md:2", "text": "둘째"}], f)
        root = os.path.join(tmp, "night")
        d = os.path.join(root, "r1")
        until = (now() + datetime.timedelta(hours=5)).strftime("%H:%M")
        mk = ns(dir=d, repo=repo, base="main", until=until, wrap=60, backlog=bl, profile="", max_branches=2, max_open=8, max_lines=40)
        eq("init", init(mk)[0], 0)
        eq("두 번째 init", init(mk)[0], 2)
        me = load(d)["owner"]
        eq("옮긴 줄", [r[2] for r in ledger(d)], ["칸 / 안", "둘째"])
        eq("go", check(ns(dir=d, owner=me))[0], 0)
        eq("남의 주인", check(ns(dir=d, owner="x"))[0], 4)
        run = load(d)
        eq("마무리 시간", judge(d, run, me, parse(run["end"]) - datetime.timedelta(minutes=30))[0], 3)
        eq("끊김 없음", stale(ns(dirs=[root], minutes=60))[0], 1)
        eq("끊김", stale(ns(dirs=[root], minutes=60), now() + datetime.timedelta(hours=2)), (0, d))
        eq("끝난 뒤는 안 살림", stale(ns(dirs=[root], minutes=60), now() + datetime.timedelta(hours=9))[0], 1)
        take(ns(dir=d))
        eq("옛 세션 멈춤", check(ns(dir=d, owner=me))[0], 4)
        me = load(d)["owner"]

        def n(item, result, branch=""):
            return note(ns(dir=d, owner=me, item=item, result=result, branch=branch, text=""))[1]
        n("1", "kept", "fix/a")
        n("1", "retry")
        eq("다시 고치기 상한", "마지막" in n("1", "retry"), True)
        n("3", "blocked")
        eq("헛돎 아님", check(ns(dir=d, owner=me))[0], 0)
        n("4", "dropped")
        eq("헛돎", check(ns(dir=d, owner=me))[0], 3)
        n("2", "kept", "fix/b")
        eq("브랜치 상한", "새 브랜치는 그만" in check(ns(dir=d, owner=me))[1], True)
        code, msg = audit(d)
        eq("빈 판정", (code, "1번 판정이 없거나" in msg), (1, True))

        def fill(third):
            with open(os.path.join(d, "LEDGER.md"), "w", encoding="utf-8") as f:
                f.write(HEAD + "\n|---|---|---|---|---|---|\n| 1 | i | 가 | 함 | 재현함 | fix/a |\n| 2 | i | 나 | 함 | 재현함 | fix/b |\n" + third)
        fill("| N1 | 새로 | 다 | 함 | 시험 | fix/c |\n| N2 | i | 라 | 결정 필요 | 까닭 | |\n")
        code, msg = audit(d)
        eq("통과", code, 0)
        eq("쌓인 브랜치는 위 차이만", "| fix/b | fix/a | 1 | +50 -0 |" in msg, True)
        eq("큰 브랜치 표시", "기준 40줄 넘음" in msg, True)
        eq("시험 줄 빠짐", "tests/test_a.py(-1)" in msg, True)
        eq("기록 없이는 못 끝냄", finish(ns(dir=d, owner=me))[0], 1)
        fill("| N1 | 새로 | 다 | 함 | 시험 | fix/d |\n")
        eq("충돌", (audit(d)[0], "충돌: a.py" in audit(d)[1]), (1, True))
        fill("| N1 | 새로 | 다 | 안 맞음 | 낡음 | |\n")
        open(os.path.join(d, "MORNING.md"), "w").close()
        eq("끝", finish(ns(dir=d, owner=me))[0], 0)
        eq("끝난 뒤", check(ns(dir=d, owner=me))[0], 4)
        with open(os.path.join(d, "LEDGER.md"), "a", encoding="utf-8") as f:
            f.write("| N3 | i | 남은 일 | 막힘 | 권한 | |\n")
        d3 = os.path.join(root, "r3")
        mk.dir, mk.max_open = d3, 3
        init(mk)
        eq("지난 밤 이어받기", ledger(d3)[-1][2], "남은 일")
        eq("열린 브랜치 상한", (load(d3)["open"], load(d3)["max_branches"]), (["fix/a", "fix/b"], 1))
        d2 = os.path.join(root, "r2")
        init(ns(dir=d2, repo="", base="", until=until, wrap=60, backlog="", profile="", max_branches=2, max_open=8, max_lines=40))
        open(os.path.join(d2, "STOP"), "w").close()
        eq("사람이 멈춤", check(ns(dir=d2, owner=load(d2)["owner"]))[0], 4)
    if fails:
        print("night.py 검사 실패:\n  " + "\n  ".join(fails))


def main():
    if sys.argv[1:] == ["--self-test"]:
        return self_test() or 0
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("init")
    c.add_argument("dir")
    c.add_argument("--until", required=True)
    for k in ("--repo", "--base", "--profile", "--backlog"):
        c.add_argument(k, default="")
    c.add_argument("--wrap", type=int, default=60)
    c.add_argument("--max-branches", type=int, default=5)
    c.add_argument("--max-open", type=int, default=8)
    c.add_argument("--max-lines", type=int, default=400)
    for name in ("check", "note", "take", "audit", "finish"):
        c = s.add_parser(name)
        c.add_argument("dir")
        if name in ("check", "note", "finish"):
            c.add_argument("--owner", required=True)
        if name == "note":
            c.add_argument("--item", required=True)
            c.add_argument("--result", required=True, choices=RESULTS)
            c.add_argument("--branch")
            c.add_argument("--text")
    c = s.add_parser("stale")
    c.add_argument("dirs", nargs="+")
    c.add_argument("--minutes", type=int, default=90)
    a = p.parse_args()
    if a.cmd == "init" and a.repo and not a.base:
        p.error("--repo에는 --base가 필요하다")
    fn = {"init": init, "check": check, "note": note, "take": take, "stale": stale, "audit": lambda x: audit(x.dir), "finish": finish}
    code, msg = fn[a.cmd](a)
    print(msg)
    return code


if __name__ == "__main__":
    sys.exit(main())

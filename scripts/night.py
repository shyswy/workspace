#!/usr/bin/env python3
"""밤샘 개선(night-loop skill)의 기계 판단. 시간·반복 한도, 이어받기, 끝 검사를 에이전트의 느낌이 아니라 파일과 git으로 정한다.

사용:
  python3 -I night.py init <실행 폴더> --until HH:MM [--repo <worktree> --base origin/main] [--profile <파일>]
                      [--backlog <backlog.py --json 결과>] [--max-branches 5] [--max-open 8] [--max-lines 400] [--wrap 60]
                      [--mode "성능만"] [--only <경로나 glob> ...] [--same-behavior]
      실행 폴더에 run.json(상태), LEDGER.md(할 일 판정표), log.jsonl(시도 기록)을 만들고 주인 번호를 찍는다.
      같은 부모 아래 지난 실행에서 안 끝난 일(결정 필요·막힘·나중·판정 못 한 것)을 까닭과 함께 이어 넣고, 아직 머지 안 된 밤 브랜치가 --max-open에 차면 새 브랜치를 줄인다.
      --only 밖의 파일을 고치거나, --same-behavior인데 기존 시험 줄이 빠지면 audit을 통과하지 못한다. 모드는 check마다 다시 알린다
  python3 -I night.py check <실행 폴더> --owner <번호>
      다음 일을 시작하기 전마다. GO(종료 코드 0) / WRAP(3, 새 일 금지·마무리) / STOP(4, 바로 멈춤)
  python3 -I night.py note <실행 폴더> --owner <번호> --item <이름> --result kept|retry|dropped|blocked [--branch B] [--text "한 줄"]
      시도 하나가 끝날 때마다. 같은 항목 retry 2번이면 버리라고 알린다
  python3 -I night.py take <실행 폴더>            # 죽은 실행을 이어받는다. 새 주인 번호를 찍고, 옛 세션은 다음 check에서 STOP
  python3 -I night.py stale <실행 폴더의 부모> ... [--minutes 90]
      끝나지 않았는데 신호가 끊긴 실행을 찍는다. 있으면 0, 없으면 1 (예약 실행의 사전 검사용)
  python3 -I night.py squash <실행 폴더> --owner <번호> --branch <브랜치> --plan <plan.json>
      작은 커밋을 뜻 단위로 묶은 <브랜치>-squashed를 만든다. 원래 브랜치와 작업 폴더는 그대로 둔다.
      plan.json: [{"message": "제목\\n\\n본문", "paths": ["파일이나 폴더", ...]}, ...] 바뀐 파일은 모두 한 묶음에만 들어가야 한다.
      최신 기준 위에 만들고, 끝 내용이 원래 브랜치를 합친 것과 같지 않으면 만들지 않는다. 쌓인 브랜치는 아래 것부터 부른다
  python3 -I night.py audit <실행 폴더>           # 끝 검사 표. 고칠 것이 있으면 1
  python3 -I night.py finish <실행 폴더> --owner <번호>   # audit을 통과하고 MORNING.md가 있어야 끝난다
  python3 -I night.py --self-test
사람이 멈추려면 실행 폴더에 STOP 파일을 만든다(내용은 까닭).
repo가 없는 실행(git이 아닌 폴더)은 사본에서 고치고 patches/ 에 남긴다. git 검사는 건너뛴다.
"""
import argparse
import contextlib
import datetime
import fnmatch
import glob
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid

VERDICTS = ["함", "이미 됨", "안 맞음", "결정 필요", "막힘", "나중"]
RESULTS = ["kept", "retry", "dropped", "blocked"]
DONE = ["함", "이미 됨", "안 맞음"]  # 다음 밤으로 넘기지 않는 판정
COMMITS = 3        # 브랜치당 보통의 커밋 수 [추정]. 넘으면 표시만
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


def tree_of(repo, onto, branch):
    """onto에 branch를 합친 내용(tree). 충돌이면 ""."""
    code, out = git(repo, "merge-tree", "--write-tree", onto, branch)
    return "" if code else out.splitlines()[0]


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
    runs = {x: r for x, r in readable(os.path.dirname(d)) if x != d}
    return sorted(runs, key=lambda x: runs[x]["start"])


def readable(root):
    """root 아래 실행들. run.json이 깨진 것은 알리고 건너뛴다(하나 때문에 다른 실행을 못 살리면 안 된다)."""
    for p in sorted(glob.glob(os.path.join(root, "*", "run.json"))):
        try:
            yield os.path.dirname(p), load(os.path.dirname(p))
        except (OSError, ValueError) as e:
            print(f"읽을 수 없는 실행: {p}: {e}", file=sys.stderr)


def still_open(repo, base, runs):
    """머지 안 된 밤 브랜치. squash 머지는 커밋이 달라지므로, 합쳐도 기준이 안 바뀌면 머지된 것으로 본다."""
    names = {load(x).get("squashed", {}).get(n["branch"], n["branch"])
             for x in runs for n in notes(x) if n["result"] == "kept" and n.get("branch")}
    top = git(repo, "rev-parse", base + "^{tree}")[1]
    return sorted(b for b in names if git(repo, "rev-parse", "--verify", b + "^{commit}")[0] == 0
                  and any(line.startswith("+") for line in git(repo, "cherry", base, b)[1].splitlines())
                  and tree_of(repo, base, b) != top)


def init(a):
    d = os.path.abspath(a.dir)
    if os.path.exists(os.path.join(d, "run.json")):
        return 2, f"이미 있는 실행: {d} (이어가려면 take)"
    base = ""
    if a.repo:
        code, dirty = git(a.repo, "status", "--porcelain")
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
        rows += [{"where": f"{where.split(' (지난 실행 ')[0]} (지난 실행 {os.path.basename(runs[-1])} {no}번, {verdict or '판정 못 함'}: {why or '-'})", "text": text}
                 for no, where, text, verdict, why, _ in ledger(runs[-1]) if verdict not in DONE and text not in seen]
    opened = still_open(a.repo, a.base, runs) if a.repo else []
    os.makedirs(d, exist_ok=True)
    t = now()
    end = deadline(a.until, t)
    if end - datetime.timedelta(minutes=a.wrap) <= t:
        return 2, f"끝나는 시각까지 {a.wrap}분이 안 남았다: {stamp(end)}"
    run = {"owner": uuid.uuid4().hex[:8], "start": stamp(t), "end": stamp(end), "wrap": a.wrap, "beat": stamp(t),
           "repo": os.path.abspath(a.repo) if a.repo else "", "base": a.base if a.repo else "", "base_commit": base,
           "profile": a.profile or "", "max_branches": max(0, min(a.max_branches, a.max_open - len(opened))), "open": opened, "max_lines": a.max_lines, "status": "running", "takes": 0,
           "mode": a.mode, "only": a.only, "same_behavior": a.same_behavior}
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
    if run.get("mode"):
        msg += f", 모드: {run['mode']}"
    if run.get("same_behavior"):
        msg += ", 동작 그대로"
    if run.get("only"):
        msg += ", 고칠 곳: " + " ".join(run["only"])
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
        for d, run in readable(root):
            if (run["status"] == "running" and not os.path.exists(os.path.join(d, "STOP")) and t < parse(run["end"])
                    and t - parse(run["beat"]) > datetime.timedelta(minutes=a.minutes) and run["takes"] < 5):
                out.append(d)
    return (0 if out else 1), "\n".join(out) or "끊긴 실행 없음"


def below(repo, b, others):
    """b가 쌓여 있는 바로 아래 브랜치. 없으면 ""."""
    head = git(repo, "rev-parse", b)[1]
    under = [o for o in others if o != b and git(repo, "merge-base", "--is-ancestor", o, b)[0] == 0
             and git(repo, "rev-parse", o)[1] != head]
    return min(under, key=lambda o: int(git(repo, "rev-list", "--count", f"{o}..{b}")[1] or 0)) if under else ""


def squash(a):
    run = load(a.dir)
    if a.owner != run["owner"]:
        return 4, "STOP 다른 세션이 이어받았다"
    repo, b, done = run["repo"], a.branch, run.setdefault("squashed", {})
    if not repo or git(repo, "rev-parse", "--verify", b + "^{commit}")[0]:
        return 2, f"브랜치가 없다: {b}"
    name = b + "-squashed"
    if done.get(b) != name and git(repo, "rev-parse", "--verify", "refs/heads/" + name)[0] == 0:
        return 2, f"이 실행이 만들지 않은 브랜치가 이미 있다: {name}"
    with open(a.plan, encoding="utf-8") as f:
        plan = json.load(f)
    under = below(repo, b, done)
    parent = git(repo, "rev-parse", (done[under] if under else run["base"]) + "^{commit}")[1]
    want = tree_of(repo, git(repo, "merge-base", run["base"], parent)[1], b)
    if not want:
        return 1, f"{b}: 최신 기준과 충돌해 묶지 않는다. 원래 브랜치를 그대로 둔다"
    left = set(filter(None, git(repo, "diff", "--name-only", "--no-renames", "-z", parent, want)[1].split("\0")))
    if not left:
        return 1, f"{b}: 바뀐 것이 없다. 이미 기준에 들어가 있다"
    groups = []
    for i, g in enumerate(plan, 1):
        if not body(g["message"]):
            return 1, f"{i}번째 묶음 메시지에 본문(왜)이 없다"
        take_ = {p for p in left if any(p == x or p.startswith(x.rstrip("/") + "/") for x in g["paths"])}
        if not take_:
            return 1, f"{i}번째 묶음에 바뀐 파일이 없다(앞 묶음에 이미 들었거나 경로가 틀렸다): {g['paths']}"
        left -= take_
        groups.append((g["message"], sorted(take_)))
    if left:
        return 1, "어느 묶음에도 없는 파일: " + ", ".join(sorted(left))
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))

        def run_git(*args, text=""):
            return subprocess.run(["git", "-C", repo] + list(args), input=text, env=env, capture_output=True, text=True, check=True).stdout
        run_git("read-tree", parent)
        for message, paths in groups:
            for p in paths:
                entry = run_git("--literal-pathspecs", "ls-tree", "-z", want, "--", p)
                run_git("update-index", "-z", "--index-info", text=entry or f"0 {'0' * 40}\t{p}\0")
            parent = run_git("commit-tree", run_git("write-tree").strip(), "-p", parent, text=message.strip() + "\n").strip()
            out.append(f"{parent[:8]} {message.splitlines()[0]} ({len(paths)}개 파일)")
    if git(repo, "rev-parse", parent + "^{tree}")[1] != want:
        return 1, "묶은 내용이 원래와 다르다. 만들지 않았다"
    code, _ = git(repo, "branch", "-f", "--no-track", name, parent)
    if code:
        return 1, f"{name}을 만들지 못했다(다른 작업 폴더에 열려 있나)"
    done[b] = name
    run["beat"] = stamp(now())
    save(a.dir, run)
    return 0, f"{name} (내용은 {b}와 같음)\n" + "\n".join(out) + "\n묶은 커밋마다 관련 시험을 따로 돌린다"


def body(message):
    """제목과 끝줄(🤖, Key: value)을 뺀 본문."""
    lines = message.strip().splitlines()[1:]
    return [x for x in lines if x.strip() and not x.startswith("🤖") and not re.match(r"[A-Z][A-Za-z]*(-[A-Za-z]+)+: ", x)]


def audit_commits(repo, start, b):
    bad = []
    for c in git(repo, "log", "--no-merges", "--format=%h%x00%B%x01", f"{start}..{b}")[1].split("\x01"):
        if not c.strip():
            continue
        h, message = c.strip().split("\0", 1)
        title = (message.strip().splitlines() or [""])[0]
        if re.match(r"(fixup|squash|amend)! |wip\b", title, re.I):
            bad.append(f"{b}: 정리 안 된 커밋 {h} {title[:40]} (squash로 묶는다)")
        elif not body(message):
            bad.append(f"{b}: 본문(왜)이 없는 커밋 {h} {title[:40]}")
    return bad


def audit_git(run, branches):
    repo, bad, rows = run["repo"], [], []
    code, dirty = git(repo, "status", "--porcelain")
    if dirty:
        bad.append("작업 폴더에 커밋 안 한 것이 있다:\n" + dirty)
    code, tip = git(repo, "rev-parse", run["base"])
    latest, sq = tip, run.get("squashed", {})
    for b in branches:
        if b in sq and tree_of(repo, git(repo, "merge-base", latest, sq[b])[1], b) != git(repo, "rev-parse", sq[b] + "^{tree}")[1]:
            bad.append(f"{sq[b]}: 묶기 전({b})과 내용이 다르다. 다시 묶는다")
    branches = [sq.get(b, b) for b in branches]
    for b in branches:
        if git(repo, "rev-parse", "--verify", b + "^{commit}")[0]:
            bad.append(f"브랜치가 없다: {b}")
            continue
        # 앞 브랜치 위에 쌓은 것이면 그 앞 브랜치부터의 차이만 센다
        under = below(repo, b, branches)
        start = under or git(repo, "merge-base", latest, b)[1]
        n = git(repo, "rev-list", "--count", f"{start}..{b}")[1]
        add = rem = 0
        touched, outside = [], []
        for line in git(repo, "-c", "core.quotepath=false", "diff", "--numstat", "--no-renames", f"{start}...{b}")[1].splitlines():
            x, y, path = line.split("\t", 2)
            x, y = (0 if v == "-" else int(v) for v in (x, y))
            if run.get("only") and not any(path.startswith(o.rstrip("/") + "/") or fnmatch.fnmatch(path, o) for o in run["only"]):
                outside.append(path)
            if TESTS.search(path):
                if y:
                    touched.append(f"{path}(-{y})")
            else:
                add, rem = add + x, rem + y
        mark = []
        if n == "0":
            bad.append(f"{b}: 커밋이 없다")
        bad += audit_commits(repo, start, b)
        if int(n or 0) > COMMITS:
            mark.append(f"커밋 {n}개, 보통 {COMMITS}개까지. 까닭을 적는다")
        if add + rem > run["max_lines"]:
            mark.append(f"시험 뺀 {add + rem}줄, 기준 {run['max_lines']}줄 넘음")
        if touched:
            mark.append("기존 시험 줄이 빠짐: " + ", ".join(touched[:5]))
            if run.get("same_behavior"):
                bad.append(f"{b}: 동작을 그대로 두는 모드인데 기존 시험 줄이 빠졌다: " + ", ".join(touched[:5]))
        if outside:
            bad.append(f"{b}: 이 모드가 고칠 곳 밖의 파일: " + ", ".join(outside[:5]))
        rows.append(f"| {b} | {under or run['base']} | {n} | +{add} -{rem} | {'; '.join(mark) or '-'} |")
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
            g("commit", "-q", "-m", path + "\n\n왜: 시험")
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
        mk = ns(dir=d, repo=repo, base="main", until=until, wrap=60, backlog=bl, profile="", max_branches=2, max_open=8, max_lines=40, mode="", only=[], same_behavior=False)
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
            f.write("| N3 | i | 남은 일 | 막힘 | 권한 | |\n| N4 | x.py:1 | 판정 못 한 일 | | | |\n")
        d3 = os.path.join(root, "r3")
        mk.dir, mk.max_open = d3, 3
        init(mk)
        eq("지난 밤 이어받기", [r[1:3] for r in ledger(d3)[-2:]],
           [["i (지난 실행 r1 N3번, 막힘: 권한)", "남은 일"], ["x.py:1 (지난 실행 r1 N4번, 판정 못 함: -)", "판정 못 한 일"]])
        eq("열린 브랜치 상한", (load(d3)["open"], load(d3)["max_branches"]), (["fix/a", "fix/b"], 1))
        d2 = os.path.join(root, "r2")
        init(ns(dir=d2, repo="", base="", until=until, wrap=60, backlog="", profile="", max_branches=2, max_open=8, max_lines=40, mode="", only=[], same_behavior=False))
        open(os.path.join(d2, "STOP"), "w").close()
        eq("사람이 멈춤", check(ns(dir=d2, owner=load(d2)["owner"]))[0], 4)

        # 커밋 묶기: 작은 커밋 셋 → 둘, 그사이 기준이 남의 고침으로 앞서 나간다
        put("new.py", "1\n", "fix/s")
        g("rm", "-q", "tests/test_a.py")
        g("commit", "-q", "-m", "fixup! new.py")
        put("한글 이름.py", "1\n")
        put("other.py", "남\n", "other")
        g("branch", "-f", "main", "other")
        g("checkout", "-q", "--detach", "main")
        d4, plan = os.path.join(root, "r4"), os.path.join(tmp, "plan.json")
        mk.dir, mk.backlog = d4, ""
        init(mk)
        me = load(d4)["owner"]
        note(ns(dir=d4, owner=me, item="1", result="kept", branch="fix/s", text=""))
        with open(os.path.join(d4, "LEDGER.md"), "w", encoding="utf-8") as f:
            f.write(HEAD + "\n|---|---|---|---|---|---|\n| 1 | i | 가 | 함 | 재현함 | fix/s |\n")
        eq("정리 안 된 커밋", "정리 안 된 커밋" in audit(d4)[1], True)

        def sq(*groups):
            with open(plan, "w", encoding="utf-8") as f:
                json.dump([{"message": m, "paths": p} for m, p in groups], f)
            return squash(ns(dir=d4, owner=me, branch="fix/s", plan=plan))
        why = "제목\n\n왜: 까닭"
        eq("빠진 파일", sq((why, ["new.py"]))[0], 1)
        eq("본문 없음", sq(("제목\n\n🤖 끝줄", ["new.py", "tests", "한글 이름.py"]))[0], 1)
        eq("묶기", sq((why, ["new.py", "한글 이름.py"]), (why, ["tests/"]))[0], 0)
        eq("묶은 뒤 통과", audit(d4)[0], 0)
        eq("묶은 브랜치가 표에", "| fix/s-squashed | main | 2 |" in audit(d4)[1], True)
        eq("남의 고침이 남음", git(repo, "show", "fix/s-squashed:other.py")[1], "남")
        eq("지운 파일", git(repo, "cat-file", "-e", "fix/s-squashed:tests/test_a.py")[0] != 0, True)
        eq("작업 폴더 그대로", git(repo, "status", "--porcelain")[1], "")
        run = load(d4)
        run.update(mode="화면만", only=["new.py", "*.py"], same_behavior=False)
        save(d4, run)
        eq("모드를 알림", "모드: 화면만, 고칠 곳: new.py" in check(ns(dir=d4, owner=me))[1], True)
        eq("고칠 곳 안", audit(d4)[0], 0)
        run.update(only=["new.py"], same_behavior=True)
        save(d4, run)
        eq("고칠 곳 밖", "고칠 곳 밖의 파일: tests/test_a.py, 한글 이름.py" in audit(d4)[1], True)
        eq("동작 그대로", "동작을 그대로 두는 모드인데" in audit(d4)[1], True)
        run.update(only=[], same_behavior=False)
        save(d4, run)
        put("new.py", "2\n", "fix/s", "fix/s")
        eq("묶은 뒤 바뀜", "묶기 전(fix/s)과 내용이 다르다" in audit(d4)[1], True)
        eq("다시 묶기", (sq((why, ["new.py", "한글 이름.py", "tests"]))[0], audit(d4)[0]), (0, 0))
        eq("안 머지됨", "fix/s-squashed" in still_open(repo, "main", [d4]), True)
        g("checkout", "-q", "main")
        g("merge", "-q", "--squash", "fix/s")
        g("commit", "-q", "-m", "squash 머지")
        eq("squash 머지는 머지됨", still_open(repo, "main", [d4]), [])
        eq("머지된 것은 안 묶음", "이미 기준에" in sq((why, ["new.py"]))[1], True)
        with open(os.path.join(d4, "run.json"), "w") as f:
            f.write("{")
        mk.dir = os.path.join(root, "r5")
        with contextlib.redirect_stderr(io.StringIO()) as err:
            init(mk)
            eq("깨진 실행은 건너뜀", stale(ns(dirs=[root], minutes=60), now() + datetime.timedelta(hours=2))[0], 0)
        eq("깨진 실행을 알림", "읽을 수 없는 실행" in err.getvalue(), True)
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
    c.add_argument("--mode", default="")
    c.add_argument("--only", nargs="+", default=[])
    c.add_argument("--same-behavior", action="store_true")
    c.add_argument("--wrap", type=int, default=60)
    c.add_argument("--max-branches", type=int, default=5)
    c.add_argument("--max-open", type=int, default=8)
    c.add_argument("--max-lines", type=int, default=400)
    for name in ("check", "note", "take", "squash", "audit", "finish"):
        c = s.add_parser(name)
        c.add_argument("dir")
        if name in ("check", "note", "squash", "finish"):
            c.add_argument("--owner", required=True)
        if name == "squash":
            c.add_argument("--branch", required=True)
            c.add_argument("--plan", required=True)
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
    fn = {"init": init, "check": check, "note": note, "take": take, "squash": squash, "stale": stale, "audit": lambda x: audit(x.dir), "finish": finish}
    code, msg = fn[a.cmd](a)
    print(msg)
    return code


if __name__ == "__main__":
    sys.exit(main())

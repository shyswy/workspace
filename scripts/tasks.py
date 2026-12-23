#!/usr/bin/env python3
"""task 폴더의 머리말(SPEC.md, 없으면 README.md)을 읽어 작업 목록을 만든다. 상태 목록 문서를 손으로 쓰지 않기 위한 도구다.

사용:
  python3 -I tasks.py <task-root> [<task-root> ...]   # 진행 중(active, paused)
  python3 -I tasks.py --todo <task-root> ...          # 나중 작업(todo)
  python3 -I tasks.py --all <task-root> ...           # 전부(done, dropped 포함)
  python3 -I tasks.py --tracker PROJ-100 <task-root>  # 한 트래커 키(umbrella 상위 키) 아래 작업만
  python3 -I tasks.py --group <그룹> <task-root> ...   # 한 그룹만
  python3 -I tasks.py --sync <task-root> ...          # 조율: base 변경·충돌·겹침·낡은 계획·끝난 선행 작업 (읽기만)
  python3 -I tasks.py --sync --fetch --changed-since <상태.json> <task-root> ...
      # 예약 실행 precheck용: repo마다 git fetch(원격 ref만 바뀐다) 뒤, 조율 줄이 지난번과 달라졌으면 exit 0, 같거나 없으면 exit 1
  python3 -I tasks.py --sync --others-days 30 <task-root> ...  # 남의 원격 브랜치를 볼 기간(기본 14일, 0이면 안 봄)
  python3 -I tasks.py --self-test                     # 양식(templates/SPEC.md)이 파서와 맞는지 + 조율 검사
<task-root>는 작업 폴더들이 들어 있는 폴더다(셸 glob 가능: ~/work/*/_local/task).
그룹 = <task-root>가 `<그룹>/_reference/task`·`<그룹>/_local/task`면 <그룹>, 아니면 <task-root>의 상위 폴더 이름(예: `_env/task` → `_env`).
머리말이 없는 폴더는 세어서 마지막에 알려 준다(다른 형식의 옛 작업일 수 있다).
--sync 종류: 충돌, base(앞섬), push(대기 중인 커밋과 붙여넣을 명령), 선행, 계획, 겹침(내 작업끼리), 타인(남의 원격 브랜치와 겹침·충돌), 확인불가.
push는 사람이 한다(에이전트 push가 막힌 환경이 있다). 이 도구는 명령만 만든다. `local/*` 브랜치와 `wip:` 커밋은 push 대상으로 안내하지 않는다.
--sync는 --fetch가 없으면 fetch하지 않는다. 최신 원격을 보려면 먼저 `git fetch`. 작업 폴더가 없으면(todo) `<그룹>/<repo>` 원본 clone으로 본다.
"""
import os
import re
import subprocess
import sys
import json
import tempfile
import time

FIELDS = ["id", "title", "size", "status", "tracker", "tracker-mode", "repo", "branch", "worktree",
          "base", "planned-at", "touches", "depends", "parent"]
STATUSES = {"todo", "active", "paused", "done", "dropped"}
OPEN = {"active", "paused"}
LIVE = OPEN | {"todo"}
LOCAL_DIRS = ("_reference", "_local")  # 그룹 안 로컬 문서 폴더 이름. 이 아래 task면 그 위가 그룹


def parse(path):
    """머리말(--- 사이 key: value)을 dict로. 없으면 None. 값 뒤 ' # 주석'은 버린다."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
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


def group_of(root):
    parts = os.path.normpath(root).split(os.sep)
    if len(parts) >= 3 and parts[-2] in LOCAL_DIRS:
        return parts[-3]
    return parts[-2] if len(parts) >= 2 else root


def items(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def collect(roots, group=None):
    tasks, skipped = [], []
    for root in roots:
        if not os.path.isdir(root):
            continue
        g = group_of(root)
        if group and g != group:
            continue
        for name in sorted(os.listdir(root)):
            d = os.path.join(root, name)
            if not os.path.isdir(d):
                continue
            fm = None
            for fname in ("SPEC.md", "README.md"):
                if os.path.isfile(os.path.join(d, fname)):
                    fm = parse(os.path.join(d, fname))
                    if fm is not None:
                        break
            if fm is None:
                skipped.append(f"{g}/{name}")
                continue
            fm.setdefault("id", name)
            fm["id"] = fm["id"] or name
            tasks.append({"fm": fm, "dir": d, "root": root, "group": g})
    return tasks, skipped


# ---------- 조율 (--sync) ----------

def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def repo_dir(t):
    """작업 폴더가 있으면 그것, 없으면 <그룹 폴더>/<repo> 원본 clone. 못 찾으면 None."""
    wt = os.path.expanduser(t["fm"].get("worktree", ""))
    if wt and os.path.isdir(wt):
        return wt, True
    repos = items(t["fm"].get("repo"))
    parts = os.path.normpath(t["root"]).split(os.sep)
    if len(repos) == 1 and len(parts) >= 3 and parts[-2] in LOCAL_DIRS:
        cand = os.path.join(os.path.dirname(os.path.dirname(t["root"])), repos[0])
        if os.path.exists(os.path.join(cand, ".git")):
            return cand, False
    return None, False


def base_ref(repo, base):
    for ref in (f"origin/{base}", base):
        if git(repo, "rev-parse", "--verify", "-q", ref)[0] == 0:
            return ref
    return None


def changed_files(repo, base):
    """base와 갈라진 뒤 이 브랜치가 바꾼 파일 + 미커밋 변경."""
    rc, mb = git(repo, "merge-base", base, "HEAD")
    files = set()
    if rc == 0:
        files |= set(git(repo, "diff", "--name-only", mb, "HEAD")[1].splitlines())
    for line in git(repo, "status", "--porcelain")[1].splitlines():
        files.add(line[3:].split(" -> ")[-1])
    return {f for f in files if f}


def conflicts(repo, a, b):
    """a와 b를 합치면 충돌 나는 파일 목록 (git merge-tree, 작업 폴더는 건드리지 않는다)."""
    rc, out = git(repo, "merge-tree", "--write-tree", "--name-only", "--no-messages", a, b)
    if rc == 0:
        return []
    if rc == 1:
        return [x for x in out.splitlines()[1:] if x]
    return None  # 실행 실패 (공통 조상 없음, 옛 git 등)


def push_plan(repo, base):
    """push 안 한 커밋이 있으면 사람이 붙여넣을 명령을 포함한 한 줄. 없거나 안내하면 안 되는 브랜치면 None."""
    br = git(repo, "symbolic-ref", "-q", "--short", "HEAD")[1]
    if not br or br.startswith("local/") or br.startswith("backup/") or base.endswith("/" + br) or base == br:
        return None
    rc, up = git(repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    since = up if rc == 0 else base
    ahead = git(repo, "log", "--format=%s", f"{since}..HEAD")[1].splitlines()
    if not ahead:
        return None
    wip = [m for m in ahead if m.startswith("wip:")]
    where = repo.replace(os.path.expanduser("~"), "~", 1)
    if wip:
        return f"push 전 정리 필요: `wip:` 커밋 {len(wip)}개 (작업 세션에서 커밋을 나눈 뒤 push)"
    if rc != 0:
        cmd = f"git -C {where} push -u origin {br}"
        return f"원격 브랜치 없음, 커밋 {len(ahead)}개 → 사람이: `{cmd}`"
    if git(repo, "merge-base", "--is-ancestor", up, "HEAD")[0] != 0:
        ahead = git(repo, "log", "--format=%s", f"{base}..HEAD")[1].splitlines()
        sha = git(repo, "rev-parse", up)[1]
        rbr = up.split("/", 1)[1]
        cmd = f"git -C {where} push --force-with-lease={rbr}:{sha} origin HEAD:{rbr}"
        return f"이력을 다시 써서 원격과 갈라짐(rebase), 커밋 {len(ahead)}개 → 공유 브랜치가 아닌지 확인 후 사람이: `{cmd}`"
    return f"push 안 한 커밋 {len(ahead)}개 → 사람이: `git -C {where} push`"


def others(have, mine, days):
    """남(내 작업 브랜치가 아닌)의 최근 원격 브랜치가 내 작업 영역과 겹치거나 충돌하는지. repo마다 최근 40개까지."""
    notes, seen = [], {}
    for t in have:
        common = os.path.realpath(os.path.join(t["repo_dir"], git(t["repo_dir"], "rev-parse", "--git-common-dir")[1]))
        seen.setdefault(common, []).append(t)
    since = f"--since={days}.days" if days else None
    for ts in seen.values():
        repo = ts[0]["repo_dir"]
        out = git(repo, "for-each-ref", "--sort=-committerdate", "--count=200",
                  "--format=%(refname:short)|%(committerdate:unix)|%(authoremail)|%(authorname)", "refs/remotes/origin")[1]
        me = git(repo, "config", "user.email")[1].lower()
        cutoff = time.time() - days * 86400
        bases = {t["base_ref"] for t in ts}
        cands = []
        for line in out.splitlines():
            ref, when, mail, who = (line.split("|", 3) + ["", "", ""])[:4]
            if me and mail.strip("<>").lower() == me:
                who = "내 다른 브랜치"
            short = ref.split("/", 1)[-1]
            if ref in bases or short in ("HEAD", "") or ref == "origin" or short in mine or int(when or 0) < cutoff:
                continue
            cands.append((ref, int(when), who))
        for ref, when, who in cands[:40]:
            for t in ts:
                base = t["base_ref"]
                rc, mb = git(repo, "merge-base", base, ref)
                if rc != 0 or git(repo, "merge-base", "--is-ancestor", ref, base)[0] == 0:
                    continue  # 이미 base에 들어간 브랜치
                theirs = set(git(repo, "diff", "--name-only", mb, ref)[1].splitlines())
                area = t.get("changed", set()) | set(t["touches"])
                both = sorted({p for p in theirs if under(p, area)} | {p for p in area if under(p, theirs)})
                if not both:
                    continue
                c = conflicts(t["repo_dir"], "HEAD", ref) if t["is_wt"] else None
                # 그 브랜치가 기준과 이미 충돌하는 파일은 내 작업 탓이 아니다(그쪽이 base를 따라갈 몫)
                pre = set(conflicts(repo, base, ref) or []) if c else set()
                ours = [f for f in (c or []) if f not in pre]
                day = time.strftime("%m-%d", time.localtime(when))
                msg = f"`{ref}` ({who}, {day}) 같은 영역: " + ", ".join(both[:6])
                if ours:
                    msg += " · 합치면 충돌: " + ", ".join(ours[:6])
                if pre & set(c or []):
                    msg += " · (그 브랜치는 기준과 이미 충돌: " + ", ".join(sorted(pre & set(c))[:4]) + ", 내 작업과 무관)"
                msg += (" → 내 작업끼리 머지 순서 정하기" if who == "내 다른 브랜치" else
                        " → 공유 채널(MR·이슈 댓글·메신저)로 순서·의도 맞추기, 남의 브랜치는 고치지 않는다")
                notes.append(("타인", f"{t['group']}/{t['fm']['id']}", msg))
    return notes


def under(path, prefixes):
    return any(path == p.rstrip("/") or path.startswith(p.rstrip("/") + "/") for p in prefixes)


def sync(tasks, others_days=14, every=None):
    by_id = {t["fm"]["id"]: t for t in (every or tasks)}
    live = [t for t in tasks if t["fm"].get("status") in LIVE]
    notes = []

    def note(kind, t, msg):
        notes.append((kind, f"{t['group']}/{t['fm']['id']}", msg))

    for t in live:
        fm = t["fm"]
        for dep in items(fm.get("depends")):
            d = by_id.get(dep)
            if d is None:
                note("선행", t, f"depends `{dep}` 작업을 못 찾음 (이름이 바뀌었거나 합쳐졌나)")
            elif d["fm"].get("status") in ("done", "dropped"):
                note("선행", t, f"선행 `{dep}`이 {d['fm']['status']}: 그 결과로 계획을 다시 확인")
        parent = fm.get("parent")
        if parent and parent not in by_id:
            note("선행", t, f"parent `{parent}` 작업을 못 찾음 (이름이 바뀌었거나 합쳐졌나)")
        repo, is_wt = repo_dir(t)
        t["repo_dir"], t["is_wt"] = repo, is_wt
        if repo is None:
            if fm.get("worktree") or fm.get("touches") or fm.get("planned-at"):  # git 없는 일(문서·환경)은 조용히
                note("확인불가", t, "repo 폴더를 못 찾음 (worktree 없음, 여러 repo, 원본 clone 없음)")
            continue
        base = base_ref(repo, fm.get("base") or "main")
        t["base_ref"] = base
        if base is None:
            note("확인불가", t, f"기준 브랜치 `{fm.get('base') or 'main'}`를 못 찾음 (머리말 base:)")
            continue
        touches = items(fm.get("touches"))
        t["touches"] = touches
        if is_wt:
            t["changed"] = changed_files(repo, base)
            behind = git(repo, "rev-list", "--count", f"HEAD..{base}")[1]
            if behind not in ("", "0"):
                watch = sorted(t["changed"] | set(touches))
                hit = git(repo, "log", "--format=%h %s", f"HEAD..{base}", "--", *watch)[1].splitlines() if watch else []
                msg = f"기준 {base}: {behind}커밋 앞섬. 우리 영역을 건드린 커밋 {len(hit)}개"
                if hit:
                    msg += ": " + "; ".join(hit[:5]) + (" …" if len(hit) > 5 else "")
                note("base", t, msg + " → task-sync로 영향 보고 통합")
            c = conflicts(repo, base, "HEAD")
            if c:
                note("충돌", t, f"기준 {base}에 합치면 충돌: " + ", ".join(c[:8]))
            elif c is None:
                note("확인불가", t, f"기준 {base}에 대한 merge-tree 실패")
            p = push_plan(repo, base)
            if p:
                note("push", t, p)
        planned = fm.get("planned-at")
        if planned:
            if git(repo, "rev-parse", "--verify", "-q", planned + "^{commit}")[0] != 0:
                note("계획", t, f"planned-at `{planned}` 커밋이 없음 (fetch 필요?)")
            elif touches:
                hit = git(repo, "log", "--format=%h %s", f"{planned}..{base}", "--", *touches)[1].splitlines()
                if hit:
                    note("계획", t, f"계획 뒤 기준 {base}에 touches 영역 커밋 {len(hit)}개: "
                         + "; ".join(hit[:5]) + (" …" if len(hit) > 5 else "") + " → 계획 다시 확인")
        if fm.get("status") == "todo" and not touches:
            note("계획", t, "touches 없음: base 변경·다른 작업과 겹치는지 못 봄")

    # 작업 둘씩: 같은 repo에서 겹치는 영역, 실제 충돌
    def common(t):
        return os.path.realpath(os.path.join(t["repo_dir"], git(t["repo_dir"], "rev-parse", "--git-common-dir")[1]))
    have = [t for t in live if t.get("repo_dir") and t.get("base_ref")]
    for i, a in enumerate(have):
        for b in have[i + 1:]:
            if common(a) != common(b):
                continue
            area_a = a.get("changed", set()) | set(a["touches"])
            area_b = b.get("changed", set()) | set(b["touches"])
            both = sorted({p for p in area_a if under(p, area_b)} | {p for p in area_b if under(p, area_a)})
            if both:
                notes.append(("겹침", f"{a['group']}/{a['fm']['id']} ↔ {b['fm']['id']}",
                              "같은 영역: " + ", ".join(both[:8]) + " → 머지 순서·의도 확인"))
            if a["is_wt"] and b["is_wt"]:
                c = conflicts(a["repo_dir"], git(a["repo_dir"], "rev-parse", "HEAD")[1],
                              git(b["repo_dir"], "rev-parse", "HEAD")[1])
                if c:
                    notes.append(("충돌", f"{a['group']}/{a['fm']['id']} ↔ {b['fm']['id']}",
                                  "서로 합치면 충돌: " + ", ".join(c[:8])))
    if others_days:
        mine = {t["fm"].get("branch") for t in tasks if t["fm"].get("branch")}
        mine |= {git(t["repo_dir"], "symbolic-ref", "-q", "--short", "HEAD")[1] for t in have if t["is_wt"]}
        notes += others(have, mine, others_days)
    return notes


def fetch_all(tasks):
    seen = set()
    for t in tasks:
        if t["fm"].get("status") not in LIVE:
            continue
        repo, _ = repo_dir(t)
        if not repo:
            continue
        common = os.path.realpath(os.path.join(repo, git(repo, "rev-parse", "--git-common-dir")[1]))
        if common in seen:
            continue
        seen.add(common)
        try:
            subprocess.run(["git", "-C", repo, "fetch", "-q", "origin"], capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            print(f"fetch 시간 초과: {repo}", file=sys.stderr)


def changed_since(notes, path):
    """조율 줄을 상태 파일과 비교해 새로 생긴 줄 목록을 돌려주고 상태를 갱신한다."""
    path = os.path.expanduser(path)
    now = sorted("|".join(n) for n in notes)
    try:
        with open(path, encoding="utf-8") as f:
            old = set(json.load(f))
    except (OSError, ValueError):
        old = set()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(now, f, ensure_ascii=False, indent=0)
    return [n for n in now if n not in old]


def print_sync(notes, n_live, fetched=False):
    order = ["충돌", "base", "타인", "push", "선행", "계획", "겹침", "확인불가"]
    notes.sort(key=lambda x: order.index(x[0]))
    print("| 종류 | 작업 | 내용 |")
    print("|---|---|---|")
    for kind, who, msg in notes:
        print(f"| {kind} | {who} | {msg} |")
    print(f"\n살아 있는 작업(active·paused·todo) {n_live}개, 조율할 것 {len(notes)}개. " + ("원격은 방금 fetch했다." if fetched else "fetch는 하지 않았다(원격은 마지막 fetch 기준)."))
    if notes:
        print("처리: 작업 세션에서 task-sync (base 따라가기·계획 다시 확인), 상위 세션에서 머지 순서. push 줄의 명령은 사람이 붙여넣는다")


# ---------- 자기 검사 ----------

def self_test():
    here = os.path.dirname(os.path.realpath(__file__))
    fm = parse(os.path.join(here, "..", "templates", "SPEC.md"))
    if fm is None:
        print("templates/SPEC.md: 머리말 없음")
        return 1
    missing = [k for k in FIELDS if k not in fm]
    if missing:
        print("templates/SPEC.md: 머리말에 없는 필드: " + ", ".join(missing))
        return 1
    if fm["status"] not in STATUSES:
        print("templates/SPEC.md: status 기본값이 허용값이 아님: " + fm["status"])
        return 1
    if group_of("/w/product-a/_local/task") != "product-a" or group_of("/w/_env/task") != "_env":
        print("group_of 규칙이 문서와 다름")
        return 1
    if not under("src/a/b.py", ["src/a"]) or under("src/ab.py", ["src/a"]):
        print("under(앞부분 일치) 규칙이 다름")
        return 1
    return git_test()


def git_test():
    """임시 repo에서 같은 줄을 바꾼 두 브랜치의 충돌과 base 앞섬을 잡는지."""
    with tempfile.TemporaryDirectory() as d:
        repo = os.path.join(d, "r")
        def g(*a):
            subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", *a],
                           check=True, capture_output=True)
        os.makedirs(repo)
        g("init", "-q", "-b", "main")
        with open(os.path.join(repo, "f.txt"), "w") as f:
            f.write("a\n")
        g("add", "."); g("commit", "-qm", "base")
        g("checkout", "-qb", "work")
        with open(os.path.join(repo, "f.txt"), "w") as f:
            f.write("work\n")
        g("commit", "-qam", "work")
        g("checkout", "-q", "main")
        with open(os.path.join(repo, "f.txt"), "w") as f:
            f.write("main\n")
        g("commit", "-qam", "main moved")
        g("checkout", "-qb", "mate", "main~1")
        with open(os.path.join(repo, "f.txt"), "w") as f:
            f.write("mate\n")
        g("commit", "-qam", "teammate")
        g("update-ref", "refs/remotes/origin/mate", "mate")
        g("checkout", "-q", "work")
        g("branch", "-qD", "mate")
        root = os.path.join(d, "grp", "_local", "task")
        os.makedirs(os.path.join(root, "t1"))
        with open(os.path.join(root, "t1", "SPEC.md"), "w") as f:
            f.write(f"---\nid: t1\nstatus: active\nrepo: r\nworktree: {repo}\nbase: main\ntouches: f.txt\ndepends: gone\n---\n")
        tasks, _ = collect([root])
        kinds = {k for k, _, _ in sync(tasks)}
        want = {"충돌", "base", "선행", "push", "타인"}
        if not want <= kinds:
            print(f"--sync 검사 실패: {sorted(want - kinds)}를 못 잡음")
            return 1
        mate = [m for k, _, m in sync(tasks) if k == "타인"]
        if not mate or "합치면 충돌" in mate[0] or "이미 충돌" not in mate[0]:
            print(f"타인 충돌 검사 실패: 기준과 이미 충돌하는 파일을 내 작업 충돌로 셈 ({mate})")
            return 1
        st = os.path.join(d, "state.json")
        notes = sync(tasks)
        if not changed_since(notes, st) or changed_since(notes, st):
            print("--changed-since 검사 실패: 처음엔 새 줄, 두 번째엔 없음이어야 함")
            return 1
    return 0


# ---------- 목록 ----------

def short(path):
    home = os.path.expanduser("~")
    return "~/" + os.path.relpath(path, home) if path.startswith(home + os.sep) else path


def main(argv):
    if "--self-test" in argv:
        return self_test()
    mode, tracker, group, roots = "open", None, None, []
    do_fetch, state, odays = False, None, 14
    it = iter(argv)
    for a in it:
        if a in ("--all", "--todo", "--sync"):
            mode = a[2:]
        elif a == "--fetch":
            do_fetch = True
        elif a == "--others-days":
            odays = int(next(it, "14"))
        elif a == "--changed-since":
            state = next(it, None)
        elif a == "--tracker":
            tracker = next(it, None)
        elif a == "--group":
            group = next(it, None)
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
    every, skipped = collect(roots)
    tasks = [t for t in every if not group or t["group"] == group]
    bad = [f"{t['group']}/{t['fm']['id']}: status '{t['fm'].get('status', '')}'"
           for t in tasks if t["fm"].get("status", "") not in STATUSES]
    if mode == "sync":
        if tracker:
            tasks = [t for t in tasks if t["fm"].get("tracker", "") == tracker]
        if do_fetch:
            fetch_all(tasks)
        notes = sync(tasks, odays, every)
        print_sync(notes, sum(t["fm"].get("status") in LIVE for t in tasks), do_fetch)
        for b in bad:
            print("주의: " + b)
        if state:
            new = changed_since(notes, state)
            print(f"\n지난 실행 뒤 새로 생긴 줄 {len(new)}개" + "".join("\n- " + n.replace("|", " · ") for n in new))
            return 0 if new else 1
        return 0
    rows = []
    for t in tasks:
        fm, d, st = t["fm"], t["dir"], t["fm"].get("status", "")
        if mode == "open" and st not in OPEN:
            continue
        if mode == "todo" and st != "todo":
            continue
        if tracker and fm.get("tracker", "") != tracker:
            continue
        newest = max(os.path.getmtime(os.path.join(d, f)) for f in os.listdir(d))
        rows.append([t["group"], fm["id"], fm.get("parent", "") or "-", st, fm.get("size", ""), fm.get("tracker", "") or "-",
                     fm.get("repo", ""), time.strftime("%Y-%m-%d", time.localtime(newest)),
                     fm.get("title", ""), short(d)])
    head = ["group", "id", "parent", "status", "size", "tracker", "repo", "updated", "title", "folder"]
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    order = {"active": 0, "paused": 1, "todo": 2, "done": 3, "dropped": 4}
    rows.sort(key=lambda r: r[7], reverse=True)          # 최근에 바뀐 것부터
    rows.sort(key=lambda r: order.get(r[3], 9))         # 상태 순 (안정 정렬)
    for r in rows:
        print("| " + " | ".join(r) + " |")
    label = {"open": " (active·paused. 나중 작업은 --todo, 전체는 --all, 조율은 --sync)", "todo": " (todo)", "all": ""}[mode]
    print(f"\n{len(rows)}개{label}")
    if skipped:
        print(f"머리말 없는 폴더 {len(skipped)}개 (다른 형식): " + ", ".join(skipped))
    for b in bad:
        print("주의: " + b)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

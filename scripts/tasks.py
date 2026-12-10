#!/usr/bin/env python3
"""task 폴더의 머리말(SPEC.md, 없으면 README.md)을 읽어 작업 목록을 만든다. 상태 목록 문서를 손으로 쓰지 않기 위한 도구다.

사용:
  python3 -I tasks.py <task-root> [<task-root> ...]   # 진행 중(active, paused)
  python3 -I tasks.py --todo <task-root> ...          # 나중 작업(todo)
  python3 -I tasks.py --all <task-root> ...           # 전부(done, dropped 포함)
  python3 -I tasks.py --tracker PROJ-100 <task-root>  # 한 트래커 키(umbrella 상위 키) 아래 작업만
  python3 -I tasks.py --group <그룹> <task-root> ...   # 한 그룹만
  python3 -I tasks.py --self-test                     # 양식(templates/SPEC.md)이 파서와 맞는지
<task-root>는 작업 폴더들이 들어 있는 폴더다(셸 glob 가능: ~/work/*/_local/task).
그룹 = <task-root>가 `<그룹>/_reference/task`·`<그룹>/_local/task`면 <그룹>, 아니면 <task-root>의 상위 폴더 이름(예: `_env/task` → `_env`).
머리말이 없는 폴더는 세어서 마지막에 알려 준다(다른 형식의 옛 작업일 수 있다).
"""
import os
import re
import sys
import time

FIELDS = ["id", "title", "size", "status", "tracker", "tracker-mode", "repo", "branch", "worktree"]
STATUSES = {"todo", "active", "paused", "done", "dropped"}
OPEN = {"active", "paused"}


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
        out[k.strip()] = re.sub(r"\s+#.*$", "", v).strip()
    return out


LOCAL_DIRS = ("_reference", "_local")  # 그룹 안 로컬 문서 폴더 이름. 이 아래 task면 그 위가 그룹


def group_of(root):
    parts = os.path.normpath(root).split(os.sep)
    if len(parts) >= 3 and parts[-2] in LOCAL_DIRS:
        return parts[-3]
    return parts[-2] if len(parts) >= 2 else root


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
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    mode, tracker, group, roots = "open", None, None, []
    it = iter(argv)
    for a in it:
        if a in ("--all", "--todo"):
            mode = a[2:]
        elif a == "--tracker":
            tracker = next(it, None)
        elif a == "--group":
            group = next(it, None)
        else:
            roots.append(os.path.expanduser(a))
    if not roots:
        print(__doc__)
        return 2
    rows, skipped, bad = [], [], []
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
            st = fm.get("status", "")
            if st not in STATUSES:
                bad.append(f"{g}/{name}: status '{st}'")
            if mode == "open" and st not in OPEN:
                continue
            if mode == "todo" and st != "todo":
                continue
            if tracker and fm.get("tracker", "") != tracker:
                continue
            newest = max(os.path.getmtime(os.path.join(d, f)) for f in os.listdir(d))
            rows.append([g, fm.get("id") or name, st, fm.get("size", ""), fm.get("tracker", "") or "-",
                         fm.get("repo", ""), time.strftime("%Y-%m-%d", time.localtime(newest)),
                         fm.get("title", ""), os.path.relpath(d, os.path.expanduser("~"))])
    head = ["group", "id", "status", "size", "tracker", "repo", "updated", "title", "folder(~/)"]
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    order = {"active": 0, "paused": 1, "todo": 2, "done": 3, "dropped": 4}
    rows.sort(key=lambda r: r[6], reverse=True)          # 최근에 바뀐 것부터
    rows.sort(key=lambda r: order.get(r[2], 9))         # 상태 순 (안정 정렬)
    for r in rows:
        print("| " + " | ".join(r) + " |")
    label = {"open": " (active·paused. 나중 작업은 --todo, 전체는 --all)", "todo": " (todo)", "all": ""}[mode]
    print(f"\n{len(rows)}개{label}")
    if skipped:
        print(f"머리말 없는 폴더 {len(skipped)}개 (다른 형식): " + ", ".join(skipped))
    for b in bad:
        print("주의: " + b)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

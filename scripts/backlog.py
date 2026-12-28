#!/usr/bin/env python3
"""나중 일을 한 표로 모은다(읽기만). 흩어진 "나중"을 선별(task-capture B) 전에 한 번에 보기 위한 도구다.

사용:
  python3 -I backlog.py <inbox.md|task-root> ...             # 전부 한 표
  python3 -I backlog.py --summary <...>                       # 그룹별 한 줄(브리핑·예약 실행용)
  python3 -I backlog.py --stale 90 <...>                      # 버림 후보 기준 일수(기본 60, 0이면 안 봄)
  python3 -I backlog.py --group <그룹> | --parent <작업 ID> <...>  # 한 그룹 / 한 묶음(부모)만
  python3 -I backlog.py --code <repo> [--code <repo> ...] <...>  # 코드의 식별자 없는 TODO·FIXME도
  python3 -I backlog.py --json <...>                          # 기계용
  python3 -I backlog.py --self-test
인자: 파일이면 inbox, 폴더면 task 루트(tasks.py와 같은 규칙으로 그룹을 정한다). 셸 glob 가능.
모으는 것:
  inbox    열린 줄 `- [ ]`. 형식이 안 맞는 줄은 표시 "형식". 형식(templates/inbox.md):
           - [ ] YYYY-MM-DD (출처: <작업 ID>) [종류] 내용 — 근거 위치 — 보류: <이유> — 다시 볼 때: <조건> +재등장 YYYY-MM-DD (출처)
  todo     SPEC `status: todo` 작업. 나이는 작업 폴더가 마지막으로 바뀐 뒤
  DoD 3    done·dropped 작업 폴더 *.md에 남은 미체크 `- [ ]` (남은 일을 분리하지 않음)
  코드     --code repo의 `TODO`·`FIXME` 중 `TODO(` 형식(식별자)이 아닌 것
버림 후보: 나이 > --stale, 다시 볼 조건 없음(`?` 포함), 재등장 0, 종류가 보안이 아님. 판단은 사람이 한다(task-capture B).
부모: 출처 작업 SPEC의 `parent:`. --parent <id>는 부모가 id이거나 출처가 id인 항목만.
"""
import datetime
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

_spec = importlib.util.spec_from_file_location("tasks", os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.py"))
tasks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tasks)

KINDS = ["개선", "부채", "결정", "확인", "보안"]
LINE = re.compile(r"^- \[ \] (\d{4}-\d{2}-\d{2})\s*(?:\((?:출처:\s*)?([^)]*)\))?\s*(?:\[([^\]]+)\])?\s*(.*)$")
AGAIN = re.compile(r"\s*\+재등장 (\d{4}-\d{2}-\d{2})(?:\s*\([^)]*\))?")
CODE = re.compile(r"\b(TODO|FIXME)\b(?!\()")
WIDTH = 70


def days(since, today):
    return (today - since).days


def mtime_date(path):
    newest = os.path.getmtime(path)
    if os.path.isdir(path):
        for base, dirs, files in os.walk(path):
            for f in files:
                newest = max(newest, os.path.getmtime(os.path.join(base, f)))
    return datetime.date.fromtimestamp(newest)


def item(src, group, kind, age, source, text, where, cond="", again=0, parent="", mark=""):
    return {"from": src, "group": group, "kind": kind, "age": age, "source": source, "text": text.strip(),
            "cond": cond, "again": again, "parent": parent, "where": where, "mark": mark}


def read_inbox(path, today, parent_of):
    group = tasks.group_of(path)
    out, fence = [], False
    with open(path, encoding="utf-8") as f:
        for n, raw in enumerate(f, 1):
            line = raw.rstrip("\n")
            if line.startswith("```"):
                fence = not fence
            if fence or not re.match(r"^[-*] ", line) or re.match(r"^[-*] \[[xX]\]", line):
                continue
            where = f"{tasks.short(path)}:{n}"
            m = LINE.match(line)
            if not m:
                out.append(item("inbox", group, "?", None, "", re.sub(r"^[-*] (\[ \] )?", "", line), where, mark="형식"))
                continue
            date, source, kind, rest = m.groups()
            again = AGAIN.findall(rest)
            rest = AGAIN.sub("", rest)
            parts = [p.strip() for p in rest.split(" — ")]
            text, cond, hold = parts[0], "", ""
            for p in parts[1:]:
                if p.startswith("다시 볼 때:"):
                    cond = p.split(":", 1)[1].strip()
                elif p.startswith("보류:"):
                    hold = p.split(":", 1)[1].strip()
            source = (source or "").strip()
            try:
                age, mark = days(datetime.date.fromisoformat(date), today), ""
            except ValueError:
                age, mark = None, "형식"
            if kind is not None and kind not in KINDS:
                mark = (mark + ", " if mark else "") + "종류?"
            it = item("inbox", group, kind or "-", age, source, text, where, cond, len(again), parent_of.get(source, ""), mark)
            it["hold"] = hold
            out.append(it)
    return out


def read_tasks(roots, today):
    every, _ = tasks.collect(roots)
    out = []
    for t in every:
        fm, st = t["fm"], t["fm"].get("status", "")
        if st == "todo":
            out.append(item("todo", t["group"], "todo", days(mtime_date(t["dir"]), today), fm["id"], fm.get("title", ""),
                            tasks.short(t["dir"]), parent=fm.get("parent", "")))
        elif st in ("done", "dropped"):
            for base, dirs, files in os.walk(t["dir"]):
                for f in sorted(files):
                    if not f.endswith(".md"):
                        continue
                    p = os.path.join(base, f)
                    with open(p, encoding="utf-8", errors="replace") as fh:
                        for n, line in enumerate(fh, 1):
                            m = re.match(r"^\s*[-*] \[ \] (.*)", line)
                            if m:
                                out.append(item("dod", t["group"], "DoD 3", days(mtime_date(p), today), fm["id"], m.group(1),
                                                f"{tasks.short(p)}:{n}", parent=fm.get("parent", ""), mark=st))
    return every, out


def read_code(repo):
    r = subprocess.run(["git", "-C", repo, "grep", "-n", "-I", "-E", r"\b(TODO|FIXME)\b"], capture_output=True, text=True)
    out, name = [], os.path.basename(os.path.normpath(repo))
    for line in r.stdout.splitlines():
        path, n, text = (line.split(":", 2) + ["", ""])[:3]
        if CODE.search(text):
            out.append(item("code", name, "코드", None, "", text.strip(), f"{tasks.short(os.path.join(repo, path))}:{n}", mark="식별자 없음"))
    return out


def gather(paths, code, today):
    files = [p for p in paths if os.path.isfile(p)]
    roots = [p for p in paths if os.path.isdir(p)]
    every, rows = read_tasks(roots, today)
    parent_of = {t["fm"]["id"]: t["fm"].get("parent", "") for t in every}
    out = []
    for f in files:
        out += read_inbox(f, today, parent_of)
    out += rows
    for repo in code:
        out += read_code(repo)
    return out


def mark_stale(rows, stale):
    if stale <= 0:
        return
    for r in rows:
        if (r["kind"] not in ("보안", "코드") and r["age"] is not None and r["age"] > stale
                and r["cond"] in ("", "?") and r["again"] == 0):
            r["mark"] = (r["mark"] + ", " if r["mark"] else "") + "버림 후보"


def cut(s):
    s = s.replace("|", "\\|")
    return s if len(s) <= WIDTH else s[:WIDTH - 1] + "…"


ORDER = {"보안": 0, "부채": 1, "개선": 2, "결정": 3, "확인": 4, "todo": 5, "DoD 3": 6, "-": 7, "?": 8, "코드": 9}


def table(rows):
    head = ["그룹", "종류", "나이", "출처", "내용", "조건", "재등장", "부모", "위치", "표시"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    rows = sorted(rows, key=lambda r: -(r["age"] or 0))
    rows = sorted(rows, key=lambda r: (r["group"], ORDER.get(r["kind"], 7)))
    for r in rows:
        lines.append("| " + " | ".join([r["group"], r["kind"], "-" if r["age"] is None else str(r["age"]),
                                        r["source"] or "-", cut(r["text"]), cut(r["cond"]) or "-", str(r["again"]),
                                        r["parent"] or "-", r["where"], r["mark"] or ""]) + " |")
    return "\n".join(lines)


def summary(rows):
    groups = {}
    for r in rows:
        groups.setdefault(r["group"], []).append(r)
    out = []
    for g in sorted(groups):
        rs = groups[g]
        n = lambda f: sum(1 for r in rs if f(r))
        ages = [r["age"] for r in rs if r["age"] is not None and r["kind"] != "todo"]
        parts = [f"inbox {n(lambda r: r['from'] == 'inbox')}", f"todo {n(lambda r: r['from'] == 'todo')}",
                 f"DoD3 {n(lambda r: r['from'] == 'dod')}"]
        if any(r["from"] == "code" for r in rs):
            parts.append(f"코드 {n(lambda r: r['from'] == 'code')}")
        parts += [f"형식 {n(lambda r: '형식' in r['mark'])}", f"버림 후보 {n(lambda r: '버림 후보' in r['mark'])}",
                  f"재등장 {n(lambda r: r['again'] > 0)}"]
        out.append(f"{g}: " + ", ".join(parts) + (f", 가장 오래된 {max(ages)}일" if ages else ""))
    return "\n".join(out) or "나중 일 없음"


def self_test():
    today = datetime.date(2026, 3, 1)
    with tempfile.TemporaryDirectory() as tmp:
        g = os.path.join(tmp, "grp", "_local")
        os.makedirs(os.path.join(g, "task", "a"))
        os.makedirs(os.path.join(g, "task", "b"))
        os.makedirs(os.path.join(g, "task", "c"))
        with open(os.path.join(g, "inbox.md"), "w", encoding="utf-8") as f:
            f.write("# inbox\n\n> - [ ] 양식 설명 줄\n\n"
                    "- [ ] 2026-02-20 (출처: c) [부채] 캐시 키 정리 — src/x.py:3 — 보류: 범위 밖 — 다시 볼 때: 캐시 교체 +재등장 2026-02-25 (b)\n"
                    "- [ ] 2025-11-01 (a) 옛 형식 줄 — log\n"
                    "- [ ] 2025-11-01 (출처: a) [보안] 오래된 보안 항목 — x\n"
                    "- [x] 2026-01-01 (출처: a) 끝난 줄\n"
                    "- 날짜 없는 줄\n"
                    "```\n- [ ] 2026-01-01 코드 블록 안\n```\n")
        for name, st, extra, body in (("a", "done", "", "- [x] 됨\n- [ ] 남은 일\n"), ("b", "todo", "parent: p\n", ""),
                                      ("c", "active", "parent: p\n", "- [ ] 진행 중 체크는 안 셈\n")):
            with open(os.path.join(g, "task", name, "SPEC.md"), "w", encoding="utf-8") as f:
                f.write(f"---\nid: {name}\ntitle: 작업 {name}\nstatus: {st}\n{extra}---\n{body}")
        repo = os.path.join(tmp, "repo")
        os.makedirs(repo)
        with open(os.path.join(repo, "m.py"), "w") as f:
            f.write("# TODO: 이름 없음\n# TODO(t1): 식별자 있음\n# FIXME 고칠 것\n")
        subprocess.run(["git", "init", "-q", repo], check=True)
        subprocess.run(["git", "-C", repo, "add", "."], check=True)
        rows = gather([os.path.join(g, "inbox.md"), os.path.join(g, "task")], [repo], today)
        mark_stale(rows, 60)
        got = sorted((r["kind"], r["text"], r["mark"], r["again"], r["parent"], r["cond"]) for r in rows)
        want = sorted([("부채", "캐시 키 정리", "", 1, "p", "캐시 교체"),
                       ("-", "옛 형식 줄", "버림 후보", 0, "", ""),
                       ("보안", "오래된 보안 항목", "", 0, "", ""),
                       ("?", "날짜 없는 줄", "형식", 0, "", ""),
                       ("DoD 3", "남은 일", "done", 0, "", ""),
                       ("todo", "작업 b", "", 0, "p", ""),
                       ("코드", "# TODO: 이름 없음", "식별자 없음", 0, "", ""),
                       ("코드", "# FIXME 고칠 것", "식별자 없음", 0, "", "")])
        if got != want:
            print("backlog.py 검사 실패:\n  got  " + repr(got) + "\n  want " + repr(want))
            return 1
        s = summary(rows)
        if "grp: inbox 4, todo 1, DoD3 1" not in s or "버림 후보 1" not in s:
            print("backlog.py --summary 검사 실패: " + s)
            return 1
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    paths, code, group, parent = [], [], None, None
    stale, mode, today = 60, "table", datetime.date.today()
    it = iter(argv)
    for a in it:
        if a in ("--summary", "--json"):
            mode = a[2:]
        elif a == "--stale":
            stale = int(next(it, "60"))
        elif a == "--group":
            group = next(it, None)
        elif a == "--parent":
            parent = next(it, None)
        elif a == "--code":
            code.append(os.path.expanduser(next(it, "")))
        elif a == "--today":
            today = datetime.date.fromisoformat(next(it, ""))
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        elif a.startswith("-"):
            print(f"모르는 옵션: {a}\n" + __doc__, file=sys.stderr)
            return 2
        else:
            paths.append(os.path.expanduser(a))
    if not paths and not code:
        print(__doc__)
        return 2
    rows = gather(paths, code, today)
    mark_stale(rows, stale)
    if group:
        rows = [r for r in rows if r["group"] == group]
    if parent:
        rows = [r for r in rows if parent in (r["parent"], r["source"])]
    if mode == "json":
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    elif mode == "summary":
        print(summary(rows))
    else:
        print(table(rows))
        print(f"\n{len(rows)}개. 선별은 task-capture B(이미 됨·낡음 → 목표 적합 → 위험·이자 → 조건 → 개선 묶음)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

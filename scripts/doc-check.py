#!/usr/bin/env python3
"""README가 실제 repo와 어긋나지 않는지 본다 (읽기만).

사용: python3 -I scripts/doc-check.py [<repo 폴더>]   |   python3 -I scripts/doc-check.py --self-test
README.md와 README.en.md 둘 다에서
  1. 표에 적은 skill, agent, 스크립트, 양식, 도구 어댑터가 실제 파일과 같다 (빠진 것, 없어진 것)
     skill은 칸 하나가 `이름`뿐인 표에서, 나머지는 첫 칸이 그 폴더를 링크한 줄에서 찾는다
  2. skill·agent 개수를 적지 않았다 (늘 때마다 틀린다. 목록이 원본이다)
  3. 두 언어의 `##` 절 수, 연결한 repo 안 파일이 같다 (한쪽만 고친 것을 잡는다)
어긋남이 없으면 아무것도 출력하지 않고 exit 0, 있으면 exit 1.
"""
import glob
import os
import re
import sys
import tempfile

READMES = ("README.md", "README.en.md")
COUNT = re.compile(r"(?:skills?|agents?|스킬|에이전트)\s*\d+\s*개|\d+\s*개의?\s*(?:sub)?(?:skill|agent|스킬|에이전트)"
                   r"|\b\d+\s+(?:agent\s+)?(?:skills|subagents|agents)\b", re.I)


def actual(root):
    """종류별 실제 이름. test-로 시작하는 스크립트는 repo 내부용이라 뺀다."""
    def ls(*patterns):
        return [p for pat in patterns for p in glob.glob(os.path.join(root, pat))]
    base = os.path.basename
    return {
        "skill": {base(os.path.dirname(p)) for p in ls("skills/*/SKILL.md")},
        "agent": {base(p)[:-3] for p in ls("adapters/claude-code/agents/*.md")} - {"README"},
        "스크립트": {base(p) for p in ls("scripts/*.py", "scripts/*.sh") if not base(p).startswith("test-")},
        "양식": {base(p) for p in ls("templates/*.md")},
        "어댑터": {base(os.path.dirname(p)) for p in ls("adapters/*/README.md")},
    }


def listed(text):
    """README 표에 적힌 이름."""
    out = {k: set() for k in ("skill", "agent", "스크립트", "양식", "어댑터")}
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("| ").split("|")]
        head, rest = cells[0], " ".join(cells[1:])
        ticks = set(re.findall(r"`([^`]+)`", rest))
        if "](adapters/claude-code/agents/" in head:
            out["agent"] |= ticks
        elif "](scripts/)" in head:
            out["스크립트"] |= {t for t in ticks if t.endswith((".py", ".sh"))}
        elif "](templates/)" in head:
            out["양식"] |= {t for t in ticks if t.endswith(".md")}
        elif "](adapters/)" in head:
            out["어댑터"] |= set(re.findall(r"\]\(adapters/([^/)]+)/README\.md\)", rest))
        elif not head.startswith("["):
            out["skill"] |= {m.group(1) for c in cells for m in [re.fullmatch(r"`([a-z][a-z-]+)`", c)] if m}
    return out


def check(root):
    text = {}
    for f in READMES:
        path = os.path.join(root, f)
        if not os.path.exists(path):
            return [f"{f}: 없음"]
        with open(path, encoding="utf-8") as fh:
            text[f] = re.sub(r"```.*?```", "", fh.read(), flags=re.S)
    errs, real = [], actual(root)
    for f, t in text.items():
        for kind, names in listed(t).items():
            errs += [f"{f}: 표에 없는 {kind}: {n}" for n in sorted(real[kind] - names)]
            errs += [f"{f}: 표에는 있는데 실제로 없는 {kind}: {n}" for n in sorted(names - real[kind])]
        errs += [f"{f}: 개수를 적음 \"{m.group(0)}\" (목록만 둔다)" for m in COUNT.finditer(t)]
    ko, en = (text[f] for f in READMES)
    heads = [len(re.findall(r"^## ", t, re.M)) for t in (ko, en)]
    if heads[0] != heads[1]:
        errs.append(f"절 수가 다름: {READMES[0]} {heads[0]}, {READMES[1]} {heads[1]}")
    links = [set(re.findall(r"\]\((?![a-z]+:|#)([^)#\s]+)", t)) - set(READMES) for t in (ko, en)]
    for f, only in ((READMES[1], links[0] - links[1]), (READMES[0], links[1] - links[0])):
        errs += [f"{f}: 다른 언어에 있는 링크가 없음: {x}" for x in sorted(only)]
    return errs


def self_test():
    with tempfile.TemporaryDirectory() as d:
        def put(path, body=""):
            p = os.path.join(d, path)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(body)
        put("skills/task-a/SKILL.md")
        put("adapters/tool/README.md")
        put("adapters/claude-code/agents/checker.md")
        put("scripts/run.py")
        put("scripts/test-run.sh")
        put("templates/SPEC.md")
        good = ("## 1\n| 시작 | `task-a` | `SPEC.md` 등 |\n"
                "| [a](adapters/claude-code/agents/README.md) | `checker` |\n| [s](scripts/) | `run.py`(목록) |\n"
                "| [t](templates/) | `SPEC.md` |\n| [d](adapters/) | [tool](adapters/tool/README.md) |\n")
        cases = [
            ("맞는 것", good, good, None),
            ("표에서만 빠진 skill", good.replace("| `task-a` |", "| - |") + "`task-a`\n", good, "README.md: 표에 없는 skill: task-a"),
            ("없어진 skill", good + "| x | `task-ghost` | y |\n", good, "실제로 없는 skill: task-ghost"),
            ("빠진 스크립트", good, good.replace("`run.py`", ""), "README.en.md: 표에 없는 스크립트: run.py"),
            ("없어진 스크립트", good.replace("`run.py`", "`run.py` `old.sh`"), good, "실제로 없는 스크립트: old.sh"),
            ("빠진 agent", good.replace("`checker`", ""), good, "표에 없는 agent: checker"),
            ("표에서만 빠진 양식", good.replace("| [t](templates/) | `SPEC.md` |", "| [t](templates/) | - |"), good, "표에 없는 양식: SPEC.md"),
            ("빠진 어댑터", good.replace("[tool](adapters/tool/README.md)", ""), good, "표에 없는 어댑터: tool"),
            ("한국어 개수", good + "skill 3개\n", good, "개수를 적음"),
            ("한국어 개수, 다른 어순", good + "13개의 스킬\n", good, "개수를 적음"),
            ("영어 개수", good, good + "10 Agent Skills\n", "개수를 적음"),
            ("절 수", good + "## 2\n", good, "절 수가 다름"),
            ("코드 블록 안의 ##은 절이 아니다", good + "```\n## x\n```\n", good, None),
            ("한쪽만 있는 링크", good + "[m](METHOD.md)\n", good, "README.en.md: 다른 언어에 있는 링크가 없음: METHOD.md"),
        ]
        for name, ko, en, want in cases:
            put("README.md", ko)
            put("README.en.md", en)
            got = check(d)
            if (want is None and got) or (want and not any(want in g for g in got)):
                print(f"자기 검사 실패: {name}: {got}")
                return 1
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    if argv and argv[0].startswith("-"):
        print(__doc__)
        return 0 if argv[0] in ("-h", "--help") else 2
    root = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    errs = check(root)
    for e in errs:
        print(e)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

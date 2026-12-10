#!/usr/bin/env python3
"""설치된 skill들의 트리거 문구가 겹치는지 본다. 겹치면 엉뚱한 skill이 불릴 수 있다.

사용: python3 -I skill-overlap.py [<skills 폴더> ...]   (기본: ~/.claude/skills)
description 안의 "따옴표 문구"와 `트리거:` 뒤 쉼표 목록을 트리거로 본다. 두 skill 이상에 같은 문구가 있으면 출력한다.
고치는 법: 한쪽 description에 대상을 좁히는 말(예: "task 폴더 작업을", "티켓만")을 넣거나 겹치는 문구를 뺀다.
겹침이 없으면 아무것도 출력하지 않고 exit 0, 있으면 exit 1.
"""
import glob
import os
import re
import sys


def triggers(desc):
    out = {p.strip() for p in re.findall(r'"([^"]{2,40})"', desc)}
    m = re.search(r"(?:트리거|Triggers? on phrases like)\s*:\s*(.*)$", desc, re.I)
    if m:
        out |= {p.strip(' ."') for p in re.split(r"[,，]", m.group(1))}
    return {p.lower() for p in out if 2 <= len(p) <= 40}


def main(argv):
    roots = [os.path.expanduser(a) for a in argv] or [os.path.expanduser("~/.claude/skills")]
    seen = {}
    for root in roots:
        for f in sorted(glob.glob(os.path.join(root, "*", "SKILL.md"))):
            try:
                text = open(f, encoding="utf-8").read()
            except OSError:
                continue
            m = re.match(r"---\n(.*?)\n---\n", text, re.S)
            if not m:
                continue
            head = m.group(1)
            nm = re.search(r"^name:\s*(.+)$", head, re.M)
            name = nm.group(1).strip() if nm else os.path.basename(os.path.dirname(f))
            dm = re.search(r"^description:\s*[|>]?[-+]?\s*(.*?)(?=^\S[\w-]*:|\Z)", head, re.S | re.M)
            desc = " ".join((dm.group(1) if dm else "").split())
            for t in triggers(desc):
                seen.setdefault(t, set()).add(name)
    hits = sorted((t, sorted(n)) for t, n in seen.items() if len(n) > 1)
    for t, names in hits:
        print(f'"{t}": {", ".join(names)}')
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

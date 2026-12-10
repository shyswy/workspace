#!/usr/bin/env python3
"""브랜치가 base 뒤로 바꾼 것을 사람이 읽기 좋게 요약한다 (읽기만). 작업 보고(REPORT.md)의 "파일 지도"와 MR 설명에 쓴다.

사용:
  python3 -I change-map.py [<repo 폴더>] [--base origin/main] [--depth 2]
출력: 폴더별 바뀐 파일 수와 +/- 줄 수(테스트·문서·설정 표시), 커밋 목록(유형별 개수), 미커밋 변경.
"""
import os
import re
import subprocess
import sys


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def kind(path):
    p = path.lower()
    if re.search(r"(^|/)(tests?|__tests__|spec)(/|$)|(_test|\.test|\.spec|test_)[^/]*$", p):
        return "테스트"
    if p.endswith((".md", ".rst", ".txt")) or p.startswith("docs/"):
        return "문서"
    if p.endswith((".yml", ".yaml", ".toml", ".json", ".ini", ".cfg", ".env.example")) or "dockerfile" in p or p.startswith("."):
        return "설정"
    return "코드"


def main(argv):
    repo, base, depth = ".", None, 2
    it = iter(argv)
    for a in it:
        if a == "--base":
            base = next(it, None)
        elif a == "--depth":
            depth = int(next(it, "2"))
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        else:
            repo = os.path.expanduser(a)
    if not git(repo, "rev-parse", "--git-dir"):
        print(f"git repo가 아님: {repo}")
        return 2
    if base is None:
        head = git(repo, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD")
        base = head or "origin/main"
    mb = git(repo, "merge-base", base, "HEAD")
    if not mb:
        print(f"base를 못 찾음: {base} (--base로 지정)")
        return 2

    dirs, kinds = {}, {}
    for line in git(repo, "diff", "--numstat", mb, "HEAD").splitlines():
        add, rem, path = line.split("\t", 2)
        path = path.split(" => ")[-1].rstrip("}")
        a = int(add) if add.isdigit() else 0
        r = int(rem) if rem.isdigit() else 0
        key = "/".join(path.split("/")[:depth]) if "/" in path else "(루트)"
        d = dirs.setdefault(key, [0, 0, 0, set()])
        d[0] += 1; d[1] += a; d[2] += r; d[3].add(kind(path))
        k = kinds.setdefault(kind(path), [0, 0, 0])
        k[0] += 1; k[1] += a; k[2] += r

    commits = git(repo, "log", "--reverse", "--format=%h\t%s", f"{mb}..HEAD").splitlines()
    types = {}
    for c in commits:
        m = re.match(r"[0-9a-f]+\t(\w+)(\(|!|:)", c)
        t = m.group(1) if m else "기타"
        types[t] = types.get(t, 0) + 1

    print(f"base `{base}` (갈라진 곳 {mb[:7]}) → HEAD: 커밋 {len(commits)}개, 파일 {sum(v[0] for v in dirs.values())}개\n")
    print("| 폴더 | 파일 | +줄 | -줄 | 종류 |")
    print("|---|---:|---:|---:|---|")
    for key, (n, a, r, ks) in sorted(dirs.items(), key=lambda x: -(x[1][1] + x[1][2])):
        print(f"| `{key}` | {n} | {a} | {r} | {', '.join(sorted(ks))} |")
    print("\n| 종류 | 파일 | +줄 | -줄 |")
    print("|---|---:|---:|---:|")
    for k, (n, a, r) in sorted(kinds.items()):
        print(f"| {k} | {n} | {a} | {r} |")
    if commits:
        print("\n커밋 유형: " + ", ".join(f"{t} {n}" for t, n in sorted(types.items(), key=lambda x: -x[1])))
        for c in commits:
            h, s = c.split("\t", 1)
            print(f"- `{h}` {s}")
    dirty = git(repo, "status", "--porcelain").splitlines()
    if dirty:
        print(f"\n미커밋 변경 {len(dirty)}개: " + ", ".join(x[3:] for x in dirty[:10]) + (" …" if len(dirty) > 10 else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

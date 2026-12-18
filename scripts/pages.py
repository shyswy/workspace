#!/usr/bin/env python3
"""페이지(아티팩트) 목록 파일로 목차 HTML을 만든다. 네트워크는 쓰지 않는다.

사용:
  python3 -I pages.py new --title "[안내·grp] 주제" -o page.html     # 페이지 틀(assets/page.html)에 CSS를 넣어 새 파일
  python3 -I pages.py build <registry.yaml> [--live live.json] -o hub.html   # 프로젝트 목차 (그 목록 파일만)
  python3 -I pages.py top <registry.yaml> ... [--live live.json] -o hub.html  # 맨 위 목차 (여러 목록 파일을 그룹별로)
  python3 -I pages.py check <registry.yaml> ... [--live live.json]           # 형식 오류와 live 대조만 표로
  python3 -I pages.py --self-test

목록 파일 (YAML):
  group: <그룹 이름>                  # 이 파일의 항목은 이 그룹에만 나온다(제목 접두사로 묶지 않는다)
  hub: {url: <프로젝트 목차 링크>, slug: <id>}   # 프로젝트 목차가 있으면
  pages:
    - url: https://...                # 필수
      slug: <id>                      # live 대조용(권장)
      title: <주제>                    # 접두사 [목적·그룹] 뺀 것
      purpose: 보고|공유|인계|안내|현황
      status: 현재|참고|낡음            # 기본 현재
      updated: YYYY-MM-DD
      src: <원본 위치>
      summary: <한 줄>                 # 선택
      main: true                      # 선택, 그룹당 하나: 프로젝트 목차 맨 위 live embed
      owner: me|<이름>                 # 기본 me. 남의 페이지는 "참고" 칸에 링크만
      newer: https://...              # 선택: 이 페이지를 대체한 최신 페이지. 카드에 "최신:" 링크
  status는 페이지 내용(배너, 정본 여부)을 보고 정한다. 목차는 현재 → 참고 → 낡음 순, 낡음은 흐리게.

live.json: 페이지 도구의 목록 결과(artifacts 배열, 또는 그것을 담은 객체). 항목의 slug·url·title·rel(mine|shared)을 본다.
  목록에 있는데 live에 없음 → 끊김 / 제목이 [목적·그룹] 주제와 다름 → 제목 다름 / live의 내 페이지인데 어느 목록에도 없음 → 미등록.
  제목이 "[목록"으로 시작하는 페이지는 목차 자신이라 미등록에서 뺀다.
종료 코드: 형식 오류가 있으면 1, 아니면 0 (끊김·미등록은 표시만 한다).
"""
import datetime
import hashlib
import html
import json
import os
import sys
import tempfile

PURPOSES = ["보고", "공유", "인계", "안내", "현황"]
PURPOSE_WHAT = {
    "보고": "한 작업에서 무엇을 왜 바꿨나. 작업 보고서의 보기 좋은 사본.",
    "공유": "팀에 보여줄 결과: 분석·비교, 도입 설명, 장애 원인.",
    "인계": "다른 사람이 이어받을 때 읽는 안내.",
    "안내": "구조나 사용법을 그림으로 보는 설명.",
    "현황": "계속 다시 보는 상태판: 할 일, 조율 표, 지표.",
}
STATUSES = {"현재": "now", "참고": "ref", "낡음": "old"}
COLORS = ["#3a86ff", "#ff5c8a", "#2bb3a3", "#f2a541", "#8f6bff", "#5aa832", "#e0607e", "#4aa3c8"]
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "skills", "artifact-pages", "assets")
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
         '<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@700&family=Inter:wght@400;600'
         '&family=Noto+Sans+KR:wght@400;700&display=swap" rel="stylesheet">')


def esc(s):
    return html.escape(str(s), quote=True)


def read_css():
    with open(os.path.join(ASSETS, "page.css"), encoding="utf-8") as f:
        return f.read()


# ---------- 읽기와 검사 ----------

def load_yaml(path):
    try:
        import yaml
    except ImportError:
        sys.exit("PyYAML이 필요하다: python3 -m pip install --user pyyaml")
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def validate(reg, path):
    """목록 파일 하나의 형식 오류 목록."""
    errs = []
    if not isinstance(reg, dict):
        return [f"{path}: 최상위가 매핑이 아님"]
    if not str(reg.get("group") or "").strip():
        errs.append(f"{path}: group 없음")
    pages = reg.get("pages") or []
    if not isinstance(pages, list):
        return errs + [f"{path}: pages가 목록이 아님"]
    seen, mains = set(), 0
    for i, p in enumerate(pages, 1):
        where = f"{path}: pages[{i}]"
        if not isinstance(p, dict):
            errs.append(f"{where}: 매핑이 아님")
            continue
        url = str(p.get("url") or "")
        if not url.startswith("https://"):
            errs.append(f"{where}: url이 없거나 https://가 아님")
        if not str(p.get("title") or "").strip():
            errs.append(f"{where}: title 없음")
        if p.get("purpose") not in PURPOSES:
            errs.append(f"{where}: purpose는 {'|'.join(PURPOSES)} 중 하나")
        if p.get("status", "현재") not in STATUSES:
            errs.append(f"{where}: status는 {'|'.join(STATUSES)} 중 하나")
        if not str(p.get("updated") or "").strip():
            errs.append(f"{where}: updated 없음")
        key = p.get("slug") or url
        if key in seen:
            errs.append(f"{where}: 같은 페이지가 두 번 ({key})")
        seen.add(key)
        if p.get("main"):
            mains += 1
            if p.get("status", "현재") != "현재":
                errs.append(f"{where}: main인데 status가 현재가 아님")
        if p.get("newer") and not str(p["newer"]).startswith("https://"):
            errs.append(f"{where}: newer가 https://가 아님")
    if mains > 1:
        errs.append(f"{path}: main이 {mains}개 (그룹당 하나)")
    hub = reg.get("hub")
    if hub and not str((hub or {}).get("url") or "").startswith("https://"):
        errs.append(f"{path}: hub.url이 없거나 https://가 아님")
    return errs


def load_live(path):
    if not path:
        return None
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("artifacts") or []
    return [a for a in data if isinstance(a, dict)]


def full_title(p, group):
    return f"[{p['purpose']}·{group}] {p['title']}"


def is_mine(p):
    return str(p.get("owner") or "me") == "me"


def scope_of(a):
    """도구의 link_fails_for 문장에서 공유 범위를 짐작한다. 모르면 빈 문자열."""
    s = str(a.get("link_fails_for") or "")
    if s == "everyone but the user":
        return "나만"
    if "outside the user's organization" in s:
        return "조직"
    if "people it is shared with" in s:
        return "특정인"
    return ""


def match(p, live):
    for a in live:
        if (p.get("slug") and a.get("slug") == p["slug"]) or (a.get("url") and a.get("url") == p.get("url")):
            return a
    return None


def annotate(regs, live):
    """항목마다 _live(찾은 항목), _issue(끊김/제목 다름)를 붙이고, 미등록 live 목록을 돌려준다."""
    for reg in regs:
        for p in reg.get("pages") or []:
            NEWER_TITLES[p.get("url")] = p.get("title")
    if live is None:
        return []
    known = set()
    for reg in regs:
        hub = reg.get("hub") or {}
        known.update(x for x in (hub.get("slug"), hub.get("url")) if x)
        for p in reg.get("pages") or []:
            a = match(p, live)
            p["_live"] = a
            known.update(x for x in (p.get("slug"), p.get("url")) if x)
            if a is None:
                p["_issue"] = "끊김"
            elif is_mine(p) and a.get("title") != full_title(p, reg["group"]):
                p["_issue"] = "제목 다름"
    return [a for a in live
            if a.get("rel", "mine") == "mine"
            and a.get("slug") not in known and a.get("url") not in known
            and not str(a.get("title") or "").startswith("[목록")]


# ---------- 그리기 ----------

def doc(title, search, body, embed_js=""):
    return (
        "<!DOCTYPE html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{esc(title)}</title>\n<meta name=\"claude:search\" content=\"{esc(search)}\">\n{FONTS}\n<style>\n"
        ":root{color-scheme:light dark}:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}\n"
        "body{margin:0;overflow-x:clip}\n" + read_css() + "</style>\n</head>\n<body class=\"ap\">\n"
        + body + embed_js + "</body>\n</html>\n")


def pid(p):
    """카드 앵커. 목차에서 눌러 바로 그 카드로 간다(ASCII만, 해시 규칙)."""
    return "p-" + hashlib.sha1(str(p.get("slug") or p["url"]).encode()).hexdigest()[:8]


def status_tag(p):
    if p.get("_issue"):
        return f'<span class="tag bad">{esc(p["_issue"])}</span>'
    st = p.get("status", "현재")
    return f'<span class="tag {STATUSES.get(st, "now")}">{esc(st)}</span>'


ORDER = {"현재": 0, "참고": 1, "낡음": 2}


def ordered(ps):
    """현재 → 참고 → 낡음, 같은 상태 안에서는 최근 갱신 먼저."""
    ps = sorted(ps, key=lambda p: str(p.get("updated")), reverse=True)
    return sorted(ps, key=lambda p: ORDER.get(p.get("status", "현재"), 1))


def toc_items(ps):
    out = []
    for p in ordered(ps):
        cls = ' class="old"' if p.get("status") == "낡음" else ""
        out.append(f'<li{cls}><a href="#{pid(p)}">{esc(p["title"])}</a>{status_tag(p)}</li>')
    return "".join(out)


def toc_col(title, href, color, n, inner, extra=""):
    return (f'<div class="toc-col" style="--c:{color}"><h3><i></i><a href="#{href}">{esc(title)}</a>'
            f'<span class="n">{n}</span></h3>{extra}<ol>{inner}</ol></div>')


UP = '<a class="up" href="#toc">↑ 목차</a>'


def card(p, group, color, big=False):
    a = p.get("_live") or {}
    tags = [f'<span class="tag {STATUSES.get(p.get("status", "현재"), "now")}">{esc(p.get("status", "현재"))}</span>']
    if p.get("_issue"):
        tags.append(f'<span class="tag bad">{esc(p["_issue"])}</span>')
    if not is_mine(p):
        tags.append(f'<span class="tag plain">{esc(p["owner"])}의 페이지</span>')
    sc = scope_of(a) if a else ""
    if sc:
        tags.append(f'<span class="tag plain">공유: {sc}</span>')
    meta = "".join(tags) + f'<span>{esc(p["purpose"])}</span><span>갱신 {esc(p["updated"])}</span>'
    if group:
        meta = f'<span class="tag plain">{esc(group)}</span>' + meta
    summary = f'<p>{esc(p["summary"])}</p>' if p.get("summary") else ""
    src = f'<p>원본 <code>{esc(p["src"])}</code></p>' if p.get("src") else ""
    if p.get("newer"):
        nt = NEWER_TITLES.get(p["newer"], "새 페이지")
        summary = f'<p class="newer">최신: <a href="{esc(p["newer"])}">{esc(nt)}</a></p>' + summary
    cls = ("card big" if big else "card") + (" old" if p.get("status") == "낡음" else "")
    return (f'<article class="{cls}" id="{pid(p)}" style="--c:{color}"><a href="{esc(p["url"])}">{esc(p["title"])}</a>'
            f'{summary}<div class="meta">{meta}</div>{src}</article>')


NEWER_TITLES = {}  # url → 제목. newer 링크 글자에 쓴다(annotate가 채움)


def cards(ps, group, color):
    ps = ordered(ps)
    if not ps:
        return '<p class="empty">아직 없다.</p>'
    return '<div class="cards">' + "".join(card(p, group, color) for p in ps) + "</div>"


def issues_box(regs, unregistered):
    rows = []
    for reg in regs:
        for p in reg.get("pages") or []:
            if p.get("_issue") == "끊김":
                rows.append(f"<li><b>끊김</b> {esc(reg['group'])} · {esc(p['title'])} — 도구 목록에 없다(삭제?)</li>")
            elif p.get("_issue") == "제목 다름":
                rows.append(f"<li><b>제목 다름</b> {esc(p['_live'].get('title'))} → 규칙 제목 "
                            f"<code>{esc(full_title(p, reg['group']))}</code></li>")
    for a in unregistered:
        rows.append(f"<li><b>미등록</b> <a href=\"{esc(a.get('url', ''))}\">{esc(a.get('title', ''))}</a> — 어느 목록 파일에도 없다</li>")
    if not rows:
        return ""
    return f'<div class="callout"><b>목록과 실제가 다르다 ({len(rows)})</b><ul>{"".join(rows)}</ul></div>'


def foot(sources, cmd):
    today = datetime.date.today().isoformat()
    src = " · ".join(f"<code>{esc(s)}</code>" for s in sources)
    return (f'<footer class="band alt foot"><div class="wrap"><p>만든 날 {today} · 목록 파일 {src}</p>'
            f"<p>이 목차는 손으로 고치지 않는다. 목록 파일을 고치고 <code>{esc(cmd)}</code>로 다시 만든다.</p></div></footer>\n")


def build(reg, path, live):
    group = reg["group"]
    pages = reg.get("pages") or []
    mine = [p for p in pages if is_mine(p)]
    others = [p for p in pages if not is_mine(p)]
    main = next((p for p in mine if p.get("main")), None)
    secs, cols = [], []
    for i, k in enumerate(PURPOSES):
        ps = [p for p in mine if p["purpose"] == k]
        if not ps:
            continue
        c, sid = COLORS[i % len(COLORS)], f"s-{i + 1}"
        cols.append(toc_col(k, sid, c, len(ps), toc_items(ps)))
        secs.append(f'<section class="band{" alt" if len(secs) % 2 else ""}" id="{sid}" style="--c:{c}"><div class="wrap">'
                    f'<h2><i></i>{k}{UP}</h2><p class="what">{PURPOSE_WHAT[k]}</p>{cards(ps, "", c)}</div></section>\n')
    if others:
        c = "#8a99a6"
        cols.append(toc_col("참고: 남의 페이지", "s-ref", c, len(others), toc_items(others)))
        secs.append(f'<section class="band{" alt" if len(secs) % 2 else ""}" id="s-ref" style="--c:{c}"><div class="wrap">'
                    f'<h2><i></i>참고: 남의 페이지{UP}</h2><p class="what">다른 사람이 공유해 준 페이지. 링크만 모은다.</p>'
                    f'{cards(others, "", c)}</div></section>\n')
    start = ""
    if main:
        start = (f'<p class="toc-start"><b>처음이면 여기부터</b> <a href="#{pid(main)}">{esc(main["title"])}</a>'
                 f'<span class="links"><a href="{esc(main["url"])}">열기 ↗</a><a href="#preview">여기서 미리보기 ↓</a></span></p>')
    body = (f'<header class="band hero slim"><div class="wrap"><h1>{esc(group)} 페이지</h1>'
            f'<p class="lede">{esc(group)} 프로젝트 페이지 {len(mine)}개{f" + 참고 {len(others)}개" if others else ""}. '
            '아래 목차에서 제목을 누르면 그 카드로 간다.</p></div></header>\n'
            f'<section class="band toc" id="toc"><div class="wrap">{start}'
            f'<nav class="toc-grid" aria-label="목차">{"".join(cols)}</nav>{issues_box([reg], [])}</div></section>\n')
    body += "".join(secs)
    embed_js = ""
    if main:
        body += (f'<section class="band" id="preview" style="--c:{COLORS[2]}"><div class="wrap">'
                 f'<h2><i></i>미리보기: {esc(main["title"])}{UP}</h2>'
                 f'<div class="embed" id="main-embed" title="{esc(main["title"])}">'
                 f'<a href="{esc(main["url"])}">{esc(main["title"])} 열기</a>'
                 '<p class="what">페이지가 여기 바로 안 보이면 위 링크로 연다(보는 사람에게 그 페이지 권한이 있어야 보인다).</p>'
                 '</div></div></section>\n')
        embed_js = ('<script type="module">\n{\nconst el=document.getElementById("main-embed");\n'
                    'const embed=await self.claude?.use?.("embed");\n'
                    f'await embed?.render?.(el,{{server:"Artifacts",tool:"render_artifact",input:{{slug:{json.dumps(main["url"])}}}}});\n'
                    '}\n</script>\n')
    body += foot([path], f"pages.py build {os.path.basename(path)}")
    search = (f"{group} 프로젝트의 페이지 목차. 첫 화면에 목적별(보고, 공유, 안내, 현황) 목차가 칸으로 나뉘어 있고, 제목을 누르면 "
              "그 페이지 카드로 간다. 카드에 링크, 상태, 갱신일, 원본 위치가 있고 맨 아래에 메인 페이지 미리보기가 있다. "
              "색인, 포털, 북마크 모음과 비슷하다.")
    return doc(f"[목록·{group}] 페이지 목차", search, body, embed_js)


def top(regs, paths, live, unregistered):
    cols, secs = [], []
    for i, reg in enumerate(regs):
        g, c = reg["group"], COLORS[i % len(COLORS)]
        pages = reg.get("pages") or []
        mine = [p for p in pages if is_mine(p)]
        others = [p for p in pages if not is_mine(p)]
        anchor = "g-" + str(i + 1)
        hub = reg.get("hub")
        items, inner = "", ""
        if hub:
            inner += ('<div class="cards" style="margin-bottom:14px">'
                      f'<article class="card big" style="--c:{c}"><a href="{esc(hub["url"])}">{esc(g)} 페이지 목차 열기 ↗</a>'
                      f'<p>메인 페이지 미리보기와 목적별 카드가 있는 {esc(g)} 전용 목차.</p></article></div>')
        for k in PURPOSES:
            ps = [p for p in mine if p["purpose"] == k]
            if ps:
                items += f'<li class="sub">{k}</li>' + toc_items(ps)
                inner += f"<h3>{k}</h3>" + cards(ps, "", c)
        if others:
            items += '<li class="sub">참고: 남의 페이지</li>' + toc_items(others)
            inner += "<h3>참고: 남의 페이지</h3>" + cards(others, "", c)
        if not pages:
            items += '<li class="sub">아직 없음</li>'
            inner += '<p class="empty">아직 없다.</p>'
        extra = f'<a class="hub" href="{esc(hub["url"])}">{esc(g)} 전용 목차 열기 ↗</a>' if hub else ""
        cols.append(toc_col(g, anchor, c, len(mine), items, extra))
        secs.append(f'<section class="band{" alt" if i % 2 else ""}" id="{anchor}" style="--c:{c}"><div class="wrap">'
                    f'<h2><i></i>{esc(g)}{UP}</h2>{inner}</div></section>\n')
    body = ('<header class="band hero slim"><div class="wrap"><h1>내 페이지</h1>'
            '<p class="lede">프로젝트(그룹)마다 한 칸. 제목을 누르면 그 카드로 가고, 전용 목차가 있는 프로젝트는 칸 맨 위 링크로 연다.</p>'
            '</div></header>\n'
            f'<section class="band toc" id="toc"><div class="wrap"><nav class="toc-grid" aria-label="목차">{"".join(cols)}</nav>'
            f'{issues_box(regs, unregistered)}</div></section>\n')
    body += "".join(secs)
    body += ('<section class="band"><div class="wrap"><h2><i></i>규칙</h2><p class="what">'
             f'목적은 {", ".join(PURPOSES)}. 목차 자신만 <code>[목록] …</code> / <code>[목록·그룹] …</code>. '
             '페이지를 만들면 그 그룹 목록 파일에 한 항목을 더하고 목차를 다시 만든다.</p></div></section>\n')
    body += foot(paths, "pages.py top <목록 파일들>")
    search = ("내가 만든 페이지 전체 목차. 첫 화면에 프로젝트(그룹)마다 한 칸씩 목적별 페이지 제목이 나뉘어 있고, 제목을 누르면 "
              "그 카드로 간다. 카드에 링크, 상태, 갱신일, 원본 위치가 있고 끊긴 링크와 목록에 없는 페이지도 표시한다. "
              "색인, 포털, 북마크 모음과 비슷하다.")
    return doc("[목록] 내 페이지", search, body)


# ---------- 명령 ----------

def parse_args(argv):
    out, files, i = {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a in ("--live", "-o", "--title"):
            if i + 1 >= len(argv):
                sys.exit(f"{a} 뒤에 값이 필요하다")
            out[a] = argv[i + 1]
            i += 2
        elif a.startswith("-"):
            sys.exit(f"모르는 옵션: {a}")
        else:
            files.append(a)
            i += 1
    return out, files


def load_all(files):
    regs, errs = [], []
    for f in files:
        reg = load_yaml(f)
        e = validate(reg, f)
        errs += e
        regs.append(reg)
    groups = [r.get("group") for r in regs if isinstance(r, dict)]
    for g in set(groups):
        if g and groups.count(g) > 1:
            errs.append(f"그룹 {g}의 목록 파일이 둘 이상")
    return regs, errs


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def report(regs, unregistered, live):
    rows = []
    for reg in regs:
        for p in reg.get("pages") or []:
            if p.get("_issue"):
                rows.append((p["_issue"], reg["group"], p["title"], p.get("url", "")))
    for a in unregistered:
        rows.append(("미등록", "-", a.get("title", ""), a.get("url", "")))
    n = sum(len(r.get("pages") or []) for r in regs)
    print(f"목록 {len(regs)}개, 항목 {n}개" + ("" if live is not None else " (live 없음: 대조 안 함)"))
    if rows:
        print("| 종류 | 그룹 | 제목 | 링크 |\n|---|---|---|---|")
        for r in rows:
            print("| " + " | ".join(r) + " |")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--self-test":
        return self_test()
    cmd, (opts, files) = argv[0], parse_args(argv[1:])
    if cmd == "new":
        if "--title" not in opts or "-o" not in opts:
            sys.exit("new에는 --title과 -o가 필요하다")
        t = opts["--title"]
        with open(os.path.join(ASSETS, "page.html"), encoding="utf-8") as f:
            tpl = f.read()
        heading = t.split("] ", 1)[1] if t.startswith("[") and "] " in t else t
        out = (tpl.replace("/*PAGE_CSS*/", read_css()).replace("{{TITLE}}", esc(t)).replace("{{HEADING}}", esc(heading))
               .replace("{{DATE}}", datetime.date.today().isoformat())
               .replace("{{SEARCH}}", esc(heading + ". (페이지 내용을 두세 문장으로 바꿔 쓴다.)")))
        write(opts["-o"], out)
        print(opts["-o"])
        return 0
    if cmd not in ("build", "top", "check") or not files:
        sys.exit("사용: pages.py new|build|top|check … (pages.py --help)")
    if cmd == "build" and len(files) != 1:
        sys.exit("build는 목록 파일 하나만 받는다(섞임 방지). 여러 개는 top")
    regs, errs = load_all(files)
    if errs:
        print("\n".join("형식 오류: " + e for e in errs))
        return 1
    live = load_live(opts.get("--live"))
    unregistered = annotate(regs, live)
    if cmd == "check":
        report(regs, unregistered, live)
        return 0
    if "-o" not in opts:
        sys.exit(f"{cmd}에는 -o가 필요하다")
    write(opts["-o"], build(regs[0], files[0], live) if cmd == "build" else top(regs, files, live, unregistered))
    report(regs, unregistered if cmd == "top" else [], live)
    print(f"만듦: {opts['-o']}")
    return 0


# ---------- 자기 검사 (조용하면 통과) ----------

def self_test():
    import contextlib
    import io
    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    def run(args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                code = main(args)
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 2
                buf.write(str(e.code))
        return code, buf.getvalue()

    d = tempfile.mkdtemp()
    A = os.path.join(d, "a.yaml")
    B = os.path.join(d, "b.yaml")
    L = os.path.join(d, "live.json")
    write(A, "group: aa\nhub: {url: 'https://x/hubA', slug: hA}\npages:\n"
             "  - {url: 'https://x/a1', slug: a1, title: 'A one', purpose: 안내, updated: 2026-01-02, main: true}\n"
             "  - {url: 'https://x/a2', slug: a2, title: 'A two', purpose: 공유, updated: 2026-01-01}\n"
             "  - {url: 'https://x/o1', slug: o1, title: 'Other', purpose: 안내, updated: 2026-01-01, owner: kim}\n"
             "  - {url: 'https://x/a3', slug: a3, title: 'A old', purpose: 안내, status: 낡음, updated: 2026-02-01, newer: 'https://x/a1'}\n")
    write(B, "group: bb\npages:\n"
             "  - {url: 'https://x/b1', slug: b1, title: 'B one', purpose: 보고, status: 낡음, updated: 2026-01-03}\n")
    write(L, json.dumps({"artifacts": [
        {"slug": "a1", "url": "https://x/a1", "title": "[안내·aa] A one", "rel": "mine", "link_fails_for": "everyone but the user"},
        {"slug": "o1", "url": "https://x/o1", "title": "Other", "rel": "shared"},
        {"slug": "b1", "url": "https://x/b1", "title": "B one old name", "rel": "mine"},
        {"slug": "x1", "url": "https://x/x1", "title": "loose page", "rel": "mine"},
        {"slug": "hA", "url": "https://x/hubA", "title": "[목록·aa] 페이지 목차", "rel": "mine"},
        {"slug": "s1", "url": "https://x/s1", "title": "someone else's", "rel": "shared"},
    ]}))
    oa, ot = os.path.join(d, "a.html"), os.path.join(d, "top.html")
    code, out = run(["build", A, "--live", L, "-o", oa])
    ok(code == 0, f"build 실패: {out}")
    ha = open(oa, encoding="utf-8").read() if os.path.exists(oa) else ""
    ok("https://x/a1" in ha and "https://x/b1" not in ha, "프로젝트 목차에 다른 그룹 항목이 섞임")
    ok("끊김" in ha and "A two" in ha, "끊긴 링크(a2) 표시 없음")
    ok('id="main-embed"' in ha and 'render_artifact' in ha, "main embed 없음")
    ok(0 < ha.find('id="toc"') < ha.find('class="cards"') < ha.find('id="preview"'), "목차가 맨 앞, 미리보기가 맨 뒤가 아님")
    import re as _re
    ids = set(_re.findall(r'<article class="card[^"]*" id="(p-[0-9a-f]{8})"', ha))
    links = set(_re.findall(r'<li[^>]*><a href="#(p-[0-9a-f]{8})"', ha))
    ok(links and links <= ids and len(links) == 4, f"목차 링크가 카드 앵커와 안 맞음: {links} / {ids}")
    toc = ha[ha.find('id="toc"'):ha.find('</nav>')]
    ok(toc.find("A one") < toc.find("A old") and '<li class="old">' in toc, "낡음이 목차에서 뒤로 안 가거나 흐리게 안 됨")
    ok('최신: <a href="https://x/a1">A one</a>' in ha, "newer 링크 없음")
    ok("<title>[목록·aa] 페이지 목차</title>" in ha and 'name="claude:search"' in ha, "목차 title/search meta 없음")
    ok("kim의 페이지" in ha and "공유: 나만" in ha, "남의 페이지 표시나 공유 범위 표시 없음")
    ok("<script>" not in ha.replace('<script type="module">', ""), "embed 말고 다른 스크립트가 있음")
    code, out = run(["top", A, B, "--live", L, "-o", ot])
    ok(code == 0, f"top 실패: {out}")
    ht = open(ot, encoding="utf-8").read() if os.path.exists(ot) else ""
    ok("제목 다름" in ht and "[보고·bb] B one" in ht, "제목 다름(b1) 표시 없음")
    ok("미등록" in ht and "loose page" in ht, "미등록(x1) 표시 없음")
    ok("[목록·aa]" not in ht.split("미등록", 1)[-1].split("</ul>", 1)[0], "목차 자신이 미등록으로 나옴")
    ok("someone else" not in ht, "공유받은 미등록 페이지가 미등록으로 나옴")
    ok("https://x/hubA" in ht, "맨 위 목차에 프로젝트 목차 카드 없음")
    ok(0 < ht.find('id="toc"') < ht.find('<article'), "맨 위 목차에서 목차가 카드보다 앞이 아님")
    ok(ht.count('<div class="toc-col"') == 2, "그룹마다 목차 칸 하나가 아님")
    code, out = run(["check", A, B, "--live", L])
    ok(code == 0 and "| 끊김 | aa | A two |" in out and "| 미등록 |" in out, f"check 표 이상: {out}")
    code, out = run(["build", A, B, "-o", oa])
    ok(code != 0, "build가 목록 파일 둘을 받음")
    bad = os.path.join(d, "bad.yaml")
    write(bad, "group: cc\npages:\n"
               "  - {url: 'http://x/1', slug: s, title: t, purpose: 기타, updated: 2026-01-01, main: true}\n"
               "  - {url: 'https://x/2', slug: s, title: '', purpose: 안내, status: 몰라, main: true}\n"
               "  - {url: 'https://x/3', slug: s3, title: o, purpose: 안내, status: 낡음, updated: 2026-01-01, main: true}\n")
    code, out = run(["check", bad])
    for want in ("https://가 아님", "purpose는", "title 없음", "status는", "updated 없음", "두 번", "main이 3개", "main인데"):
        ok(code == 1 and want in out, f"형식 오류 '{want}'를 못 잡음")
    code, out = run(["check", A, A])
    ok(code == 1 and "둘 이상" in out, "같은 그룹 목록 파일 둘을 못 잡음")
    np = os.path.join(d, "new.html")
    code, out = run(["new", "--title", "[안내·aa] 새 페이지", "-o", np])
    hn = open(np, encoding="utf-8").read() if os.path.exists(np) else ""
    ok(code == 0 and "<title>[안내·aa] 새 페이지</title>" in hn and ".ap .card" in hn and "{{" not in hn,
       "new가 틀을 못 채움")
    for f in fails:
        print(f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

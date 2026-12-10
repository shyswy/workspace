# 에이전트 규칙 (회사: <이름>)

> 모든 세션이 항상 읽는 회사 규칙이다. 방법론 core는 아래 import로 받고, 여기에는 이 회사에만 해당하는 것만 쓴다. 짧게 유지한다.

@<method-root>/AGENTS.md

## 회사 값
- 프로필(트래커, task 폴더, inbox, ADR 위치): `<env-root>/profile.md`. skill이 필요할 때 읽는다.
- repo 목록·관계·설치·검증 명령: `<workspace-root>/REPOS.md`. 여러 repo를 바꾸거나 영향 범위를 볼 때 읽는다.

## 폴더
- `<workspace-root>/<그룹>/<repo>`는 원본 clone(참조용, 읽기 전용). 수정은 worktree에서만. 최신화는 `git pull --ff-only`만.
- 고쳐도 되는 로컬 문서: `_`로 시작하는 폴더. worktree 안에 개인 메모를 두지 않는다.

## 도구: <worktree 도구 이름>
- worktree 위치, 만들기·정리 명령 2~3줄. 상세는 환경 문서로 링크.

## 이 회사에서 생긴 규칙 (retro에서 한 줄씩)
-

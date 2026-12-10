# CHANGELOG

형식: 날짜 — 무엇을, 왜. 큰 변경은 decisions/ 번호를 단다.

## 2026-12-10 — 0.1.0 첫 공개
- AGENTS.md에 절차 skill 목록 한 줄: 설치된 skill이 많으면 도구가 skill 설명을 잘라 이름만 보여줄 수 있어서, 어떤 상황에 어떤 skill인지 core에 적는다.
- METHOD.md: 원칙 9개와 근거, 크기 S/M/L, 9단계, DoD, 발견한 일 처리, 문서 3종, 병렬, 여러 repo, 사람·에이전트 경계, 이전 방식에서 가져온 것과 버린 것.
- AGENTS.md: 항상 로드되는 core 규칙 (40줄 이하).
- skills 6개: task-start, task-capture, task-handoff, task-review, task-close, method-retro.
- templates: SPEC(S/M/L 겸용, 작업 폴더 입구), ADR, handoff, inbox.
- adapters: Claude Code(import 사슬, 원본 clone 보호 hook + 테스트 62건), Orca, VS Code, Kiro.
- profile-template: rules.md, profile.md, REPOS.md.
- scripts: install.sh(덮어쓰지 않는 링크), check.sh(줄 수, frontmatter, 링크, 금지어, hook 테스트).
- decisions 0001~0007.

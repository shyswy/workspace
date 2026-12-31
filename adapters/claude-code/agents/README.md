# Claude Code agent 5개와 협업 레시피

> 원칙: 널리 알려진 방법을 그대로 또는 최소 수정으로 쓴다. 파일마다 맨 위 주석에 출처와 바꾼 점이 있다.
> 설치: `scripts/install.sh`가 skills와 함께 이 폴더의 `*.md`(README 제외)를 `~/.claude/agents/`에 링크한다.

## 왜 5개뿐인가
- agent 후보가 많을수록 고르는 정확도가 떨어진다: RAG-MCP (arXiv 2505.03275, 2025-05: MCP 도구 후보가 많을 때 선택 정확도 13.62%, 검색으로 좁히면 43.13%) [실측, 도구 선택 실험이며 agent 선택에는 유추], Anthropic "Effective context engineering" (2025-09-29) [공식]. 공식 문서도 agent마다 한 가지 일, 설명이 겹치지 않게를 권한다 (code.claude.com/docs/en/sub-agents).
- agent는 출력이 많아 메인 창을 채우는 곁가지 일(조사·검증·리뷰)에만 쓴다. 절차는 skill, 꼭 지킬 규칙은 hook ("Steering Claude Code", claude.com/resources, 2026-06) [공식].
- 여러 agent가 코드를 같이 쓰면 결정이 충돌한다: Cognition "Don't build multi-agents" (2025-06) [의견], 순차 추론 과제(PlanCraft)에서 시험한 다중 agent 구성이 모두 단일 agent보다 39~70% 나빴다는 측정 (Google Research·DeepMind·MIT, arXiv 2512.08296, 2025-12) [실측].

## agent
| 이름 | 하는 일 | 모델 | 원형 |
|---|---|---|---|
| web-researcher | 웹 주제 하나, 1차 출처 우선, 근거 등급 표 | sonnet | Anthropic research subagent (2025-06-13) |
| codebase-locator | 관련 파일 위치만 | haiku | HumanLayer codebase-locator |
| codebase-analyzer | 동작을 file:line으로, 비평 안 함 | sonnet | HumanLayer codebase-analyzer |
| claim-verifier | 주장마다 출처 재확인, 못 찾으면 철회 | sonnet | Anthropic CitationAgent + Chain-of-Verification |
| reviewer | SPEC+diff만 보고 지적, 고치지 않음 | 기본 | Claude Code code-reviewer 예시 + evaluator-optimizer |
- 내장 Explore / Plan / general-purpose는 그대로 쓴다(새로 만들지 않는다).
- 프로젝트 repo 안 `.claude/agents/`의 agent는 그 repo 세션에서만 보인다. 이름이 같으면 프로젝트 것이 이긴다.

## 부르는 법: 진입점은 skill, 추천은 한 줄, 실행은 승인 뒤 이름으로
- description만 보고 자동 위임되길 기대하지 않는다. 사용자가 요청하지 않으면 Agent 도구를 부르지 말라는 system 지시 때문에 위임 0건, "전용 agent에 넘겨"를 붙이면 12/14건이라는 재현 보고가 있다 (anthropics/claude-code#82456, 2026-07-30, v2.1.220. 사용자 1명의 보고이고 not planned로 닫힘. 그 지시문이 없는 2.1.218도 자동 위임하지 않았다고 보고자가 밝힘) [실측, 단일 보고].
- 그래서: 회사 규칙의 추천 표가 상황을 보고 "`/research`로 할까?"처럼 한 줄 제안 → 사용자가 승인 → skill이 agent를 이름으로 지목해 띄운다. 확실히 한 개만 돌리려면 `@agent-<이름>`.

## 협업 레시피
| # | 이름 | 언제 | 구조 | 출처 |
|---|---|---|---|---|
| R1 | 작성자–검증자 루프 | 커밋 끝, MR 전 | 작성 세션 → `reviewer`(SPEC+diff) → 반영 → 재검토, **최대 2회** 뒤 사람이 결정 | Anthropic "Building effective agents" evaluator-optimizer (2024-12-19), "Multi-agent coordination patterns" generator-verifier (2026-04), Claude Code best practices |
| R2 | 렌즈별 병렬 리뷰 + 취합 | 큰 diff, 인증·외부 입력 변경 | 내장 `/code-review high`(병렬 리뷰어 + 검증)와 `/security-review`를 그대로 쓴다 | agent-teams 문서 "parallel code review", Claude Code 내장 skill |
| R3 | 경쟁 가설 + 적대적 검증 | 원인 모를 버그, 사실 다툼 | 가설 3~5개를 각자 조사 → 독립 검증자가 서로 반증·투표 → 살아남은 것만, 못 확인한 건 "미검증". 사용자가 "워크플로로 해"라고 하면 Workflow로 | agent-teams "competing hypotheses", Workflow 문서 adversarial verify, "Debate or Vote" (2025-08) |
| R4 | Planner–Generator–Evaluator | L, 여러 세션 구현 | SPEC(사람 승인) → 기능 하나씩 구현·진행 파일 갱신 → evaluator가 실제로 돌려 채점. 이 방법론의 L 흐름과 같다 | Anthropic "Effective harnesses for long-running agents" (2025-11), "Harness design for long-running application development" (2026-03) |
- 토론보다 투표: 다중 agent 토론 효과의 대부분이 다수결에서 온다 ("Debate or Vote", 2025-08) [실측]. 토론은 서로 반증하라는 적대적 역할을 줄 때만.
- 루프에는 종료 조건을 꼭 둔다. 다중 agent 실패 14유형 중 한 갈래가 검증 실패(task verification)다 (MAST, "Why Do Multi-Agent LLM Systems Fail?", arXiv 2503.13657, 2025) [실측]. 종료 조건을 두라는 것은 이 논문이 아니라 우리 판단이다 [추정].
- 토큰은 채팅 대비 agent 약 4배, 다중 agent 약 15배 (Anthropic multi-agent research system, 2025-06-13) [공식]. 병렬 조사·리뷰·가설처럼 값어치가 있을 때만.

## 버린 것
- 100개 넘는 공개 agent 모음 일괄 설치(설명 겹침, 넓은 권한): 역할 이름만 참고.
- 기술별 agent(예: Python 테스트 전용): 메인에서 맥락을 숨긴다는 비판.
- agent teams 상시 켜기(실험 기능, 켜면 이름 붙은 subagent가 teammate로 바뀜): R3에서 요청할 때만.
- 도구별 사본(Codex TOML, Copilot `.agent.md`) 따로 유지: 필요해지면 이 폴더를 원본으로 생성.

## 확인 필요
- 이 README의 외부 출처 15건은 2026-12-17 claim-verifier로 원문 대조(수정 5건 반영). CoVe의 학회 표기(ACL Findings 2024)는 미확인.
- 현 버전에서도 위임 억제 지시가 있는지(설치 후 시험 기록: 회사 쪽 작업 REPORT).
- cookbook 프롬프트 공개일.

옮겨 고친 agent의 원본과 라이선스: [THIRD_PARTY_NOTICES.md](../../../THIRD_PARTY_NOTICES.md).

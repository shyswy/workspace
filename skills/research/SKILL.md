---
name: research
description: 조사·분석 요청을 웹 / repo 하나 / 여러 repo 영향 / 인수인계로 나누고, 맞는 조사 agent(web-researcher, codebase-locator, codebase-analyzer)를 병렬로 띄운 뒤 claim-verifier로 근거 등급을 붙여 결과 문서를 만든다. "조사해줘", "알아봐", "레퍼런스 찾아", "글로벌 사례", "비교해줘", "영향 범위", "어디서 쓰여", "인수인계 분석", "소스 분석해서 문서", "출처 붙여서", "research" 등에 사용한다.
---

# research: 조사 (lead 역할)

> 원형: Anthropic multi-agent research system의 lead researcher(2025-06-13, anthropic.com/engineering/multi-agent-research-system, 프롬프트 claude-cookbooks `research_lead_agent.md`) + routing 패턴("Building effective agents", 2024-12-19) + OpenAI deep research의 명확화 단계 + HumanLayer Research 단계(결과를 문서로 남겨 compaction 산출물로). 바꾼 점: 분류 4종, 근거 등급, 결과 위치를 작업 폴더로, 한도 숫자. 출처 표: `adapters/claude-code/agents/README.md`.
> lead는 메인 세션이 맡는다(하위 agent를 병렬로 띄우고 결과를 받아야 하므로).

값: 회사 프로필의 `task-root`(결과 위치), `knowledge`(먼저 읽을 노트, 작업이 없을 때 결과 위치), `repos-manifest`(repo 후보).

## 0. 범위 확인
- 범위를 정하는 데 **꼭 필요한** 질문만 1~3개 묶어서 묻는다(선택지와 추천). 아니면 바로 진행한다.
- 이미 아는 것을 먼저 본다: 지식 노트, 기존 조사 문서(같은 주제가 있으면 다시 하지 않고 이어서).

## 1. 분류 (routing)
| 종류 | 신호 | 띄울 agent |
|---|---|---|
| 웹 | 레퍼런스, 사례, 공식 문서, 비교, 최신 | `web-researcher` × 하위 주제 수 |
| repo 하나 | "이 코드 어떻게 동작", 특정 repo·폴더 | `codebase-locator` → `codebase-analyzer` |
| 여러 repo 영향 | 영향 범위, 어디서 쓰여, 계약 | repo마다 locator → analyzer (병렬) |
| 인수인계 | 인수인계, 온보딩, 소스 분석해서 문서 | 영역(서비스·폴더)마다 locator → analyzer + 기존 문서 읽기 |
- 코드 위치만 빨리 알면 되면 agent 없이 내장 Explore 하나로 끝낸다.
- 섞여 있으면 둘 다(예: 인수인계 + 웹 레퍼런스).

## 2. 규모
- 단순(사실 하나): agent 없이 직접 하거나 1개.
- 보통(비교, 하위 주제 2~4개): 2~4개.
- 복잡(관점·영역 5개 이상): 5개까지. **먼저 계획(하위 주제, agent 수)을 보여주고 승인**받는다.
- depth 질문(한 주제를 여러 관점으로)은 관점 3개를 먼저 정하고 관점마다 1개(STORM 방식).

## 3. 위임 (한 메시지에서 병렬)
지시마다 7요소: **목표(1개) · 출력 형식 · 배경 · 핵심 질문 · 출처(믿을 것/피할 것) · 도구 · 범위 경계**. 빠지면 중복 검색이 생긴다.
- 한도: 동시 5개, agent마다 tool call 15회, 반복 2회, 출력 2,000토큰 이내 표.
- 웹 agent 지시에 "검색어에 사내 정보 금지"를 넣는다.
- agent를 이름으로 지목해 띄운다(설명만 보고 자동 위임되길 기다리지 않는다).

## 4. 종합 → 검증
1. 결과를 합쳐 초안을 쓴다: 맨 위 질문·방법·범위, 0장 결론 5줄, 표, 확인 필요. 위치: 작업이 있으면 `<task-root>/<작업 ID>/research-<주제>.md`, 없으면 프로필 `knowledge` 폴더 옆 `research/`(그룹이 없으면 `env-root/context/`)에 `YYYY-MM-DD-<주제>.md`.
2. `claim-verifier`에 초안 경로를 넘긴다. 결과대로 등급을 고치고, 철회 권고는 빼거나 [확인 필요]로 내린다.
3. 추천은 사례·측정이 받치는 것만 한다. 지금 구조에 맞추려고 사례 없는 변형(공개 사례와 다른 저장소·방식으로 옮겨 심기)을 권하지 않는다. 그런 변형을 쓰려면 "검증 안 됨, 사례 없음"을 결론에 적고 사람이 고르게 한다.
4. 인수인계·조사 결과가 팀이 다시 쓸 지식이면 둘 자리(repo 문서, 위키, 지식 노트)를 한 줄로 제안한다.

## 5. 보고
결론 5줄, 결과 파일 경로, 확인 필요, 쓴 agent 수(비용 감).

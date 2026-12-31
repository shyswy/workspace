# 0019. 남의 skill은 통째로 설치하지 않고 필요한 부분만 우리 자리에 옮긴다

- 상태: Proposed
- 날짜: 2026-12-31
- 관련: 0006(얇은 어댑터), 0007(회고로 고친다), `skills/grill`, `adapters/terminal`

## 배경
널리 쓰이는 에이전트 skill 몇 개를 들여올지 검토했다. 원문을 읽고 지금 규칙·skill과 대조했다. 비어 있던 곳은 셋이다.
1. 결정이 서로 물린 설계를 끝까지 묻는 절차. `task-start`는 질문을 한 번에 묶어 최대 5개만 묻는다.
2. "새로 만들기 전에 있는 것부터 본다"는 확인. core에 없었다.
3. worktree 도구가 없을 때 같은 흐름을 도는 방법. 어댑터가 도구를 하나 고른다고 가정했다.

## 근거
| 대상 | 무엇을 봤나 | 등급 |
|---|---|---|
| [mattpocock/skills `grilling`](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md) | 지금 물을 수 있는 것만 라운드로 묻고 추천 답을 붙이며 사실은 스스로 찾는다. 널리 쓰이지만 효과를 잰 자료는 못 찾았다 | [확인] 원문 / 효과는 검증 안 됨 |
| [ponytail](https://github.com/DietrichGebert/ponytail/blob/main/benchmarks/results/2026-10-07-agentic.md) | 과제 39개를 5번씩: skill 없음 대비 코드 -53%, 비용 -26%. 숨은 시험이 있는 18개에서 통과는 비슷(86/90 대 87/90). 제작자 측정, 모델 하나, 에이전트의 Bash는 끔. skill 전체를 잰 것이다 | [확인] 원문 / 우리가 옮긴 순서만의 효과는 검증 안 됨 |
| [andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) | 네 규칙이 core의 범위·검증·질문 규칙과 겹친다. [비교 시험](https://agentsroom.dev/blog/andrej-karpathy-skills-claude-md-tested) 1회에서 "단순하게"는 차이가 없었고, 나머지 셋은 차이가 보였다(바뀐 줄 62→47, 비용 약 27% 증가) | [확인] |
| 리뷰 항목으로 넣기 | 중복 함수와 다른 결함을 심은 예제 하나에 지금 `reviewer`와 "있는 것부터" 항목을 더한 것을 한 번씩 돌렸다. 둘 다 중복을 찾았다 | [확인] 1회. 이득이 안 보여 넣지 않았다 |
| 설명 잘림 | skill이 많으면 Claude Code가 덜 부르는 것부터 설명을 뺀다([문서](https://code.claude.com/docs/en/skills)). 통째로 설치하면 우리 skill이 안 불릴 수 있다 | [확인] 문서 / 안 불림은 [추정] |

## 선택지
| 선택지 | 장점 | 단점 |
|---|---|---|
| A. 플러그인으로 설치 | 원작자의 갱신을 바로 받는다 | 조사·리뷰·시험 skill이 겹친다. 늘 켜지는 hook이 우리 규칙과 섞인다. 설명 예산을 쓴다. 관리 정책이 막는 곳이 있다 |
| B. 필요한 부분만 출처를 밝히고 우리 말로 옮긴다 | 기록 자리(SPEC, ADR)에 맞는다. 도구에 묶이지 않는다 | 원본이 나아져도 저절로 따라가지 않는다 |
| C. 안 한다 | 유지할 것이 없다 | 위 세 빈 곳이 남는다 |

## 결정
B. 에이전트(AI) 제안이고, 사람이 Accepted로 바꾼다.
- `skills/grill`: 결정이 서로 물린 설계에만. 사용자가 부르거나 제안에 승인했을 때.
- "있는 것부터" 순서: core 한 줄, METHOD ⑤, 밤샘 작업자 지시. 구현 단계에만 적용한다. 늘 켜지는 hook과 강도 단계는 가져오지 않는다.
- `adapters/terminal`: worktree 도구 없이 git과 Claude Code만으로 도는 방법. 프로필 값에 기본과 예비를 같이 적을 수 있다.
- 옮기지 않은 것: 네 규칙 파일(겹친다), skill을 스스로 만드는 기능([위험한 절차까지 skill로 남은 연구](https://arxiv.org/abs/2608.12851)).

## 결과
- 원본이 크게 바뀌었는지는 `method-retro` 때 출처 링크로 본다.
- 다시 볼 조건: grill을 세 번 써 보고 SPEC의 결정이 구현 중에 뒤집히는 일이 줄지 않으면 뺀다. "있는 것부터"는 회고 때 새로 쓴 중복이 줄지 않았으면 core 줄을 뺀다.

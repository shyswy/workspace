# REPOS — repo manifest (예시)

> 회사 프로필의 일부다. repo 목록, 관계, 변경 순서, 설치·검증 명령의 정본. 모르는 칸은 "확인 필요".

## 0. 그룹
작업 공간 구조의 정본. 도구의 그룹(사이드바 등), 폴더, task·inbox 위치가 이 표를 따른다.

| 그룹 | 종류 | 폴더 | 그룹 세션 | 담는 것 |
|---|---|---|---|---|
| workbench | 개인: 일하는 체계 | `<workspace-root>/_*` | 환경 폴더 | 회사 환경·프로필, 방법론 repo, skill repo, 보고 |
| product-a | 프로젝트: 제품 컨텍스트 | `<workspace-root>/product-a` | 그룹 폴더 | product-a repo |
| study | 개인: 학습·실험 | `<workspace-root>/study` | 그룹 폴더 | 학습 노트, 버릴 실험 |

규칙: 등록한 것은 모두 정확히 한 그룹에 / 그룹 이름 = 폴더 이름 / 두 그룹에서 쓰는 repo는 한 곳에만 clone / 새 그룹은 같이 읽어야 하는 repo 묶음(컨텍스트)이 다를 때만 / 새 repo·그룹은 사용자 확인 후, 이 표와 1장을 같이 고친다. 가능하면 검사 스크립트로 어긋남을 찾는다.

## 1. 목록
★ = 참조 전용 (고치지 않는 외부 repo)

| 그룹 | repo | base | remote | 역할 |
|---|---|---|---|---|
| product-a | service-a | develop | (git 호스트/조직) | 백엔드 API |
| product-a | web-a | develop | | 프론트엔드 |
| product-a | shared-lib | main | | 공용 라이브러리 (submodule) |
| product-a | vendor-sdk ★ | main | | 참고용 |

## 2. 관계
`A → B`: A가 B를 호출하거나 의존한다. `←→`: 양방향 계약.

```
web-a ←→ service-a        REST API (계약 테스트: service-a/test/contract)
service-a → shared-lib    submodule
```

## 3. 변경 순서
계약을 바꾸는 작업은 제공하는 쪽부터: shared-lib → service-a → web-a. 하위 호환이 깨지면 상위 SPEC에 전환 계획을 쓴다.

## 4. 설치와 검증
| repo | 설치 | 검증 (Verify 단계) | 비고 |
|---|---|---|---|
| service-a | `npm ci` | `npm test && npm run lint && npx tsc --noEmit` | 통합 테스트는 Docker 필요 |
| web-a | `pnpm install --frozen-lockfile` | `pnpm test && pnpm lint` | |

## 5. 결정 기록 위치
`decision-record`가 읽고, 새로 정한 위치를 여기에 적는다(다시 묻지 않게). 없는 repo는 기본값: 커밋 본문 + MR, ADR 폴더는 MR로 제안.
| repo | 위치 | 이름 규칙 | 커밋 형식 | 확인 날짜 |
|---|---|---|---|---|
| service-a | `docs/adr/` | `NNNN-slug.md` | Conventional Commits | YYYY-MM-DD |

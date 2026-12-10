# REPOS — repo manifest (예시)

> 회사 프로필의 일부다. repo 목록, 관계, 변경 순서, 설치·검증 명령의 정본. 모르는 칸은 "확인 필요".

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

# 터미널 어댑터 (worktree 도구 없이)

worktree 도구(Orca 등)가 없거나 죽었을 때, git과 Claude Code만으로 같은 흐름을 돈다. 규칙, skill, 스크립트, task 폴더는 도구와 무관하므로 그대로다. 바뀌는 것은 프로필의 `worktree`, `session-launch`, `review-session` 값이고, `relay`와 `status-board`는 **비워 둔다**. 밤샘(`night`)은 이 어댑터가 다루지 않는다.

| 방법론 | 터미널에서 |
|---|---|
| worktree 만들기 (`worktree`) | `git -C <원본> fetch origin` → `git -C <원본> worktree add --no-track -b <브랜치> <worktree 폴더>/<repo>/<작업> origin/<base>` |
| 이미 있는 원격 브랜치 | `git -C <원본> worktree add --track -b <브랜치> <폴더> origin/<브랜치>` |
| 작업 세션 자동 실행 (`session-launch`) | `cd <worktree> && claude --bg --name <작업 ID> "task-start: <작업 ID> 이어서. 조사하고 SPEC 채워서 계획 승인 요청해."` |
| 직접 대화 | `cd <worktree> && claude` |
| 떠 있는 세션 보기 | `claude agents`(화면), `claude agents --json`(목록) |
| 살아 있는 세션에 말하기 | 사람이 `claude attach <id>`로 들어가 말한다. 대화형 명령이라 에이전트는 돌리지 않고, 붙여넣을 문장만 준다 |
| 상태 카드 (`status-board`) | 없음. 상태는 SPEC `status:`와 `tasks.py` 목록으로 본다 |
| 리뷰 세션 (`review-session`) | 같은 worktree에서 새 터미널 → `claude` → "리뷰해줘" |
| 예약 (아침 조율, 주간 선별) | 저절로 돌지 않는다. 필요할 때 그 세션에서 "조율 표 보여줘", "나중 일 선별"이라고 말한다 |
| 정리 (Close 뒤) | `git -C <원본> worktree remove <폴더>` (브랜치는 남는다. 미커밋이 있으면 git이 거절한다. `--force`를 쓰지 않는다) |

## 주의
- **`claude --worktree`는 쓰지 않는다.** 원본 clone 안(`.claude/worktrees/`)에 만들어서 원본 보호 규칙에 걸리고, 브랜치 이름도 `worktree-<이름>`으로 정해진다. `git worktree add`로 만든 폴더 안에서 시작한 `claude --bg`는 새 worktree를 또 만들지 않는다([공식 문서](https://code.claude.com/docs/en/agent-view)).
- worktree 도구와 섞어 써도 된다. 같은 git worktree라서 도구가 돌아오면 그 폴더를 그대로 연다. **같은 worktree에 쓰기 세션은 하나만** 둔다.
- 도구가 응답이 없다고 바로 예비로 넘어가지 않는다. 세션이 이미 떴는데 응답만 못 받은 것일 수 있다. `claude agents --json --all --cwd <worktree>`에 세션이 없는지 먼저 본다(`--all`이 없으면 끝난 배경 세션이 빠진다).
- 신뢰하지 않은 repo에서 `claude --bg`를 에이전트나 스크립트가 돌리면 묻지 않고 `Workspace not trusted`로 끝날 수 있다. 사람이 원본 clone에서 `claude`를 한 번 열어 신뢰를 확인한다. 원본 기준이라 worktree마다 다시 할 필요는 없다. 배경 세션이 권한을 물으면 `claude agents`에 "Needs input"으로 보인다.

## 다른 에이전트(Codex 등)를 쓸 때
- skill: `scripts/install.sh ~/.agents/skills`로 링크한다. Codex는 이 폴더와 링크를 읽는다([공식 문서](https://learn.chatgpt.com/docs/build-skills)). 규칙은 그 도구의 전역 `AGENTS.md`에서 core와 회사 규칙을 읽으라고 가리킨다.
- **Claude Code의 hook과 권한 규칙은 걸리지 않는다.** 원본 보호, push 금지, 외부 제출 차단을 그 도구 쪽에 따로 걸기 전에는 회사 repo에서 쓰기를 맡기지 않는다. 회사가 허용한 도구인지도 먼저 확인한다.

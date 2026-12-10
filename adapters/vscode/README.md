# VS Code 어댑터

VS Code는 편집기이고, 규칙과 skill은 그 안에서 도는 에이전트가 읽는다. Claude Code 확장을 쓰면 CLI와 **같은 `~/.claude/` 설정**(사용자 `CLAUDE.md`, skills, hooks, permissions)을 쓴다. 따로 설정할 것이 거의 없다.

## 같은 규칙이 로드되게 하려면
1. **작업 폴더를 연다**: worktree 폴더(작업 하나)를 VS Code 창 하나로 연다. 원본 clone을 열어서 고치지 않는다(hook과 deny가 막지만, 편집기에서 직접 저장하는 것은 못 막는다).
2. **원격 서버에서 일하면** (Remote-SSH 등): 확장과 `~/.claude/`는 **원격 쪽**에 있어야 한다. 로컬 PC의 설정은 쓰이지 않는다.
3. **여러 repo를 같이 볼 때**: 그룹 폴더를 열거나 multi-root workspace(`.code-workspace`)로 묶는다. 쓰기는 작업 폴더 하나에서만 한다는 규칙은 그대로다.
4. **확인**: 확장의 새 대화에서 "지금 로드된 규칙 파일 경로를 나열해"라고 물어 사용자 `CLAUDE.md` → 회사 규칙 → core `AGENTS.md`가 나오는지 본다.

## 역할 나누기
| 할 일 | 어디서 |
|---|---|
| 직접 코드 읽기, 디버거, 테스트 한 개 돌리기 | VS Code |
| diff 보기, 줄 단위 검토 | VS Code Source Control 또는 worktree 도구의 diff 화면 |
| 에이전트 작업 (조사, 구현, 리뷰) | VS Code 확장 패널이든 터미널이든 같은 규칙. 같은 작업 폴더에 쓰기 세션은 하나만 |

- 다른 에이전트 확장(Copilot, Cursor 등)을 같이 쓰면 그 도구는 `AGENTS.md`를 직접 읽거나 자기 규칙 파일이 필요하다. 그 도구 규칙 파일에서 core `AGENTS.md`를 가리키게 한다(확인 필요: 도구마다 형식이 다르다).

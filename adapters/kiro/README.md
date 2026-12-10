# Kiro 어댑터

- **core 규칙**: 사용자 steering 폴더(`~/.kiro/steering/`)에 짧은 파일 하나를 두고 core를 가리킨다.
  ```markdown
  ---
  inclusion: always
  ---
  #[[file:<방법론 repo>/AGENTS.md]]
  #[[file:<프로필 폴더>/rules.md]]
  ```
  `#[[file:...]]` 참조가 사용자 steering에서 절대 경로로 동작하는지는 버전마다 확인 필요. 안 되면 core 내용을 복사하지 말고 "작업 전에 이 파일을 읽어라" 한 줄로 둔다.
- **skills**: Kiro가 Agent Skills 형식(`SKILL.md` + frontmatter)을 읽는 위치에 `skills/*`를 링크한다. 이미 같은 이름이 있으면 건너뛴다(`scripts/install.sh <대상 폴더>`).
- **팀 규칙과의 관계**: 팀 repo의 `.kiro/`(팀 steering, 팀 spec 절차)가 우선이다. 팀이 무거운 spec 절차를 쓰면 그 산출물을 SPEC으로 보고, 이 방법론은 크기 판단, 발견한 일 처리, DoD, 리뷰 분리만 더한다.
- Kiro spec(requirements → design → tasks)은 이 방법론의 M·L SPEC과 같은 자리다. 둘을 같이 쓰지 말고 하나만 쓴다.

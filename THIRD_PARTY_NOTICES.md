# 다른 프로젝트에서 가져온 것 (Third-party notices)

이 repo의 [MIT 라이선스](LICENSE)는 직접 쓴 내용에 적용된다. 아래 파일은 다른 프로젝트의 글을 우리말로 옮기고 고친 것이라 원본 라이선스 고지를 같이 둔다. 원문을 그대로 복사한 파일은 없다.

*The files below are translated and adapted from other projects, so their original license notices are kept here. Everything else is under this repo's [MIT license](LICENSE).*

| 파일 | 원본 | 라이선스 | 바꾼 것 |
|---|---|---|---|
| `skills/grill/SKILL.md` | [mattpocock/skills](https://github.com/mattpocock/skills) `grilling` | MIT | 우리말로 옮김. 라운드당 질문 수, 추천 근거 규칙, "모르겠다" 처리, SPEC·ADR 기록 추가 |
| `adapters/claude-code/agents/codebase-locator.md`, `codebase-analyzer.md` | [humanlayer/humanlayer](https://github.com/humanlayer/humanlayer/tree/legacy/.claude/agents) `legacy` 브랜치의 같은 이름 agent | Apache-2.0 | 우리말로 옮기고 줄임. 읽기 전용 Bash, 외부 의존·설정 항목, 근거 등급, 출력 한도 추가 |
| `adapters/claude-code/agents/web-researcher.md` | [anthropics/claude-cookbooks](https://github.com/anthropics/claude-cookbooks) `patterns/agents/prompts/research_subagent.md` | MIT | 우리말로 옮기고 줄임. 도구 이름, 근거 등급 표, 내부 정보 금지 추가 |
| `AGENTS.md`·`METHOD.md`·`skills/night-loop/references/worker.md`의 "있는 것부터 보는 순서" | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | MIT | 순서만 가져와 한 줄로 씀 |

나머지 출처(글, 문서, 논문)는 생각만 참고했고 각 파일의 출처 주석과 `decisions/`에 링크했다.

새로 가져올 때: 원본에 라이선스가 있는지 먼저 본다. 없으면 글을 옮기지 않고 링크만 한다. 있으면 이 표에 한 줄과 고지를 더한다.

## Apache-2.0: humanlayer/humanlayer

```text
Apache Software License 2.0

Copyright (c) 2024, humanlayer Authors

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```

라이선스 전문: [LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt)

## MIT: mattpocock/skills

```text
MIT License

Copyright (c) 2026 Matt Pocock

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## MIT: anthropics/claude-cookbooks

```text
MIT License

Copyright (c) 2023 Anthropic

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## MIT: DietrichGebert/ponytail

```text
MIT License

Copyright (c) 2026 DietrichGebert

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

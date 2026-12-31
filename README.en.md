# workspace — a personal method for developing with AI agents

[한국어](README.md)

Tell an AI coding agent "let's fix this bug" and it finds the repo, creates a task folder and a branch, gets the plan approved, then implements, verifies and reports, the same way every time. This repo is the set of **rules, procedures (skills), templates and scripts** that makes that happen. I use it with Claude Code; the rules and skills are in formats that can be moved to other tools.

- **Who**: built and used by one person, [shyswy](https://github.com/shyswy). It is one developer's way of working, not a team tool.
- **Status**: in use on real work and still changing. Versions and changes are in [CHANGELOG.md](CHANGELOG.md).
- **Language**: everything except this page is in Korean, including the skills and the linked documents.

## Why

Once you hand several tasks to agents, writing code stops being the hard part. You explain the context again in every session, you learn that parallel tasks have drifted apart just before merging, and the reason for a change disappears with the conversation. Change company or tool, and you rebuild your way of working from scratch.

> Terms used here: a **worktree** is a separate folder holding one branch of a repo (a git feature), **base** is the branch you merge into (such as main), a **SPEC** is the plan for one task, an **ADR** is a decision record, and an **MR** is the same as a GitHub PR.

| Before | With this |
|---|---|
| Explaining "which repo, which branch" in every session | You say what to do. The agent finds the place, proposes a structure **once**, and creates it when you approve |
| Finding out at MR time that parallel tasks drifted from main or from each other | A coordination table shows conflicts, overlaps and stale plans early, and the agent picks rebase, merge or cherry-pick to bring them in line |
| "Why did we do it this way?" lives only in a chat | The reason is in the commit body, MR or ADR, reachable from `git blame` |
| Reading the agent's diff from zero | One human-readable report per task (`REPORT.md`), which also feeds the MR description |
| Things noted "for later" only pile up | Once a week they are collected into one table and each is decided: now, later task, bundle, keep or drop |
| New company or tool, start over | This repo stays as it is. Only the company-specific values are rewritten, in a "profile" |

## How work flows

```mermaid
flowchart LR
    A([Say what to do]) --> B[Propose structure<br/>task-start]
    B --> C{Human check 1<br/>structure}
    C --> D[Explore · SPEC · plan]
    D --> E{Human check 2<br/>plan}
    E --> F[Failing test<br/>→ small commits]
    F --> G[Sync with base<br/>task-sync]
    G --> H[Review in a new session<br/>task-review]
    H --> I[Report<br/>task-report]
    I --> J{Human<br/>push · MR · merge}
    J --> K([Close<br/>task-close])
```

**The human decides** the structure, the plan (scope), design decisions, push, merge and deploy, and changes to the rules. Which repo it is and how to integrate are the agent's call, reported with reasons.

You don't need to memorize skill names. Say it in plain words and the matching skill is called. The skills are written for Korean phrases, with some English ones included. If a skill doesn't start, call it by name ("start with task-start").

| When | What you say (meaning) | Skill | What it leaves |
|---|---|---|---|
| Start or resume | "Let's fix this bug", "resume", "what's in progress?" | `task-start` | `SPEC.md` in the task folder, a branch, a worktree |
| Research | "Research X", "what does this affect?" | `research` | A document with sources and evidence grades |
| Talking a design through | "Grill me", "stress-test this plan" | `grill` | A decision table (SPEC), an ADR if needed |
| Finding something else mid-task | "Do this later" | `task-capture` | One line in `inbox.md` |
| Syncing with base or other tasks | "Bring in the latest main", "does this overlap another task?" | `task-sync` | An updated branch and an impact report |
| Recording or finding a reason | "Why is it like this?", "record this decision" | `decision-record` | Commit body, MR or ADR |
| Review | (in a new session) "Review this branch" | `task-review` | A list of findings. It does not fix them |
| Report | "Summary of changes", "write the MR description" | `task-report` | `REPORT.md` and a draft MR description |
| Stopping for the day | "Wrap up this session" | `task-handoff` | `handoff.md`, read by the next session |
| Finishing | "Close task" | `task-close` | Done criteria checked, leftovers split off |
| Weekly | "Triage" | `task-capture` | A decision for each item |
| Monthly | "Retro" | `method-retro` | Updated rules, hooks and skills |
| Overnight, nobody around | "Overnight" | `night-loop` | Branches by topic and a morning report |
| Shared page | "Make it a page" | `artifact-pages` | Pages in one layout, with an index |

## Try it in 5 minutes (no install)

```bash
git clone https://github.com/shyswy/workspace.git && cd workspace
scripts/demo.sh
```

The demo builds a fake workspace in a temp folder, shows the task list, the coordination table and the knowledge-note check, then deletes it. It does not touch your settings (`~/.claude` and so on). The output is in Korean. Part of the coordination table, translated:

```
| Kind     | Task                  | Detail |
| conflict | shop/discount         | conflicts if merged into main: src/price.py |
| plan     | shop/retry            | 2 commits on main in this task's area since it was planned → recheck the plan |
| overlap  | shop/discount ↔ retry | same area: src/price.py → check merge order and intent |
```

## Getting started

You need **git 2.38+**, **Python 3.8+** (standard library only, except `pages.py`, the shared-page index, which needs PyYAML), bash, and **Claude Code** (for other tools, see [adapters/](adapters/)).

1. **Install**: links the skills and agents into `~/.claude/`. Names that already exist are skipped.
   ```bash
   git clone https://github.com/shyswy/workspace.git ~/work/_method
   ~/work/_method/scripts/install.sh
   ```
2. **Profile**: copy `rules.md`, `profile.md` and `REPOS.md` from [profile-template/](profile-template/README.md) to `~/work/_env/`. In `rules.md`, replace `<workspace-root>`, `<method-root>` and `<env-root>` with your paths. In `profile.md`, a few lines are enough; skills ask for anything left blank when they need it.
3. **Connect the rules**: add one line, `@~/work/_env/rules.md`, to `~/.claude/CLAUDE.md`.
4. **Your repos**: clone the repos you work on into `~/work/<group>/<repo>` and add a line for each to `REPOS.md`.
5. **First task**: open a new session in `~/work/<group>` and say "let's fix the X bug".

Example values, the hook that protects your original clones, troubleshooting, updating and removing are in **[GETTING-STARTED.md](GETTING-STARTED.md)** (Korean).

## How it is laid out

There are three layers. Changing company means rewriting only the second one; changing tool means rewriting only the adapter.

| Layer | Where | What |
|---|---|---|
| Method (public) | this repo | Rules, skills, templates, scripts |
| Profile (private) | `_env/` | Company rules, tracker, paths, push policy, repo list |
| Task documents (local) | `<group>/_local/` | SPEC, handoff and report per task, knowledge notes, later work |

```
~/work/                              workspace root (any name)
├── _method/   this repo
├── _env/      profile                rules.md, profile.md, REPOS.md
└── <group>/                         repos that change together (product, team, experiments)
    ├── <repo>/                      original clone: a reference for the base branch, never edited
    └── _local/                      personal documents, outside git
        ├── task/<task ID>/          SPEC.md, handoff.md, REPORT.md
        ├── knowledge/               knowledge notes
        └── inbox.md                 later work, one line each
~/worktrees/<repo>/<task>/            one git worktree per task. Code is edited only here
```

**One code-changing task = one task ID = one branch = one worktree = one task folder.** Research-only or design-only work gets just a task folder. The task list and the coordination table are generated from the `SPEC.md` headers, not written by hand.

Sessions (agent conversations) are split by role.

| Session | Opened in | What it does |
|---|---|---|
| Group | group folder | Reads across repos, creates tasks, decides merge order |
| Work | worktree | Tests, implementation, commits. **The only place that writes code** |
| Review | a new session in the same worktree | Looks only at the SPEC and the diff, and reports findings |
| Topic lead (when there are many tasks) | topic folder | Goals and decisions for one group of tasks, consistency between them |

Rules are loaded only as needed.

```
Always loaded      ~/.claude/CLAUDE.md → _env/rules.md → _method/AGENTS.md
Loaded on demand   the matching skill → _env/profile.md (tracker, paths, push policy…)
Checked by code    hook (blocks accidental edits to original clones; opt-in)
```

## Key decisions

Decisions about the method itself are kept as ADRs, with the reasons and the rejected options. These are a few of them; 0016 and 0017 are still on trial (Proposed). The full list is in [decisions/](decisions/README.md), and the principles and their sources are in [METHOD.md](METHOD.md).

| Problem | Chosen | Rejected |
|---|---|---|
| Every company uses its tracker differently | A task is named by a local task ID, and a mode sets how it links to the tracker ([0008](decisions/0008-local-task-id-and-tracker-mode.md)) | One ticket = one task. It broke where many tasks sit under one large ticket |
| Parallel tasks are found to have drifted only at MR time | A script detects it, and the integration method depends on the situation ([0011](decisions/0011-coordinate-parallel-work-and-follow-base.md)) | Always rebase. Wrong for branches shared with others |
| The reasons behind decisions get lost | Kept in a comment, commit body, MR or ADR, depending on size ([0012](decisions/0012-decision-rationale-lives-in-git.md)) | An ADR for everything. Too many, and nobody reads them |
| Every subtask got its own worktree | Decided by whether it merges separately, needs long human review, or touches shared files ([0016](decisions/0016-split-work-by-merge-review-and-shared-files.md)) | Always split. A design-only task became an empty worktree, and shared files conflicted |
| Later work only piles up | Treated as something to review regularly, not a list to keep ([0017](decisions/0017-later-work-is-reviewed-not-kept.md)) | An always-sorted backlog. It costs upkeep, and a system that only recorded items was never actually triaged |

## What's inside

| Place | Contents |
|---|---|
| [AGENTS.md](AGENTS.md) | Core rules that are always loaded. Kept to 40 lines or fewer |
| [METHOD.md](METHOD.md) | Why it works this way: principles and evidence, task sizes, stages, where documents go, parallel work, the line between human and agent |
| [skills/](skills/) | The skills in the "How work flows" table |
| [adapters/claude-code/agents/](adapters/claude-code/agents/README.md) | Subagents that don't edit code. Research: `web-researcher`, `codebase-locator`, `codebase-analyzer` / claim checking: `claim-verifier` / independent review: `reviewer` |
| [templates/](templates/) | Tasks: `SPEC.md`, `handoff.md`, `REPORT.md`, `MR.md` / records: `ADR.md`, `NOTE.md` (knowledge note), `inbox.md` / overnight: `night-profile.md`, `MORNING.md` |
| [scripts/](scripts/) | Tasks: `tasks.py` (list, coordination table), `backlog.py` (collects later work), `change-map.py` (summarizes changes) / knowledge and pages: `kb.py` (finds stale notes), `pages.py` (page index) / overnight: `night.py` (limits, resuming, final checks) / repo upkeep: `install.sh`, `demo.sh`, `check.sh` (all checks), `doc-check.py` (READMEs against the repo), `skill-overlap.py` (overlapping trigger phrases) |
| [adapters/](adapters/) | Per-tool setup: [Claude Code](adapters/claude-code/README.md) ([useful features](adapters/claude-code/FEATURES.md)), [Orca](adapters/orca/README.md), [VS Code](adapters/vscode/README.md), [terminal](adapters/terminal/README.md) (no worktree tool), [Kiro](adapters/kiro/README.md) |
| [profile-template/](profile-template/README.md) | Profile skeleton and the order to fill it in |
| [decisions/](decisions/README.md) | Decision records (ADRs) for the method |

## FAQ

- **Does the whole team have to use it?** No. It meets other people only through what the team already uses: branches, MRs, commits and the tracker. If a team repo has its own rules, those win ([0005](decisions/0005-team-rules-take-precedence.md), [0015](decisions/0015-work-with-others-through-team-surfaces.md)).
- **What if I don't use Claude Code?** `AGENTS.md` and the skills are in tool-neutral formats. The subagents and hooks are for Claude Code and need adapting elsewhere. To work without a worktree tool, see the [terminal adapter](adapters/terminal/README.md).
- **Does the agent push?** It follows the `push` value in the profile. By default it gives you the command and you run it.
- **Can company information leak?** Company values live only in the profile, outside this repo. If you change this repo and publish it, run `WS_DENYLIST=<private word list> scripts/check.sh` before pushing. Without a list, this check is skipped.

## Changing it

Issues and suggestions are welcome, but this is a personal method, so pull requests may not be accepted. For changes: note them in `CHANGELOG.md`, write an ADR in `decisions/` for large ones, and run `scripts/check.sh` before committing. If you edit `README.md`, edit this page too.

## License

[MIT](LICENSE). Files adapted from other open-source projects, and their licenses, are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

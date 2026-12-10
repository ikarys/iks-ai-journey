# iks-ai-journey: single source of truth for agent config (design)

## Context

The user's real agent config drifted out of this repo (last commit 2026-09-07):
`~/.claude/CLAUDE.md` is a 10.7 KB standalone file, skills/agents live in
`~/.claude`, `~/.agents` and a separate repo `~/workspace/iks-agents-skills`,
the Windows home has an older 3.4 KB variant, opencode has no instructions.
Repetition pain points: starting a task, creating a project, switching
machine/tool, correcting an agent, explaining project layout.
Goal: one **generic** repo that syncs **ways of working** (preferences, rules,
taste, commands, skills, project template) to every tool and machine.
Priority: reliability/clarity > portability > token cost.
Phase 0 (inventory + backup in `~/backups/agent-config-2026-12-08/`) is done.

## Decisions taken in this brainstorm

1. **One repo.** Absorbs `iks-agents-skills` (git subtree, history kept); that repo gets archived.
2. **Generic only.** No model names, providers, forges, URLs, endpoints, per-PC config.
   No `hosts/`, no chezmoi. Environment-dependent rules are written conditionally
   ("if a local executor is available…", "push to the project's forge").
3. **Machine facts stay local** in one optional hand-written file per machine, ignored
   by the repo (Forgejo URL, Qwen endpoint, shared Postgres, Cline…).
4. **Project layout:** short root `AGENTS.md`; agent working files in `.agents/`
   (STATE.md, specs/, plans/, rules/); human docs in `docs/`; public evidence in
   `audit/` (blind tests included); vibecoding paths kept (`VIBECODING.md`,
   `ARCHITECTURE.md`, `docs/adr/`).
5. **Rule feedback loop:** `/learn` in session (proposes rule + target file, dup-check,
   commits on a branch after OK) + periodic `just mine` over transcripts.
6. **Command autonomy:** trivial → straight to done (code, tests, commit, push branch,
   report); non-trivial → one plan gate, then to done. Merge per project AGENTS.md.

## Target repo layout

```
iks-ai-journey/
├── AGENTS.md              # how to contribute to THIS repo
├── global/                # deployed to tools, identical on every machine
│   ├── AGENTS.md          # ≤ 80 lines: principles + pointers (always loaded)
│   ├── TASTE.md           # design taste (seed from the brief)
│   ├── procedures/        # loaded on demand; one rule = one place
│   │   ├── dod.md         # definition of done, branch/merge/delete
│   │   ├── report.md      # done / not done / skipped + verified-how + uncertain
│   │   ├── ui-check.md    # headless Chromium, clickable preview link
│   │   ├── release.md     # blind test before release, public charter
│   │   ├── delegation.md  # cheaper-executor loop (only if one is available)
│   │   └── memory.md      # recall/store/correct (only if central memory is available)
│   ├── rules/             # per-tech semantic rules (today's canonical/rules)
│   ├── commands/          # feat fix task audit design spike handoff learn fresh chat-language
│   ├── skills/            # current 6 + absorbed 6 + copywriting, copy-editing, cro, mem0
│   ├── agents/            # code-reviewer, explore, vibecoding-*×4, frontend-architecture
│   ├── external-skills.txt# archify, impeccable: reinstalled from source, not vendored
│   ├── settings.json      # shared Claude Code settings: deny list, plugins, guarded hooks
│   └── statusline.sh
├── project-template/      # copier template (copier.yml at repo root, `_subdirectory`)
├── scripts/               # check-*.sh, install.py, drift.sh, mine-rules.py,
│                          # local-executor.py (merge of qwen.py + ask.py)
├── docs/                  # architecture, enforcement, usage (existing, updated)
└── Justfile               # install, update, drift, new, mine, check
```

`canonical/` → `global/`; `bootstrap.sh` → `scripts/install.py` behind `just install`,
reusing its link/merge helpers but **without the `rm -rf`** (back up, or refuse, instead).

## Deployment (adapters stay thin)

| Tool | Instructions | Commands / skills / agents |
|---|---|---|
| Claude Code WSL | `~/.claude/CLAUDE.md` = imports of `global/AGENTS.md` + local env file | symlinks to `global/*`; `settings.json` merged |
| Claude Code Windows | same content **copied** (no WSL links on Windows) | copies; drift compares hashes |
| opencode | `instructions: [global/AGENTS.md, <local env file>]` | `~/.config/opencode/{command,agent}` links |
| pi | `~/.pi/agent/AGENTS.md` link | settings `skills`/`prompts` arrays (existing code) |
| Cursor (pro) | user rule pointing to / copy of `global/AGENTS.md` | `.cursor/commands` |
| Fennec | reads `global/` directly later | typed frontmatter in commands |

Hooks guarded so they work everywhere: `command -v mem0-recall >/dev/null && mem0-recall hook || true`
(same pattern as the existing impeccable hooks). Machine-specific settings (`autoMode`
text, theme) stay in `settings.local.json`, never in the repo.
Verified in phase 2 (2026-12-08): Claude Code silently skips a missing `@import` target and
loads the rest of the file, so importing the optional local env file is safe.

## Daily usage

- **New machine:** `git clone … && just install`, then `just drift` → clean.
- **New project:** `just new demo` → copier asks stack/UI/db → `just check` passes.
  Existing projects pull template fixes with `copier update`.
- **Start a task:** `/feat name=… goal=… scope=…` → all fields given: no questions;
  missing fields: AskUserQuestion for those only. Same for /fix /task /audit /design /spike.
- **End a session:** `/handoff` → writes `.agents/STATE.md`, commits, says `/clear`.
- **Agent got it wrong:** `/learn` → rule into the right file, dup-checked, committed.
- **Weekly:** `just mine` → instructions repeated across transcripts, to triage.
- **Config changed elsewhere:** `just drift` warns; `just update` pulls and reinstalls.

## Command shape (phase 3)

```yaml
---
description: Implement a feature end to end
argument-hint: name=<slug> goal=<text> [scope=<paths>] [ui=yes|no]
fields:          # Fennec renders a form; Claude Code must ignore unknown keys (verify)
  - {name: name,  type: slug, required: true}
  - {name: goal,  type: text, required: true}
  - {name: scope, type: text, required: false}
  - {name: ui,    type: bool, required: false, default: no}
---
Parse $ARGUMENTS; ask only for missing required fields.
Workflow: task-specific steps only.
Follow @global/procedures/dod.md (+ ui-check.md when ui=yes); end with report.md.
```
Fixed rules are referenced, never copied → no duplication across commands.

## Open for phase 1 (AskUserQuestion with recommendation, recorded in an ADR)

Resolved 2026-12-08: see [ADR-0001](../adr/adr-0001-agent-config-working-policies.md).

Settled here: no model names in the repo (roles "planner / executor"); reliability first.
Remaining:
1. Tests: "always test backend" vs "no unit tests without approval" (rec: backend always).
2. Caveman default (rec: off; ponytail stays).
3. Single source for preferences (rec: central memory when available, file memory for tool-only notes).
4. Delegation threshold to a cheaper executor (rec: bulk work, not one-liners).
5. Cline Pass section (Windows-only, ends 2027-07): local env file or drop.
6. `game-ui-mobile` skill: keep or drop.

## Phases (one per session, stop + report after each)

1. Decisions above → ADR in `docs/adr/`.
2. Restructure: `canonical/` → `global/`, subtree-merge iks-agents-skills, import the
   single-copy agents/skills, split the real CLAUDE.md into `global/AGENTS.md` + TASTE +
   procedures + local env file draft (not committed); dup-check script.
   Fix `scripts/check-branch.sh`: only guard files inside the repo (it currently blocks
   writes anywhere, e.g. `~/.claude/plans/`).
3. Commands + `/learn` + `just mine`.
   Done 2026-12-08. Lexical grouping found only verbatim repeats on real transcripts, so `just mine`
   groups candidates semantically through an optional OpenAI-compatible endpoint (`MINE_LLM_URL`),
   with lexical grouping as the fallback. Probes: `/feat` with every field asks nothing; with `goal`
   missing it asks for `goal` only; the `fields` key does not break command loading.
4. `project-template/` + `vibecoding-init` calls copier (`uvx copier`, no global install).
5. `just install` / `drift` / `update`, Windows copies, opencode/pi/Cursor adapters.
   Only here is `~/.claude` touched, after explicit approval.

Branch: `refactor/single-source-config` (created).

## Verification

- `just check` here: markdownlint, shellcheck, `global/AGENTS.md` ≤ 80 lines,
  duplicate-rule check (same normalized sentence in two files fails).
- Fresh clone into a temp `HOME` + `just install` → `just drift` clean (scripted).
- `just new demo` in a temp dir → `cd demo && just check` passes, per stack.
- `/feat` run twice: all fields inline (zero questions), one missing (one question).
- Claude Code ignores the unknown `fields` frontmatter key: verified by running a command.
- Final report in the `report.md` format.

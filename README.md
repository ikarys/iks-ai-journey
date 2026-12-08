# iks-ai-journey

A portable, multi-tool **AI agent configuration** repo. One source of truth in
tool-neutral markdown; thin per-tool adapters on top. Wired today for **Claude
Code** and **pi.dev**, with **Cursor** designed to plug in without restructuring.

## Documentation

| Page | What it covers |
|------|----------------|
| [Architecture](docs/architecture.md) | The two-layer model, per-agent adapters, the script contract, how to add an agent. |
| [Skills](docs/skills.md) | All skills, the external ones, and how each agent loads them. |
| [Commands](docs/commands.md) | Slash commands (`/feat`, `/fix`, `/learn`, ...), `just mine`, and how they're wired. |
| [Rules](docs/rules.md) | The 6 path-scoped rules and the rules-vs-linters split. |
| [Enforcement](docs/enforcement.md) | The hook scripts, the contract, per-agent adapters, pre-commit. |

## Principle

```
GUIDANCE (markdown)                 ENFORCEMENT (executable)
global/ + AGENTS.md              scripts/*.sh  ← single source of logic
   │                                   │
   ├─ symlink ─→  .claude/             ├─ .claude/settings.json   (command hook)
   ├─ settings ─→ pi.dev               ├─ .pi/extensions/*.ts     (spawns the .sh)
   └─ (future)    Cursor               └─ .cursor/hooks.json      (command hook)
```

Two layers, each with **one source** and thin per-tool adapters:

- **Guidance** — markdown the LLM reads (`AGENTS.md`, `global/`). Portable, soft.
- **Enforcement** — executable the harness runs (`scripts/*.sh`). Mechanism-bound,
  hard. The *logic* lives once; each agent calls the same scripts.

Full detail, the script contract, and how to add an agent:
**[docs/architecture.md](docs/architecture.md)**.

## Layout

| Path | What it is |
|------|------------|
| `AGENTS.md` | How to contribute to **this** repo: layout, conventions, how to add a rule, skill or agent. |
| `global/AGENTS.md` | Global agent principles, shared by every tool. Kept under the 80-line budget. |
| `global/PERSONAL.example.md` | Template for personal preferences; copy it to the gitignored `global/PERSONAL.md`. |
| `global/external-skills.txt` | Third-party skills and their sources, installed from upstream, never vendored. |
| `global/TASTE.md` | Design taste: what good looks like, and what to reject. |
| `global/procedures/` | On-demand procedures, loaded only when invoked: `dod`, `report`, `ui-check`, `release`, `delegation`, `memory`. |
| `global/rules/` | One light, **path-scoped, semantic** rule per technology (terraform, kubernetes, docker, argocd, python, rust). Architecture only — no linter duplication. |
| `global/skills/` | All skills, one folder each (`SKILL.md` + optional `README.md` / `template.md`). Indexed in [docs/skills.md](docs/skills.md). |
| `global/commands/` | Tool-neutral slash commands (`feat.md`, `learn.md`, ...). |
| `global/agents/` | Subagents shared by every tool: `code-reviewer`, `explore`, `frontend-architecture`, `vibecoding-architecture`, `vibecoding-audit`, `vibecoding-blind-test`, `vibecoding-security` — model-pinned where the harness allows it, to keep delegated work cheap. |
| `LOCAL.md` | Gitignored machine facts (paths, hosts, tool locations). Never committed, never shared. |
| `.claude/CLAUDE.md` | → `../AGENTS.md` (symlink): project instructions for working on this repo |
| `.claude/rules/` · `.claude/skills/` · `.claude/commands/` · `.claude/agents/` | → matching `../global/*` (symlinks) |
| `.claude/settings.json` | Permissions (deny destructive/secret-reading, allow read-only) + `PreToolUse`/`UserPromptSubmit` command hooks → `scripts/*.sh`. |
| `.pi/extensions/enforce.ts` | pi enforcement adapter: a TypeScript shim that shells out to the same `scripts/*.sh` and maps the result to pi's `{ block, reason }`. |
| `scripts/check-branch.sh` | Block edits on `main`/`master`; escape hatch `ALLOW_MAIN_EDITS=1`. Only guards files inside the work tree (target path read from the hook input on stdin). |
| `scripts/check-precommit.sh` | Nudge `/precommit-setup` when no complete `.pre-commit-config.yaml`; throttled once per session via `$PRECOMMIT_SESSION_ID`. |
| `scripts/check-duplicates.py` | Flag a rule that repeats another one; run by `just check`. |
| `.pre-commit-config.yaml` | Git-native enforcement for **everyone** (agents + humans): Conventional Commits + `gitleaks` secret scan. |
| `Justfile` | `just check`: git hooks, markdownlint, the 80-line budget and the duplicate-rule check. |
| `bootstrap.sh` | Idempotently wire each selected agent: Claude symlinks, pi `skills[]` + `prompts[]`. (`.pi/extensions/` is auto-discovered by pi — nothing to wire.) |

## Setup

```bash
./bootstrap.sh
```

Run it after every fresh clone. It is idempotent and **required on Windows**, where
clones often don't preserve symlinks — `bootstrap.sh` recreates them. It also fixes
executable bits. Commit-time enforcement is wired separately via `pre-commit install`
against `.pre-commit-config.yaml` (see `/precommit-setup`).

### Optional tools the hooks use (all best-effort)

Hooks skip any tool that isn't installed, so nothing here is mandatory:
`terraform`, `tflint`, `tfsec`, `ruff`, `rustfmt`, `clippy`, `hadolint`,
`kubeconform`, `shfmt`, `shellcheck`, `jq`, `gitleaks`.

## Design rules

- **Rules are semantic/architectural only.** Syntax, formatting and style are
  deferred to the toolchain run in hooks (`terraform fmt`/`tflint`/`tfsec`, `ruff`,
  `clippy`, `hadolint`, `kubeconform`). A rule never restates what a linter checks.
- **Public-safe.** No company names, clusters, accounts, or internal patterns —
  dummy/generic examples only (`service-a`, `region-x`).
- **Guidance vs. enforcement** are kept separate so guidance stays portable.

## Agent status

| Agent | Guidance | Enforcement | Status |
|-------|----------|-------------|--------|
| Claude Code | `.claude/` symlinks | `settings.json` hooks → `scripts/` | wired |
| pi.dev | `skills[]` + `prompts[]` | `.pi/extensions/enforce.ts` → `scripts/` | wired |
| Cursor | `.cursor/rules/*.mdc` | `.cursor/hooks.json` → `scripts/` | designed |

Adding a tool = one new adapter + a few lines in `bootstrap.sh`; the source of truth
stays untouched. See [docs/architecture.md](docs/architecture.md) for the per-agent
details and the open Cursor questions.

# Skills

Skills are on-demand capabilities, one folder each under
[`global/skills/`](../global/skills/). Each folder holds a `SKILL.md`
(loaded by the agent) and an optional `README.md` / `template.md`. The `SKILL.md`
frontmatter `description` is the source of truth — the table below only indexes it.

| Skill | Does |
|-------|------|
| [adr](../global/skills/adr/) | Generate an Architecture Decision Record in MADR format — one decision, options, rationale. Tool-neutral. |
| [agentsmd-generator](../global/skills/agentsmd-generator/) | Generate a production-grade `AGENTS.md` by reading the repo. Auto-detects `--dev` / `--iac` / `--gitops`. |
| [code-audit](../global/skills/code-audit/) | One-pass code quality and architecture audit producing the two reports the Vibecoding Convention requires: architecture and security. |
| [copy-editing](../global/skills/copy-editing/) | Edit, tighten, proofread or refresh existing copy without rewriting from scratch; every edit removes AI tells. Point edits stay point edits. |
| [copywriting](../global/skills/copywriting/) | Write or rewrite page copy (homepage, landing, pricing, feature) and choose the headline or promise to lead with; claims must be supportable. |
| [cro](../global/skills/cro/) | Raise conversions on a page or form: what to change first, which field or element to add or remove. |
| [git-smart-commit](../global/skills/git-smart-commit/) | Group working-tree changes into coherent Conventional Commits after validation. Not for push, rebase, merge or history rewriting. |
| [jira-ticket-creation](../global/skills/jira-ticket-creation/) | Generate a Jira ticket (title + description) from a short subject; auto-detects the ticket type. |
| [mem0](../global/skills/mem0/) | The user's central memory shared across agents: recall preferences and project facts, store or correct durable user-stated facts. |
| [precommit-setup](../global/skills/precommit-setup/) | Scaffold a complete `.pre-commit-config.yaml` (gitleaks, hygiene, conventional + stack hooks). |
| [publish](../global/skills/publish/) | Weekly publishing coach: turn the week's commits into one drafted piece (French, then English, per channel) and log results. Never posts. |
| [rethink](../global/skills/rethink/) | Explicit-only design critique: recover the real goal, question settled choices, brainstorm alternatives against a local LLM, then stop for the human. |
| [terragrunt-dry](../global/skills/terragrunt-dry/) | Diagnose and design Terragrunt DRY infra (Azure / OpenTofu): include hierarchies, dependency wiring, `remote_state`, `generate`, `run --all` blast radius. |
| [vibecoding-contribute](../global/skills/vibecoding-contribute/) | Pre-flight a pull request, issue or vulnerability report to a project you do not maintain; drafts the description, stops before sending. |
| [vibecoding-init](../global/skills/vibecoding-init/) | Put a project under the Vibecoding Convention: declaration, disclosure, contribution policy, hooks, audit directory, then stop for the human to commit. |
| [vibecoding-release](../global/skills/vibecoding-release/) | Run the convention's release check before a version: `vibecheck --strict`, decided audit reports, matching declaration, release note with a named approver. |

## Vendored

`copywriting`, `copy-editing` and `cro` come from a third-party skill library.
They keep their upstream formatting and are excluded from markdownlint through
`.markdownlintignore`. Refresh them as a unit; do not restyle them in place.

## Requirements

- **Local LLM** (`rethink`): any OpenAI-compatible chat endpoint, taken from
  `$LOCAL_LLM_URL` with a localhost default. A reasoning model needs a large
  `max_tokens`; `reasoning_effort` accepts `xhigh`, `medium` or `low`. If it is
  down, the skill says so and continues alone.
- **Embeddings** (`rethink`, optional): an OpenAI-compatible `/v1/embeddings`
  endpoint, taken from `$SPARRING_EMBED_URL` with a localhost default. Used to
  merge near-duplicate ideas; off with a warning when unreachable.
- **Vibecoding Convention** (`code-audit`, `vibecoding-*`):
  <https://github.com/ikarys/vibecoding-convention>. It provides the `vibecheck`
  checker, the `templates/` directory and the `vibecoding-*` audit agents these
  skills call.
- **Python 3.11+** for the helper scripts (stdlib only). Tests:
  `python3 global/skills/rethink/test_storm.py`.

## Agents

Subagents live in [`global/agents/`](../global/agents/) and reach the tools the
same way the skills do.

| Agent | Does |
|-------|------|
| [code-reviewer](../global/agents/code-reviewer.md) | Read-only review of changes or a file set: findings and severity, no edits. |
| [explore](../global/agents/explore.md) | Read-only broad search across the repo: locates code, returns paths and snippets. |
| [frontend-architecture](../global/agents/frontend-architecture.md) | Reviews a web frontend's structure: component split, reuse, styling system, logic placement, duplication. |
| [vibecoding-architecture](../global/agents/vibecoding-architecture.md) | Reviews architecture against declared principles and documents; takes root, scope, optional previous review. |
| [vibecoding-audit](../global/agents/vibecoding-audit.md) | Audits a repository against the Vibecoding Convention after `vibecheck`; takes root, optional tag and JSON. |
| [vibecoding-blind-test](../global/agents/vibecoding-blind-test.md) | Runs a blind usability test from documentation only; takes product, persona, task, steps, report path. |
| [vibecoding-security](../global/agents/vibecoding-security.md) | Audits security claims, data exposure and tooling; takes root, optional commit range, run permission. |

## How skills are wired per agent

| Agent | Mechanism |
|-------|-----------|
| **Claude Code** | `.claude/skills` → `../global/skills` symlink (created by `bootstrap.sh`) |
| **pi.dev** | `skills[]` array in `~/.pi/agent/settings.json` points at `global/skills` (written by `bootstrap.sh pi`) |
| **Cursor** | n/a (Cursor has no skill concept) |

Both agents read the *same* folder — no copies, no drift. `.claude/agents` is a
symlink to `../global/agents`, so subagents are shared the same way. See
[Architecture](architecture.md).

## Adding a skill

1. Create `global/skills/<name>/SKILL.md` with frontmatter `name` + `description`.
2. Optional `README.md` (humans) and `template.md` (skill assets).
3. It is picked up automatically — Claude via the symlink, pi via the `skills[]`
   path. No bootstrap change needed.

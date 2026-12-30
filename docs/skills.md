# Skills

Skills are on-demand capabilities, one folder each under
[`global/skills/`](../global/skills/). Each folder holds a `SKILL.md`
(loaded by the agent) and an optional `README.md` / `template.md`. The `SKILL.md`
frontmatter `description` is the source of truth — the table below only indexes it.

| Skill | Does |
|-------|------|
| [adr](../global/skills/adr/) | Generate an Architecture Decision Record in MADR format — one decision, options, rationale. Tool-neutral. |
| [agentsmd-generator](../global/skills/agentsmd-generator/) | Generate a production-grade `AGENTS.md` by reading the repo. Auto-detects `--dev` / `--iac` / `--gitops`. |
| [code-audit](../global/skills/code-audit/) | Measured, rubric-based code audit (full repo or a branch diff): scores 11 axes, writes the convention's architecture and security reports, ends with a remediation plan. |
| [flux2-klein](../global/skills/flux2-klein/) | Create and edit images with FLUX.2 klein 4B running locally: short prose prompts, sizes, fixes. |
| [flux3-klein](../global/skills/flux3-klein/) | Create and edit images with FLUX.3 Klein on Hominfer: the agent writes the long caption the model needs; optional placement with boxes. |
| [git-smart-commit](../global/skills/git-smart-commit/) | Group working-tree changes into coherent Conventional Commits after validation. Not for push, rebase, merge or history rewriting. |
| [image-prompt](../global/skills/image-prompt/) | Advice to write the prompt of a picture, in any style, plus tested words and LoRAs for FLUX.3 Klein (`styles.md`). Text only, no script. |
| [jira-ticket-creation](../global/skills/jira-ticket-creation/) | Generate a Jira ticket (title + description) from a short subject; auto-detects the ticket type. |
| [mem0](../global/skills/mem0/) | The user's central memory shared across agents: recall preferences and project facts, store or correct durable user-stated facts. |
| [precommit-setup](../global/skills/precommit-setup/) | Scaffold a complete `.pre-commit-config.yaml` (gitleaks, hygiene, conventional + stack hooks). |
| [publish](../global/skills/publish/) | Weekly publishing coach: turn the week's commits into one drafted piece (French, then English, per channel) and log results. Never posts. |
| [rethink](../global/skills/rethink/) | Explicit-only design critique: recover the real goal, question settled choices, brainstorm alternatives against a local LLM, then stop for the human. |
| [terragrunt-dry](../global/skills/terragrunt-dry/) | Diagnose and design Terragrunt DRY infra (Azure / OpenTofu): include hierarchies, dependency wiring, `remote_state`, `generate`, `run --all` blast radius. |
| [z-image-turbo](../global/skills/z-image-turbo/) | Create images with a local Z-Image-Turbo through one script, with optional LoRAs. |

## External skills

Third-party skills are never vendored. [`global/external-skills.txt`](../global/external-skills.txt)
lists each one with its source (archify, impeccable, and copywriting, copy-editing, cro from
marketingskills, and the `vibecoding-*` skills and agents from the
[Vibecoding Convention](https://github.com/ikarys/vibecoding-convention)); they are installed from there.

## Requirements

- **Local LLM** (`rethink`): any OpenAI-compatible chat endpoint, taken from
  `$LOCAL_LLM_URL` with a localhost default. A reasoning model needs a large
  `max_tokens`; `reasoning_effort` accepts `xhigh`, `medium` or `low`. If it is
  down, the skill says so and continues alone.
- **Embeddings** (`rethink`, optional): an OpenAI-compatible `/v1/embeddings`
  endpoint, taken from `$SPARRING_EMBED_URL` with a localhost default. Used to
  merge near-duplicate ideas; off with a warning when unreachable.
- **Klein MCP servers** (`flux2-klein`, `flux3-klein`): the `klein` and
  `hominfer-klein` servers, not provided by this repository. Without the MCP tools, the
  skills call the same servers from the shell, at the path in the local environment file.
- **stable-diffusion.cpp and model files** (`z-image-turbo`): paths come from `$SD_CLI`
  and `$ZIMAGE_DIR`; the skill lists the other variables.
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

## How skills are wired per agent

| Agent | Mechanism |
|-------|-----------|
| **Claude Code** | `.claude/skills` → `../global/skills` symlink (in the repo); `~/.claude/skills/*` links (by `just install`) |
| **pi.dev** | `skills[]` array in `~/.pi/agent/settings.json` points at `global/skills` (written by `just install pi`) |
| **Codex / opencode / Fennec** | links in `~/.agents/skills/` (by `just install`) |
| **Cursor** | n/a (Cursor has no skill concept) |

Every agent reads the *same* folder — no copies, no drift. `.claude/agents` is a
symlink to `../global/agents`, so subagents are shared the same way. See
[Architecture](architecture.md).

## Adding a skill

1. Create `global/skills/<name>/SKILL.md` with frontmatter `name` + `description`.
2. Optional `README.md` (humans) and `template.md` (skill assets).
3. In the repo it is picked up through the symlink; run `just install` once to link it
   into the user-global dirs (pi reads the `skills[]` path directly).

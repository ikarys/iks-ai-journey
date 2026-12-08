# iks-agents-skills

Personal agent skills for Claude Code and compatible agents. One folder per skill, each with a `SKILL.md` (frontmatter `name` and `description`, then the instructions the agent follows), a `README.md` for humans, and optional helper files. Every skill stops for the human's decision: none of them commits, pushes, tags, or modifies the target on its own.

| Skill | What it does | Needs |
|---|---|---|
| [`rethink`](rethink/README.md) | Explicit-only design critique: recover the real goal, question the settled choices, brainstorm alternatives against the local LLM on a refereed board (`storm.py`), verify by running checks, stop for the human's choice. | A local OpenAI-compatible LLM; an embeddings endpoint for the duplicate check (optional). |
| [`code-audit`](code-audit/README.md) | One-pass code quality and architecture audit producing the two reports the Vibecoding Convention requires (architecture, security). | The `vibecoding-security`, `vibecoding-architecture` and `frontend-architecture` agents; `jscpd` via `npx`. |
| [`vibecoding-init`](vibecoding-init/README.md) | Bring a repository under the Vibecoding Convention: declaration, disclosure, contribution policy, hooks, audit directory. | `vibecheck` and the convention's `templates/`. |
| [`vibecoding-contribute`](vibecoding-contribute/README.md) | Pre-flight of a PR, issue or vulnerability report to a project you do not maintain. | Nothing beyond the agent. |
| [`vibecoding-release`](vibecoding-release/README.md) | Release check: `vibecheck --strict`, audit reports present and decided, declaration matches the repository, release note with a named approver. | `vibecheck`; the audit agents for a missing report. |
| [`publish`](publish/README.md) | Weekly publishing coach: turns the week's commits into one drafted piece (French, then English, per channel) and logs what each post produced. Never posts. | A local OpenAI-compatible LLM for drafting (optional). |

## Install

Clone the repository, then link each skill folder into your agent's skills directory. For Claude Code, the layout used here is a shared `~/.agents/skills` that `~/.claude/skills` points to:

```bash
git clone https://github.com/ikarys/iks-agents-skills ~/workspace/iks-agents-skills
for s in rethink code-audit vibecoding-init vibecoding-contribute vibecoding-release publish; do
  ln -s ~/workspace/iks-agents-skills/$s ~/.agents/skills/$s
  ln -s ~/.agents/skills/$s ~/.claude/skills/$s
done
```

A skill is invoked explicitly (`/rethink`, `/code-audit`, ...) or when the user literally asks for what its `description` says. None of them triggers on a passing question.

## Requirements

- **Local LLM** (`rethink`): any OpenAI-compatible chat endpoint. `$LOCAL_LLM_URL`, else `http://127.0.0.1:8000`, else the Windows host seen from WSL. A reasoning model needs a large `max_tokens`; `reasoning_effort` accepts `xhigh`, `medium` or `low`. If it is down, the skill says so and continues alone.
- **Embeddings** (`rethink`, optional): an OpenAI-compatible `/v1/embeddings` endpoint, `$SPARRING_EMBED_URL`, else `http://127.0.0.1:8002`. Used to merge near-duplicate ideas; off with a warning when unreachable.
- **Vibecoding Convention** (`code-audit`, `vibecoding-*`): https://github.com/ikarys/vibecoding-convention. It provides the `vibecheck` checker, the `templates/` directory and the `vibecoding-*` audit agents these skills call.
- **Python 3.11+** for the helper scripts (stdlib only). Tests: `python3 rethink/test_storm.py`.

Third-party skills and tool-managed ones are not included.

Maintainer: Ikarys <bikarys@proton.me>

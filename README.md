# iks-agents-skills

Personal agent skills: one folder per skill, each with a `SKILL.md` (frontmatter `name` and `description`, then the instructions) and optional helper files. Copy or symlink a folder into the skills directory of your agent.

| Skill | Purpose |
|---|---|
| [`rethink`](rethink/README.md) | Explicit-only design critique: recover the goal, question the choices, propose alternatives (a local LLM as a second voice), stop for the human's choice. |
| [`sparring`](sparring/README.md) | Experimental: a strong model and the local LLM debate on a shared board, a script referees, the agent arbitrates at checkpoints. |
| `code-audit` | Conformity audit of code. |
| `vibecoding-init` / `-contribute` / `-release` | Apply the [vibecoding convention](https://github.com/ikarys/vibecoding-convention). |

Third-party skills and tool-managed ones are not included.

Maintainer: Ikarys <bikarys@proton.me>

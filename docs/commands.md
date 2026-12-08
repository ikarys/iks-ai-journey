# Commands

Slash commands are reusable prompt templates under
[`global/commands/`](../global/commands/). The filename maps to the command
name (`chat-language.md` → `/chat-language`). Frontmatter `description` and
`argument-hint` are shared across agents; the body is the prompt.

| Command | Does |
|---------|------|
| [`/chat-language`](../global/commands/chat-language.md) | Switch the chat language for the rest of the session (artifacts stay English). |
| [`/fresh`](../global/commands/fresh.md) | Context-hygiene check — recommend `/clear` vs `/compact` to keep input-token cost down. |

## How commands are wired per agent

| Agent | Mechanism |
|-------|-----------|
| **Claude Code** | `.claude/commands` → `../global/commands` symlink (created by `bootstrap.sh`) |
| **pi.dev** | `prompts[]` array in `~/.pi/agent/settings.json` points at `global/commands` (written by `bootstrap.sh pi`) |
| **Cursor** | n/a in this repo |

## Caveat — argument interpolation

The body uses `$ARGUMENTS` (Claude's placeholder). pi's prompt-template
substitution token may differ; if `/chat-language fr` loads but the argument is not
interpolated, the placeholder needs adapting for pi. Confirm against a live pi.

## Adding a command

Create `global/commands/<name>.md` with frontmatter `description` +
`argument-hint`. Picked up automatically — Claude via the symlink, pi via the
`prompts[]` path.

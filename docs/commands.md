# Commands

Slash commands are reusable prompt templates under
[`global/commands/`](../global/commands/). The filename maps to the command
name (`chat-language.md` → `/chat-language`). Frontmatter `description` and
`argument-hint` are shared across agents; the body is the prompt.

| Command | Does |
|---------|------|
| [`/feat`](../global/commands/feat.md) | Implement a feature end to end: branch, trace, plan gate if non-trivial, tests, done. |
| [`/fix`](../global/commands/fix.md) | Reproduce, failing test, root-cause fix across all callers, done. |
| [`/task`](../global/commands/task.md) | Refactor, docs, chore, build, CI, perf or test work on a typed branch. |
| [`/audit`](../global/commands/audit.md) | Read-only audit by the vibecoding agents; ranked report in `audit/`. |
| [`/design`](../global/commands/design.md) | Questions, options, spec in `.agents/specs/` (+ ADR); no code. |
| [`/spike`](../global/commands/spike.md) | Time-boxed throwaway exploration answering one question; never merged. |
| [`/handoff`](../global/commands/handoff.md) | Write `.agents/STATE.md`, commit, push, then `/clear`. |
| [`/learn`](../global/commands/learn.md) | Turn a correction into a dup-checked rule in the right file, committed on a branch. |
| [`/chat-language`](../global/commands/chat-language.md) | Switch the chat language for the rest of the session (artifacts stay English). |
| [`/fresh`](../global/commands/fresh.md) | Context-hygiene check — recommend `/clear` vs `/compact` to keep input-token cost down. |

## Arguments and the `fields` frontmatter

Task commands take `key=value` arguments, e.g. `/feat name=add-pagination goal="paginate the audit list"`.
Every required field given: no questions; missing ones: one question round for those only. The shared
parsing rule lives in [`procedures/command-args.md`](../global/procedures/command-args.md). The `fields`
frontmatter key types each argument for clients that render a form; Claude Code ignores it.

## Mining repeated instructions

`just mine` scans the last 30 days of Claude Code transcripts for instructions repeated across
sessions and prints a triage list; promote the real rules with `/learn`. Lexical grouping only catches
near-verbatim repeats; set `MINE_LLM_URL` (OpenAI-compatible base URL, see `.env.example`) for semantic
grouping. Options: `just mine --days 90 --min-sessions 3 --lexical`.

## How commands are wired per agent

| Agent | Mechanism |
|-------|-----------|
| **Claude Code** | `.claude/commands` → `../global/commands` symlink (in the repo); `~/.claude/commands/*` links (by `just install`) |
| **pi.dev** | `prompts[]` array in `~/.pi/agent/settings.json` points at `global/commands` (written by `just install pi`) |
| **Codex / opencode** | links in `~/.codex/prompts/` / `~/.config/opencode/commands/` (by `just install`) |
| **Cursor** | n/a in this repo |

## Caveat — argument interpolation

The body uses `$ARGUMENTS` (Claude's placeholder). pi's prompt-template
substitution token may differ; if `/chat-language fr` loads but the argument is not
interpolated, the placeholder needs adapting for pi. Confirm against a live pi.

## Adding a command

Create `global/commands/<name>.md` with frontmatter `description` +
`argument-hint`. Picked up automatically — Claude via the symlink, pi via the
`prompts[]` path.

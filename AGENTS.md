# Contributing to this repository (agent instructions)

This repository is the single source of the user's agent configuration. `global/` is deployed to every
tool and machine; see `docs/architecture.md`.

- Generic files hold no machine facts: no model names, providers, private URLs, hosts, ports, usernames,
  tokens, shell or OS specifics. Write environment-dependent rules conditionally.
- One rule lives in exactly one file; the duplicate check in `just check` fails otherwise.
- `global/AGENTS.md` stays at or below 80 lines.
- Policy changes are recorded as ADRs in `docs/adr/`.
- Machine facts go to the gitignored `LOCAL.md`, never committed.
- `~/.claude` and other installed copies are only touched by the install scripts, after explicit approval.

Integration branch: `main`.

- Merge: the agent pushes the branch; the user merges into `main`.

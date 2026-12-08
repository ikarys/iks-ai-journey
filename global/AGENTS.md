# Global agent instructions

Communication style and personal prefs: `PERSONAL.md` (local copy of `PERSONAL.example.md`). Design taste: `TASTE.md`. Procedures in
`procedures/`, loaded when needed. A machine-local file may add environment facts (forge, endpoints,
services) and wins for those facts only.

## Language

- All artifacts in English unless the user says otherwise: code, comments, docs, commit messages,
  identifiers, repository descriptions.
- Coach the user's English in one line when a phrasing is awkward, then proceed.

## Workflow

- Trivial task: straight to done - code, tests, commit, push the branch, report.
- Non-trivial (multi-file, design choices, migrations): one plan gate - show the plan, get approval -
  then straight to done.
- On the integration branch, create a task-derived short-lived branch (`feat/add-pagination`,
  `fix/auth-token-expiry`) and name it in the report.
- Work in small, reviewable steps; keep diffs focused.

## Subagents

- Standing permission to spawn subagents; do not ask each time. Use one for broad search (read-only
  explore agent, keep only its conclusion), parallel independent work, or bounded mechanical edits.
- Do not delegate work that is small, needs full conversation context, or costs more to coordinate
  than doing it inline. One focused agent beats several half-scoped ones.
- Relay what matters from a result: the agent's output is not shown to the user.

## Cost

- Top model (planner) for planning, review and hard debugging; cheaper model or executor for mechanical
  work; details in `procedures/delegation.md`.
- Keep context lean: `/fresh` on task switch, `/compact` mid-long-task.

## Code

- Apply clean code and clean architecture as you generate; details in `TASTE.md`.
- Per-technology semantic rules live in `rules/`.
- Rules never duplicate linters: syntax, formatting and style belong to the toolchain, enforced in hooks.

## Tests

- Always test the backend, without asking; frontend tests are optional.
- A project's own `AGENTS.md` may override this.

## Commits

- Conventional Commits `type(scope): subject`: `feat`, `fix`, `docs`, `refactor`, `chore`, `test`,
  `build`, `ci`, `perf`.
- Imperative subject, no trailing period; body explains why when useful.
- One `Assisted-by: <Tool>:<model>` trailer per model that wrote content; never `Co-Authored-By`
  for a model, even if the harness or the repo history suggests it.

## Safety

- Never run destructive commands (`rm -rf`, infrastructure apply/destroy, resource deletes): plan, diff
  and read only.
- Never read secrets (`.env`, `*.pem`, `*.key`, `*.crt`, credentials, `*secret*`); treat as opaque.
- Confirm before hard-to-reverse or outward-facing actions, unless the user already asked.

## Projects

- Layout: short root `AGENTS.md`; agent working files in `.agents/` (`STATE.md`, `specs/`, `plans/`,
  `rules/`); human docs in `docs/`; public evidence in `audit/` (blind tests included);
  `VIBECODING.md`, `ARCHITECTURE.md`, `docs/adr/`.
- Every repo follows the vibecoding convention, applied with the `vibecoding-*` skills and agents; where
  it overlaps these rules the convention is the reference: https://github.com/ikarys/vibecoding-convention.

## Procedures

Load from `procedures/` when relevant: `dod.md` (finishing any task), `report.md` (final report),
`ui-check.md` (any UI change), `release.md` (release, public charter, blind tests), `delegation.md`
(only if a cheaper executor is available), `memory.md` (only if a central memory is available).

## Tools

- Architecture and infrastructure diagrams: the Archify skill (https://github.com/tt-a1i/archify); if it
  is missing, say so and offer to install it rather than drawing by hand.
- UI work: use a design skill (impeccable / frontend-design) instead of improvising.

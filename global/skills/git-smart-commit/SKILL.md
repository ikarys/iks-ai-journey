---
name: git-smart-commit
description: Analyze current Git changes (staged, unstaged, untracked), group them into coherent commits, and execute them as Conventional Commits after user validation. Use for "commit my work", "prepare commits", "clean up git status", end-of-session commits. NOT for push/pull/rebase/merge/branch/tag or rewriting history.
---

# Git Smart Commit

Organize working tree changes into atomic, well-scoped Conventional Commits — written in English — after explicit user validation.

## Scope & invariants

Two responsibilities only:

1. Analyze the current repository state.
2. Create validated commits.

Everything else is out of scope and must never run unless the user explicitly asks.

**Core invariant** — every grouping decision resolves to:
> One commit = one logical change = one `type(scope)` = a tree that still builds.

**Priorities** (when rules conflict, higher wins):
1. Never split a logical change.
2. Every commit must build.
3. Every commit should pass tests.
4. Only then optimize readability / atomicity.

### Write-command policy

Only `git add` and `git commit` may modify the repository, and only after explicit user validation. Any other write command is forbidden unless the user names it explicitly.

Tempting but forbidden (non-exhaustive): `git rm`, `git clean`, `git restore`, `git stash`, `git reset`, `git tag`, `git branch`, `git checkout`, `git mv`, `git commit --amend`, and all remote ops (`push`/`pull`/`fetch`/`merge`/`rebase`).

Inspection is read-only: no command may modify the working tree, index, history, branches, tags, or remotes during analysis.

## Phase 1 — Preflight & inspection

### Preflight

Abort with a clear message if:
- Not inside a Git repo (`git rev-parse --is-inside-work-tree`).
- A merge, rebase, cherry-pick, or bisect is in progress:
  ```
  git rev-parse --verify MERGE_HEAD 2>/dev/null || true
  git rev-parse --verify REBASE_HEAD 2>/dev/null || true
  git rev-parse --verify CHERRY_PICK_HEAD 2>/dev/null || true
  test -f .git/BISECT_LOG && echo "bisect in progress"
  ```
- Detached HEAD → warn, ask confirmation (commits get orphaned).
- Clean tree → stop: "Nothing to commit."

If `AGENTS.md` exists, read it for repo-specific constraints (scope format, crate short-name scopes). If `.husky/pre-commit`, `.git/hooks/pre-commit`, or a commitlint config exists, mention it so a hook rejection isn't a surprise.

### Inspect (read-only)

```
git status --short --branch
git diff --stat
git diff --cached --stat
```

**Diff size guard** — if combined diff > ~500 lines: use `--stat` as overview, fetch full diffs per file with `git diff -- <file>` (smallest first), warn if truncated. Otherwise fetch `git diff` and `git diff --cached`.

**Untracked files** — list separately; before grouping ask:
> "Found N untracked file(s): [list]. Include them? (all / select / skip)"

Never silently add untracked files.

**Sensitive file guard** — before grouping, scan staged + opted-in paths. Match against: `.env`, `.env.*`, `*.pem`, `*.key`, `*.p12`, `id_rsa*`, `*credentials*`, or content markers `BEGIN PRIVATE KEY`, `BEGIN OPENSSH PRIVATE KEY`, `BEGIN RSA PRIVATE KEY`, `BEGIN PGP PRIVATE KEY BLOCK`. On match, STOP and ask:
> "⚠ '<file>' looks like a secret. Commit it? (yes / skip / abort)"

Default **skip**. Never commit a matched file without explicit confirmation.

## Phase 2 — Analyze & group

For each changed file:

1. Read the diff to understand the nature of the change.
2. Identify type: `feat`, `fix`, `refactor`, `docs`, `style`, `test`, `chore`, `ci`, `perf`, `build`, `revert`.
3. Identify scope (see **Scope rules**).
4. Detect breaking changes (see **Breaking-change detection**).
5. Detect mechanical changes (see **Mechanical-change detection**).
6. Group files belonging to the same logical change.

### Grouping rules

- Same feature across multiple files → one commit.
- Test files + the code they test → same commit.
- Config/docs supporting a feature → same commit as the feature.
- A renamed/moved symbol + all its call-site updates → one commit.
- A new import/dependency + the code that uses it → one commit.
- Prefer module/directory proximity: same-package changes serving one purpose group together.
- Independent concerns → separate commits.
- When in doubt, split rather than merge — but never split changes that only make sense together (a commit must never leave the build broken).

**Isolate the noise** — keep these out of feature commits:
- Pure reformatting / whitespace → its own `style:` commit.
- Lockfiles (`package-lock.json`, `go.sum`, `Cargo.lock`, …) → travel with the `chore:`/`build:` dependency change, never with a feature.
- Generated / vendored artifacts → their own isolated commit, flagged as such.

**Mixed-concern file** — a commit is file-level at minimum. If one file's changes belong to two groups, do NOT silently lump it: surface it in review notes and suggest `git add -p`. The skill does not run `git add -p` itself.

**Order commits** so each is independently valid:

1. Foundational changes first (refactors, renames, infra the rest builds on).
2. Then features / fixes that depend on them.
3. Then docs / chore / style touch-ups.

If commit B cannot build without commit A → either merge A+B, or order A before B. Never leave a commit that breaks the tree.

### Scope rules

- Clear module/component/package target → use scope: `feat(auth): add token refresh`.
- Cross-cutting (global rename, dep bump, full format) → no scope: `chore: upgrade lodash to 4.17.21`.
- Small or flat repo with no module boundaries → no scope.
- Before formatting the scope, check `AGENTS.md` or remote hooks (some repos reject hyphens or special chars).

### Breaking-change detection

A change is breaking if it alters the externally reachable **public surface**. Per language:

```
Python  : `__all__` (source of truth); else top-level names without leading
          `_`; re-exports in __init__.py; Protocol/ABC public methods
Rust    : `pub` items (`pub(crate)` is internal)
Go      : capitalized identifiers
JS/TS   : `export`, `module.exports`, re-exports
Java/Kt/PHP/Swift : `public`/`open` modifier
C/C++   : declarations in headers, `extern`
Ruby    : methods without `private`/`protected`; CAPS constants
Elixir  : `def` (vs `defp`)   Zig: `pub`   Nim: `*`/`export`
Lua     : globals (no `local`) or returned module table
```

If the language is unknown: a symbol is public if documented, exported, or reachable outside its module without underscore-mangling or a private keyword. When uncertain, treat as public.

**Breaking signals**:
- Deleted/renamed public symbol.
- Changed signature of public function/method (removed param, removed kwarg with default, added required param without default, changed return type of typed function).
- Removed/renamed env var, CLI flag, or config key consumed externally.
- Removed/renamed public struct field, dataclass field, or type/trait.
- Changed exception type raised on public API (breaks catchers).
- DB migration that drops/renames a column or table (add nullable column = non-breaking).
- Removed or changed HTTP route, status code, or payload shape.
- Changed serialization format (JSON schema, proto) for external consumers.
- Major version bump of a published package/crate → assume breaking until proven otherwise.

**NOT breaking** (do not flag `!`):
- Internal/private (`_`-prefixed, `pub(crate)`, non-exported) changes.
- Added optional param with default, added dataclass field with default.
- Implementation-only refactor preserving the contract.
- Bug fix wrong → correct (debatable: note in body).

**Flagging**: when breaking, append `!` after type/scope (`feat(auth)!: …`) and add a `BREAKING CHANGE:` footer describing what breaks and the migration path.

**Uncertainty rule**: if confidence that a change is breaking is < 70%, do NOT flag `!`; add a body note: "behavior change in X — verify callers." Over-flagging pollutes the changelog; under-flagging breaks consumers. Prefer under-flag + explicit note over false-positive `!`.

### Mechanical-change detection

If a diff is mostly whitespace (formatter run: prettier/black/ruff/clang-format) → isolate as a single `style:` commit. If a diff is mostly pure rename (`git diff --find-renames`) → isolate as a `refactor:` mechanical commit first, then functional changes on top.

## Phase 3 — Propose commits

Print a compact plan. Every commit block carries: confidence, build/tests prediction, grouping rationale, temporal dependency. Include a `mechanical:` line only when the detection above fires.

```
════════════════════════════════════════════════════════════
 COMMIT PLAN   2 commits · 8 files · 1 untracked (asked)
════════════════════════════════════════════════════════════

[1/2] refactor(auth)!: rename User → Account
      confidence 96%   build ✓   tests ✓   breaking ✓
      mechanical: mostly rename (6 files)
      files  src/auth/user.rs (R)  src/api/*.rs (M)  tests/auth/* (M)
      group  rename symbol + all call sites — atomic, must move together
      deps   none (foundational)

      ┌─ body ─────────────────────────────────────────────
      │ Mechanical rename of public type User → Account.
      │ No behavior change.
      │
      │ BREAKING CHANGE: public API symbol renamed.
      └───────────────────────────────────────────────────

[2/2] feat(auth): add token refresh
      confidence 84%   build ✓   tests ✓
      files  src/auth/token.rs (A)  src/auth/mod.rs (M)
      group  new feature + its tests + config key it reads
      deps   needs [1/2] (Account rename)
```

Legend: `A` added, `M` modified, `D` deleted, `R` renamed.

### Field rules

- `confidence` — 90%+ obvious group (same module/feature). 60-89% judgment, prompt re-read. <60% surface conflict in review notes, propose `git add -p` split.
- `build`/`tests` — prediction only. `✓`/`✗`/`?` if uncertain. Never claim `✓` without basis.
- `breaking` — `✓` only if flagged `!`. `—` otherwise.
- `mechanical:` — present only when detection fires. Else omit.
- `group` — **mandatory**, one line. Answers "why these files in THIS commit". The skill's core value.
- `deps` — `none` or `needs [X/Y]` (one or several). Never empty.
- `body` — only if non-obvious *why* (see below). Else omit.

### When to include a body

- Breaking change (mandatory `BREAKING CHANGE:` footer).
- Non-obvious rationale not clear from the diff.
- Complex refactor touching multiple concerns.
- References to issues/RFCs/tickets/related commits.

Skip the body for trivial commits: `docs: fix typo`, `chore: bump lodash`, `style: format with prettier`.

### After the plan: exact commands

Print the commands that will run. For commits with bodies, show the full heredoc so the user can validate the final output precisely:

```
Commands to execute:
  git add -- "src/auth/oauth.ts" "src/auth/pkce.ts"
  git commit -F - <<'EOF'
feat(auth): add OAuth2 PKCE flow

Implements PKCE per RFC 7636 for public clients.

Closes: #142
EOF

  git add -- "src/api/user.ts"
  git commit -m "fix(api): handle null response in user endpoint"
```

Heredoc rules (apply everywhere a body is committed): use `<<'EOF'` (single-quoted) to prevent shell expansion; content and closing `EOF` flush-left (only the `git` commands are indented); avoid backticks, `$(...)`, `${...}`, and a literal `EOF` line in the body — rewrite if needed.

## Phase 4 — Wait for explicit validation

**DO NOT execute any commit without explicit user approval.**

The user can:
- Approve as-is → proceed to Phase 5.
- Edit a message → adjust and re-propose.
- Merge or split groups → re-propose.
- Drop a group → exclude from execution.
- Reorder groups → re-propose sequence.

## Phase 5 — Execute commits

For each validated commit, in order: `git add -- <file1> <file2> ...`, then commit by message complexity:

- **Subject only** → `git commit -m "type(scope): short description"`.
- **Subject + body + footer** → `git commit -F -` heredoc (default whenever a body is present, to preserve line breaks, bullets, and 72-char wrapping):

```
git commit -F - <<'EOF'
type(scope): short description

Body paragraph explaining what and why, wrapped at 72 chars.

- Bullet points render correctly in git log

Refs: #123
BREAKING CHANGE: what breaks and the migration path
EOF
```

Execution rules:
- Always `git add -- <path>` (the `--` guards paths starting with `-` or special chars).
- Quote paths with spaces or special characters.
- If a commit fails (hook rejection, signing prompt, …): STOP, report the error, do not continue with subsequent commits.

After all commits succeed, print `git log --oneline -N` (N = number of commits just created) and remind the user: **no push is performed** — they decide when and where to push.

## Conventional Commits — rules

All commits follow [Conventional Commits](https://www.conventionalcommits.org/).

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `ci`, `perf`, `build`, `revert`.

- **English only** — regardless of conversation language.
- Imperative mood, lowercase, no trailing period: `add`, not `added` / `adds`.
- Subject ≤ 72 characters.
- Blank line between subject and body (mandatory — parsers rely on it).
- Body wraps at 72 chars; carries only the non-obvious *why*; no filler, no restating the subject, no narrating *how*, **never lists changed files** (the diff already shows them). If nothing non-obvious, omit the body.
- Paragraphs for narrative, bullets (`-`) for enumerations.
- Footers at the end, separated by a blank line; one per line, format `Token: value` (`Refs: #123`, `Closes: #456`, `Co-authored-by: Name <email>`).
- Breaking changes: `!` after type/scope **and** `BREAKING CHANGE:` footer for high-impact changes.

## Edge cases & boundaries

Refuse with a clear message when:
- Nothing to commit.
- Merge/rebase/cherry-pick/bisect in progress (suggest `git status`).
- Detached HEAD (commits get orphaned) — ask confirmation before continuing.

Flag and ask before proceeding:
- Large binary / > 100 MB files (may need Git LFS).
- Mixed concerns in a single file → explain file-level minimum, suggest `git add -p` (skill does not run it).
- Pre-commit hook rejects a commit → stop the sequence, show hook output, let the user fix before retrying.
- `commit.gpgsign=true` → no change needed; may prompt for passphrase.

**Never execute** (out of scope, unless the user explicitly asks):
- `git push` — user decides when/where to push.
- Rebase, merge, cherry-pick, branch manipulation.
- History modification (`--amend`, `reset`).
- Tag creation.
- Remote operations (fetch, pull).
- `git add -p` interactive splitting (suggest it to the user if needed).

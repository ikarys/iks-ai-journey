# Code audit rubric

The yardstick every reviewer applies. Project rules (`AGENTS.md`, `VIBECODING.md`, `ARCHITECTURE.md`,
UI docs) override any default here. Each check names its default severity; raise or lower it with a
reason. Severities: `BLOCKER`, `DOC-WRONG`, `PAINFUL`, `MINOR`, nothing else.

## Evidence rules

- Every finding cites `path:line` you opened, names the concrete fix, and fits one axis.
- A finding that asks for a new abstraction, layer, trait, store or package names at least two real
  current users of it; otherwise drop it. Simplicity wins over speculative structure.
- A performance finding states its evidence: a hot path (request handler, loop over user data, render
  path), a complexity argument, or a measurement. Without it, mark it `unconfirmed`, MINOR at most.
- Method length is not a finding by itself. Length matters only when it hides several jobs.
- Data files (i18n tables, fixtures, generated code, migrations) are not god files.
- No style or formatting finding: the linter owns those.

## Axes

### 1. Structure

- Dependencies point inward; domain logic does no IO. PAINFUL.
- Persistence apart from transport (HTTP, CLI, UI). PAINFUL.
- Authorization is a testable policy, not checks scattered in handlers. PAINFUL (security reviewer
  raises it when data is exposed).
- Components and modules have a declared scope and do not reach into each other's internals; shared
  needs (security, tool access, models, config) come from one core. PAINFUL.

### 2. Modularity

- One responsibility per file and type; a file doing several jobs is a god file whatever its size.
  PAINFUL.
- Oversized files from the metrics: confirm by reading, split by responsibility, name the target
  files. PAINFUL when several jobs, MINOR when one cohesive job.
- Catch-all modules (`utils`, `helpers`, `common`, `misc`) holding unrelated things. MINOR.
- Code reused, or clearly reusable, by several components or projects and buried in one app: extract
  to its own crate, package or module (distinct dependencies, isolated tests). MINOR, PAINFUL when the
  copy already exists elsewhere.

### 3. Reuse

- jscpd clones: one function, component or helper instead of the copy. PAINFUL above the project's
  threshold or for clones over ~30 lines, else MINOR.
- Hand-rolled versions of an existing primitive, helper or library call. MINOR.

### 4. Simplicity

- Interface or trait with one implementation, factory with one product, wrapper that only forwards,
  config for a value that never changes, layer with no real boundary. MINOR, PAINFUL when it spans
  modules.
- Dependency doing what the language, stdlib or platform already does. MINOR.
- Dead code, unused flags, commented-out blocks. MINOR.

### 5. Readability

- Names say what things do; no abbreviations a newcomer must decode. MINOR.
- Explicit over clever: no hidden control flow, magic values, deep nesting (>3 levels) where an early
  return would do. MINOR.
- Comments explain why, not what; a stale comment that contradicts the code. MINOR (DOC-WRONG when it
  is a public doc).

### 6. Evolvability

- Adding a variant (provider, backend, page type) means editing a switch in several places instead of
  adding one unit. PAINFUL (open/closed).
- Subtypes or implementations that break the contract of what they replace. PAINFUL (Liskov).
- Callers forced to depend on methods they do not use: a fat interface or god struct passed around.
  MINOR (interface segregation).
- Tight coupling: a change in one module ripples through unrelated ones; hard-coded environment
  values (URLs, paths, limits) that belong in config. MINOR.
- Inheritance or composition used where it removes duplication; never inheritance for one subclass.

### 7. Security

Owned by the security reviewer and its report. The architecture report quotes its verdict and scores
the axis from its findings.

### 8. Performance

- N+1 queries; queries without limit or pagination on user-growable data. PAINFUL.
- Blocking IO or CPU-heavy work on an async runtime or the UI thread. PAINFUL.
- Quadratic or worse work on a hot path; repeated parsing, serialization or allocation in a loop.
  PAINFUL with evidence, else `unconfirmed` MINOR.
- Missing cache where the same expensive call (model, network, DB) repeats with the same input, or a
  cache without invalidation or TTL. MINOR.
- Frontend: needless re-renders, unmemoized expensive derivations, unbounded lists without
  virtualization, oversized bundle or eager loading of heavy routes. MINOR.

### 9. Design conformity

- Compare the code to `ARCHITECTURE.md`, ADRs (`docs/adr/`), specs and plans (`.agents/specs/`,
  `.agents/plans/`, `docs/`) and architecture diagrams. A statement the code contradicts is
  DOC-WRONG; a planned component or relation missing from the code is PAINFUL unless the plan marks it
  later.

### 10. Frontend components and styling

- Small components with one job; pages compose, they do not fetch, compute and render at once.
  PAINFUL above the project's threshold.
- Shared primitives (button, card, input, modal, panel) reused, same concept rendered the same
  everywhere. PAINFUL when a primitive exists and is bypassed in several places.
- One styling system; shared classes and tokens, no copy-pasted styles, no hard-coded colors or
  spacings, no inline styles or `!important` without reason. MINOR, PAINFUL when widespread.
- Business logic (totals, sorting, permissions) in the backend or a pure module, not in components.
  PAINFUL.
- One API client, typed responses. MINOR.
- Accessibility basics: real buttons, labelled inputs and icons. MINOR.

### 11. Tests and gate

- The project gate passes. BLOCKER when it fails.
- Backend logic without tests, or tests that do not assert the behavior they name. PAINFUL.
- Architecture rules the project declares but no check enforces. MINOR.
- No root `Justfile` (or equivalent task runner) to build, test and lint. MINOR.

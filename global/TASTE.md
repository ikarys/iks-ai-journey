# Design taste

- Aim for a clean, modular architecture: security first, efficient, maintainable, following KISS, SOLID
  and clean code / clean architecture as far as possible.
- KISS wins over speculative layers: no trait with a single implementation, no layer or package without
  a real boundary.
- Keep layers separate: domain logic without IO, persistence separate from transport (HTTP, CLI),
  authorization as a testable policy rather than scattered checks.
- Split into packages, crates or modules when it makes sense: distinct dependencies, reuse by several
  components, isolated testing.
- Single responsibility, no god files.
- Backend and frontend split into small reusable components; inheritance or composition when it helps.
- CSS reusable too: shared classes and tokens, no copy-pasted styles.
- Method length is not policed as long as the code makes sense.
- Favour readability and explicitness over cleverness.

## Project defaults

- Every app has a root `Justfile`: `just dev` starts the whole app in dev mode (all processes needed),
  plus build, test and lint recipes as useful.
- A `.env` for local development: `.env.example` committed, `.env` git-ignored.
- Database support for both SQLite and PostgreSQL.

# Agent rules

- Integration branch: `main` (trunk-based). Work on a short-lived branch; once the checks pass,
  the agent merges it into `main` itself and pushes, without asking.
- The skills are symlinked from this working tree (`~/.agents/skills/<skill>`), so leave the
  checkout on `main` when done.

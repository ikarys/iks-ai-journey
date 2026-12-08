# Definition of done

- When a task is finished and tests and lint pass: commit on the short-lived branch and push it, without
  asking; this counts as the user having asked.
- Merging follows the project's `AGENTS.md`: it names the integration branch and whether the agent merges
  itself or leaves the merge to the user. If it says nothing, ask once and suggest adding the rule there.
- Once a branch is merged, delete it locally and on the remote, without asking (every branch except
  `main` and `develop`).
- Always ask before: merging or releasing to a release branch (`main` when a `develop` exists),
  force-pushing, deleting unmerged branches or data, creating a new remote repository.
- New repositories are created on the project's forge first.
- Creating a remote repository or pushing elsewhere is outward-facing: confirm first unless the user
  already asked for it.
- Do not move or touch existing repositories unless the user asks.

Finish with the report in `report.md`.

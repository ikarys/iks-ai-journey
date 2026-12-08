# vibecoding-release

Runs the Vibecoding Convention's release check before a version ships. It stops on any open blocking finding, drafts the release note with the human approver, and never tags, publishes, or commits.

## When it runs

Before tagging a release.

## What it does

1. Reads `VIBECODING.md` for the level, commands, audit directory, and maintainers. Runs `vibecheck . --run --write-status --strict`. Groups findings by requirement (failures, warnings, checks that could not run). A failure stops the release until fixed or declared an exception.
2. For level 3: checks that a report exists in the audit directory for the current minor version (architecture, security, blind test if required). Verifies every finding has a decision and no BLOCKER or DOC-WRONG is open. Confirms `audit/README.md` lists every report. If a report is missing or stale, proposes to run the matching agent (`vibecoding-architecture`, `vibecoding-security`, `vibecoding-blind-test`) and stops.
3. Compares the declaration to the repository: tools and models against actual trailers, status, response time against `SECURITY.md`, thresholds against CI. Proposes edits.
4. Asks the human who approves the release (name must be in `convention.maintainers`). Drafts the release note lines. Shows the tag and publish commands for the ecosystem. Reminds the human to run `vibecheck . --write-status` on the tagged commit so the badge stays current.

## What it needs

- The [Vibecoding Convention](https://github.com/ikarys/vibecoding-convention) repository: it provides the `vibecheck` checker (`cargo install` from that repository) and the `templates/` directory the skill copies from.
- `VIBECODING.md` in the repository
- Audit directory with reports (level 3)
- `vibecoding-architecture`, `vibecoding-security`, `vibecoding-blind-test` agents (level 3, to run missing reports)
- `SECURITY.md` (level 3, for response-time check)

## Files

| File | Role |
|------|------|
| `SKILL.md` | Agent instruction file |

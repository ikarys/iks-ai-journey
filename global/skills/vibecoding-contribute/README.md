# vibecoding-contribute

Pre-flight check for a pull request, issue, or vulnerability report to a project you do not maintain, validated against Part B of the Vibecoding Convention (C1–C4). It drafts a truthful description and stops one command before sending.

## When it runs

Before opening any contribution (PR, issue, or vulnerability report) on someone else's repository.

## What it does

1. Reads the target project's rules: `CONTRIBUTING.md`, AI policy, PR/issue templates, `SECURITY.md`. If the project refuses AI-assisted contributions, it says so and stops. Notes the expected trailer, disclosure form, and scope rules.
2. Shows the full diff file by file and asks the human to confirm they understand every change. For each behaviour-changing hunk, names the covering test (or flags the PR as incomplete). For each user-visible change, names the affected documentation. Checks scope: one change, no unrelated reformatting, no unasked dependency bump. Runs the project's tests and lint.
3. For a bug or vulnerability report: reproduces it, records exact steps, versions, and output. If it cannot reproduce, it says so. For a vulnerability, sends through the channel `SECURITY.md` names, never as a public issue.
4. Writes the description (what and why, AI assistance, what was checked) and ensures every AI-written commit carries the target's expected trailer. Shows the command that opens the PR or issue. The human sends it and answers the review themselves.

## What it needs

Nothing beyond the agent: it reads the target's files and runs the commands the target's guide specifies. The rules it applies are Part B of the [Vibecoding Convention](https://github.com/ikarys/vibecoding-convention).

## Files

| File | Role |
|------|------|
| `SKILL.md` | Agent instruction file |

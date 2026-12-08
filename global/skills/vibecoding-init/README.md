# vibecoding-init

Brings a repository under the Vibecoding Convention at a level chosen by the human. It writes the declaration, disclosure, contribution policy, hooks, and audit directory, then stops for the human to commit.

## When it runs

A project adopts the Vibecoding Convention for the first time, or an existing project changes its declared level.

## What it does

1. Asks the human, in one message, for decisions only they can make: level, maintainers, review policy, project status, security response time, AI tools and attribution trailer, licence stance, and (for level 2+) coverage, maintainability thresholds, audit cadence; (for level 3) audit directory, check interval, blind-test applicability.
2. Reads the repository: manifests, CI, hooks, `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, agent instruction files, licence. Proposes the commands for test, lint, format, coverage, audit, static analysis, secrets, and outdated checks.
3. Writes `VIBECODING.md` from the template with all confirmed values.
4. Updates `README.md` (AI-assistance line, status badge), `CONTRIBUTING.md` (AI contribution policy, trailer, verification evidence, PR template), and each existing agent instruction file with the convention section. Configures the human's AI tool to emit the chosen commit trailer.
5. For level 2+: adds a pre-commit secrets scanner (`gitleaks` if none in use) and the confirmed commands to CI. Creates `audit/README.md`. For level 3: adds `SECURITY.md`, `ARCHITECTURE.md`, and `docs/adr/` skeletons. Configures Dependabot or Renovate for dependency updates.
6. Runs `vibecheck . --write-status`, fixes what it can, shows the full diff, and gives the first commit message. The human commits.

## What it needs

- The [Vibecoding Convention](https://github.com/ikarys/vibecoding-convention) repository: it provides the `vibecheck` checker (`cargo install` from that repository) and the `templates/` directory the skill copies from.
- `gitleaks` (level 2+, if no scanner is already in use)
- Dependabot or Renovate (or the project's `outdated` command)
- The human's AI tool settings (e.g. Claude Code `settings.json`)

## Files

| File | Role |
|------|------|
| `SKILL.md` | Agent instruction file |

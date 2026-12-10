# Rules

Rules are **semantic / architectural** guidance, one light file per technology under
[`global/rules/`](../global/rules/). Each is **path-scoped** via frontmatter
(`title`, `description`, `paths:`) so it applies only to matching files.

| Rule | Scope |
|------|-------|
| [argocd](../global/rules/argocd.md) | Argo CD / GitOps |
| [docker](../global/rules/docker.md) | Dockerfiles and Compose |
| [kubernetes](../global/rules/kubernetes.md) | Kubernetes manifests |
| [python](../global/rules/python.md) | Python |
| [rust](../global/rules/rust.md) | Rust |
| [terraform](../global/rules/terraform.md) | Terraform / HCL |

## Rules vs. linters — separation of concerns

Rules carry **architecture only**. Syntax, formatting and style are owned by the
toolchain run in hooks (`terraform fmt`/`tflint`/`tfsec`, `ruff`, `clippy`,
`hadolint`, `kubeconform`, `shellcheck`). **A rule never restates what a linter
checks** — if a linter can catch it, the rule stays silent. See
[`AGENTS.md` → Rules & linters](../AGENTS.md).

## How rules are wired per agent

| Agent | Mechanism |
|-------|-----------|
| **Claude Code** | `.claude/rules` → `../global/rules` symlink (in the repo); globally, `AGENTS.md` points at `global/rules/` |
| **pi.dev** | read as part of the project context |
| **Cursor** | map frontmatter `paths:` → `.cursor/rules/*.mdc` `globs:` (designed, not shipped) |

## Adding a rule

Create `global/rules/<tech>.md` with frontmatter `title`, `description`, and
`paths:` globs. Keep it semantic — defer anything a linter owns.

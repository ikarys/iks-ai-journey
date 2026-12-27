set dotenv-load

# Repository checks: lint, size budget, one rule = one place.
check:
    SKIP=markdownlint pre-commit run --all-files
    npx -y markdownlint-cli@0.44.0 --config .markdownlint.yaml "**/*.md"
    test "$(wc -l < global/AGENTS.md)" -le 80 || { echo "global/AGENTS.md exceeds 80 lines"; exit 1; }
    python3 scripts/check-duplicates.py
    python3 scripts/test_mine_rules.py
    python3 scripts/test_install.py
    cd global/skills/code-audit && python3 test_measure.py
    cd global/skills/z-image-turbo/scripts && python3 test_generate.py

# Instructions repeated across agent transcripts, to triage with /learn (semantic if MINE_LLM_URL is set).
mine *args:
    python3 scripts/mine-rules.py {{args}}

# Install the config into Claude Code, Codex, opencode, Fennec, pi (detected ones by default; --dry-run to preview).
install *args:
    python3 scripts/install.py {{args}}

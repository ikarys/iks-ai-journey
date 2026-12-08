# Repository checks: lint, size budget, one rule = one place.
check:
    SKIP=markdownlint pre-commit run --all-files
    npx -y markdownlint-cli@0.44.0 --config .markdownlint.yaml "**/*.md"
    test "$(wc -l < global/AGENTS.md)" -le 80 || { echo "global/AGENTS.md exceeds 80 lines"; exit 1; }
    python3 scripts/check-duplicates.py

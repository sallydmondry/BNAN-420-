#!/usr/bin/env bash
# One command runs everything: lint, types, unit + architecture tests, distinctness, docs, contrast, eval, build.
#   ./scripts/check.sh            (or `make check` where make is installed)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=".venv/bin/python"
export PATH="$HOME/.local/node/bin:$PATH" LLM_MODE=off
step() { printf "\n\033[1m▸ %s\033[0m\n" "$1"; }

step "Backend lint (ruff)";              .venv/bin/ruff check backend scripts
step "Backend format (ruff format)";     .venv/bin/ruff format --check backend scripts
step "Backend types (mypy)";             .venv/bin/mypy
step "Unit + architecture tests";        $PY -m pytest -q
step "Distinctness matrix";              $PY -m scripts.distinctness_report > /dev/null && echo "0 shared cells"
step "AGENT_CONTRACTS.md up to date";    $PY -m scripts.gen_agent_contracts --check
step "WCAG AA contrast";                 $PY -m scripts.contrast_check > /dev/null && echo "all token pairs pass"
step "Ground-truth eval vs approved";    $PY -m scripts.eval_snapshot --compare eval/approved.json 2>&1 | grep -v "INFO\|RapidOCR"
step "Frontend lint (ESLint)";           (cd frontend && npx eslint . --max-warnings 0)
step "Frontend format (Prettier)";       (cd frontend && npx prettier --check src "*.ts" "*.js" > /dev/null) && echo "formatted"
step "Frontend types + build";           (cd frontend && npm run build > /dev/null) && echo "tsc strict + vite build ok"
printf "\n\033[1mAll checks passed.\033[0m\n"

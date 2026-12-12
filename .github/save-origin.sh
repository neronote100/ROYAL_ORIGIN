#!/usr/bin/env bash
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${GITHUB_REF:-}" == refs/heads/main ]]
git config user.name "royal-origin[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add site/data/catalog.json engine/debut_state.json
if [[ -f engine/historical_state.json ]]; then git add engine/historical_state.json; fi
if ! git diff --cached --quiet; then
  git commit -m "$1"
  # A concurrent update must fail before verification. Never force or auto-merge state.
  git push origin HEAD:refs/heads/main
fi

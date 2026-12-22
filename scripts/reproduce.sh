#!/usr/bin/env bash
set -euo pipefail

usage() {
  printf '%s\n' "Usage: $0 offline [OUTPUT]" \
    "Verify the paper offline and optionally save its recomputed numbers in OUTPUT."
}

if [[ ${1:-} == "-h" || ${1:-} == "--help" ]]; then
  usage
  exit 0
fi
if [[ ${1-offline} != offline || $# -gt 2 || ( $# -eq 2 && -z ${2:-} ) ]]; then
  usage >&2
  exit 2
fi

CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
if ! command -v uv >/dev/null 2>&1; then
  printf '%s\n' "ERROR: uv is required: https://docs.astral.sh/uv/" >&2
  exit 2
fi

uv sync --frozen
uv run --frozen mv-law data verify
uv run --frozen pytest -q -m "not live"
uv run --frozen ruff check \
  scripts tests/test_release_audit.py tests/analysis analysis mv_law/repro \
  mv_law/llm/deepinfra.py mv_law/llm/provider.py
uv run --frozen ruff check --select E9,F63,F7,F82 mv_law tests scripts experiments
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  uv run --frozen python scripts/release_audit.py --content-only
fi

# Section 5.1 uses corrected dates and the end-of-effective-day rule.
args=(--check)
if (( $# == 2 )); then
  mkdir -p -- "$2"
  args+=(--write "$2/recomputed_paper_numbers.json")
fi
uv run --frozen python -m analysis.paper "${args[@]}"

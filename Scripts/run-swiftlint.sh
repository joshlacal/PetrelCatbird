#!/usr/bin/env bash
# Shared SwiftLint runner for both lefthook and GitHub Actions CI.
#
# Resolves the checksum-pinned SwiftLint binary via Scripts/install-swiftlint.sh
# (cached under .build/release-tools locally or $RUNNER_TEMP in CI) and runs
# either full-repo lint (no args) or file-scoped lint (staged/explicit paths).
#
# Usage:
#   Scripts/run-swiftlint.sh                  # full-repo lint (CI)
#   Scripts/run-swiftlint.sh <file1> [...]    # file-scoped lint (pre-commit)

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SWIFTLINT_DIR="$("$ROOT/Scripts/install-swiftlint.sh" --print-dir)"
SWIFTLINT_BIN="$SWIFTLINT_DIR/swiftlint"

cd "$ROOT"

REPORT_FILE="$(mktemp)"
trap 'rm -f "$REPORT_FILE"' EXIT

swiftlint_rc=0
if [[ $# -eq 0 ]]; then
  "$SWIFTLINT_BIN" lint --reporter json --quiet > "$REPORT_FILE" || swiftlint_rc=$?
else
  "$SWIFTLINT_BIN" lint --reporter json --quiet --force-exclude -- "$@" > "$REPORT_FILE" || swiftlint_rc=$?
fi

if [[ "$swiftlint_rc" -ne 0 && "$swiftlint_rc" -ne 2 ]]; then
  echo "ERROR: swiftlint exited unexpectedly with status ${swiftlint_rc}." >&2
  exit "$swiftlint_rc"
fi

if [[ $# -eq 0 ]]; then
  python3 "$ROOT/Scripts/check-swiftlint-baseline.py" \
    --check \
    --budget .swiftlint-budget.json \
    --report "$REPORT_FILE"
else
  python3 "$ROOT/Scripts/check-swiftlint-baseline.py" \
    --check \
    --budget .swiftlint-budget.json \
    --report "$REPORT_FILE" \
    --files "$@"
fi

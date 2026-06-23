#!/usr/bin/env bash
# Rerun Step 7-9 extraction with conservative concurrency.
#
# The Python extractors already support resume:
# - successful records are skipped
# - records saved with "error" are retried
# - papers without PDFs are skipped
#
# Usage:
#   bash scripts/rerun_07_09_extract.sh
#
# Optional:
#   MAX_WORKERS=2 bash scripts/rerun_07_09_extract.sh
#   STEPS="7 9" bash scripts/rerun_07_09_extract.sh

set -u -o pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
LOG_DIR="$PROJECT_DIR/data/progress"
STAMP="$(date +%Y%m%d_%H%M%S)"

cd "$PROJECT_DIR"
mkdir -p "$LOG_DIR"

export PYTHONPATH="$PROJECT_DIR/.deps${PYTHONPATH:+:$PYTHONPATH}"

# The campus API must be reached directly; the local HTTP proxy breaks TLS.
unset ALL_PROXY HTTPS_PROXY HTTP_PROXY https_proxy http_proxy 2>/dev/null || true
export NO_PROXY=localhost,127.0.0.1,.openapi-sj.sii.edu.cn
export PYTHONUNBUFFERED=1

# Previous runs used higher concurrency and hit many stream timeouts.
export MAX_WORKERS="${MAX_WORKERS:-4}"
STEPS="${STEPS:-7 8 9}"

run_step() {
  local step="$1"
  local script=""
  local log_file=""

  case "$step" in
    7)
      script="scripts/07_extract_research_problems.py"
      log_file="$LOG_DIR/rerun_step07_${STAMP}.log"
      ;;
    8)
      script="scripts/08_extract_theory_models.py"
      log_file="$LOG_DIR/rerun_step08_${STAMP}.log"
      ;;
    9)
      script="scripts/09_extract_algorithms.py"
      log_file="$LOG_DIR/rerun_step09_${STAMP}.log"
      ;;
    *)
      echo "Unknown step: $step" >&2
      return 2
      ;;
  esac

  echo "[$(date '+%F %T')] Step $step start: MAX_WORKERS=$MAX_WORKERS"
  echo "Log: $log_file"

  python3 -u "$script" 2>&1 | tee "$log_file"
  local status="${PIPESTATUS[0]}"

  if [[ "$status" -eq 0 ]]; then
    echo "[$(date '+%F %T')] Step $step finished"
  else
    echo "[$(date '+%F %T')] Step $step failed with exit code $status" >&2
  fi

  return "$status"
}

overall_status=0
for step in $STEPS; do
  if ! run_step "$step"; then
    overall_status=1
  fi
done

echo "Rerun logs:"
find "$LOG_DIR" -maxdepth 1 -type f -name "rerun_step*_${STAMP}.log" -print

exit "$overall_status"

#!/usr/bin/env bash
# Run daily incremental update: detect new authors/papers, filter, download, analyse.
#
# Usage:
#   bash scripts/run_daily_update.sh [--no-analysis] [--author "Name"] [--force]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

export PYTHONPATH="$PROJECT_DIR/.deps${PYTHONPATH:+:$PYTHONPATH}"

unset ALL_PROXY 2>/dev/null || true
export HTTP_PROXY=http://127.0.0.1:23380
export HTTPS_PROXY=http://127.0.0.1:23380
export http_proxy=http://127.0.0.1:23380
export https_proxy=http://127.0.0.1:23380
export NO_PROXY=localhost,127.0.0.1
export PYTHONUNBUFFERED=1

python3 -u scripts/daily_update.py "$@"

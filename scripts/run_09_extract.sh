#!/usr/bin/env bash
# Run Step 9: extract algorithm/method usage per paper via the campus-hosted ds-v4-pro API.
#
# Usage:
#   bash scripts/run_09_extract.sh
#
# Optional:
#   MAX_WORKERS=8 bash scripts/run_09_extract.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

export PYTHONPATH="$PROJECT_DIR/.deps${PYTHONPATH:+:$PYTHONPATH}"

# The campus API must be reached directly; the local HTTP proxy breaks TLS.
unset ALL_PROXY HTTPS_PROXY HTTP_PROXY https_proxy http_proxy 2>/dev/null || true
export NO_PROXY=localhost,127.0.0.1,.openapi-sj.sii.edu.cn
export PYTHONUNBUFFERED=1

python3 -u scripts/09_extract_algorithms.py

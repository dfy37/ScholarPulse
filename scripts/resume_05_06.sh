#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export MAX_WORKERS="${MAX_WORKERS:-32}"
export DOWNLOAD_WORKERS="${DOWNLOAD_WORKERS:-32}"

mkdir -p data/progress
LOG="data/progress/rerun_step05_ds_v4_pro_$(date +%Y%m%d_%H%M%S).log"

echo "Step 5: resume with ds-v4-pro (workers=$MAX_WORKERS)"
python scripts/05_filter_relevance.py 2>&1 | tee "$LOG"

echo "Step 6: download PDFs (workers=$DOWNLOAD_WORKERS)"
python scripts/06_download_pdfs.py

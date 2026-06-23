#!/usr/bin/env bash
# Run Step 5: filter data/progress/deduplicated_papers.json for relevance.
# Requires the vLLM server to be running at http://localhost:8000.
#
# Usage:
#   bash scripts/run_05_filter.sh
#
# Optional overrides:
#   VLLM_BASE_URL=http://localhost:8000/v1 \
#   FILTER_MODEL=qwen3_5-122b-a10b \
#   FILTER_INPUT=data/progress/deduplicated_papers.json \
#   FILTER_OUTPUT=data/filtered_papers_dedup.json \
#   bash scripts/run_05_filter.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# The vLLM server is local — bypass all proxy settings so the OpenAI SDK
# connects directly to localhost instead of going through the SOCKS proxy.
export NO_PROXY=localhost,127.0.0.1
unset ALL_PROXY  HTTPS_PROXY  HTTP_PROXY  https_proxy  http_proxy 2>/dev/null || true

# Wait for the server to be ready before starting.
echo "Checking vLLM server at ${VLLM_BASE_URL:-http://localhost:8000} ..."
for i in $(seq 1 30); do
    if curl -sf --max-time 5 http://localhost:8000/health > /dev/null 2>&1; then
        echo "Server is ready."
        break
    fi
    if [ "$i" -eq 30 ]; then
        echo "ERROR: vLLM server did not become ready after 150 s. Aborting."
        exit 1
    fi
    echo "  waiting... (${i}/30)"
    sleep 5
done

python3 scripts/05_filter_relevance.py

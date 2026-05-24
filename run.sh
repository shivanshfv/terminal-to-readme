#!/usr/bin/env bash
# Terminal-to-README launcher.
set -euo pipefail

cd "$(dirname "$0")"

PORT="${PORT:-8503}"

STREAMLIT="$(command -v streamlit || true)"
if [[ -z "$STREAMLIT" ]]; then
  echo "streamlit not found. Install with: pip install -r requirements.txt"
  exit 1
fi

# Free the port if a previous instance is still running.
pkill -f "streamlit run app.py --server.port ${PORT}" 2>/dev/null || true
sleep 1

"$STREAMLIT" run app.py \
  --server.port "$PORT" \
  --server.headless true \
  --browser.gatherUsageStats false

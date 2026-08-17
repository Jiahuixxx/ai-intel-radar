#!/usr/bin/env bash
# 周报：汇总最近一周的每日洞察 → claude -p 合成 → 按 PUSH_PROVIDER 推送。
# 手动：bash run_weekly.sh   |   定时见 ../references/scheduling.md（例：周五 14:00）
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"
export PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
mkdir -p data/logs
PY="$(command -v python3)"
"$PY" weekly_report.py --date "$(date +%F)" 2>&1 | tee -a "data/logs/weekly_$(date +%F).log"

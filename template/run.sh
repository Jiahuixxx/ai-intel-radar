#!/usr/bin/env bash
# AI 竞品情报雷达 · 主流水线：抓取 → 摘要 → 清理 → 洞察 → 渲染 → 发布 → 推送
# （周报是独立的 run_weekly.sh）
# 手动运行：bash run.sh
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# 定时环境(launchd/cron)PATH 精简，补齐以便找到 claude / python3
export PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"

mkdir -p data/logs
# 运行锁：同一时刻只允许一个运行（定时 vs 手动不并发）。mkdir 原子；正常结束自动清。
# 陈旧锁(>3h=判定卡死的运行)自动清除，避免某次卡死后永久阻塞后续定时任务。
LOCK="$DIR/data/.run.lock"
if [ -d "$LOCK" ] && [ -n "$(find "$LOCK" -maxdepth 0 -mmin +180 2>/dev/null)" ]; then
  echo "[run] 发现陈旧锁(>3h)，判定为卡死的运行，清除后继续。"
  rmdir "$LOCK" 2>/dev/null || true
fi
if ! mkdir "$LOCK" 2>/dev/null; then
  echo "[run] 已有运行在进行中（锁 $LOCK 存在），本次跳过。"
  exit 0
fi
trap 'rmdir "$LOCK" 2>/dev/null || true' EXIT

DAY="$(date +%F)"
LOG="data/logs/run_${DAY}.log"
PY="$(command -v python3)"

{
  echo "===== run $(date '+%F %T') ====="
  echo "[1/6] fetch";     "$PY" fetch.py
  echo "[2/6] summarize"; "$PY" summarize.py --date "$DAY"
  echo "[3/6] prune";     "$PY" prune.py --date "$DAY"
  echo "[4/6] insights";  "$PY" insights.py --date "$DAY"
  echo "[5/6] render";    "$PY" render.py --date "$DAY"
  echo "[6/6] publish+push"
  "$PY" publish.py || true
  "$PY" push.py --date "$DAY" || true
  echo "===== done $(date '+%F %T') ====="
} 2>&1 | tee -a "$LOG"

# 跑完自动打开看板（macOS）。定时任务里设 AIR_OPEN=0 可禁用弹窗。
if [ "${AIR_OPEN:-1}" != "0" ] && command -v open >/dev/null 2>&1; then
  open "$DIR/out/dashboard.html" || true
fi

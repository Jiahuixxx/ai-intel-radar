#!/usr/bin/env bash
# 从 template/ 脚手架出一个新的雷达实例目录。
# 用法：bash scripts/new_pipeline.sh <目标目录> [track]
#   track 可选：ai-trading（默认预设）| ai-consumer，会写进实例的 config.TRACK。
# 例：
#   bash scripts/new_pipeline.sh ~/ai-trading-radar
#   bash scripts/new_pipeline.sh ~/ai-consumer-radar ai-consumer
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${1:?用法: bash scripts/new_pipeline.sh <目标目录> [ai-trading|ai-consumer]}"
TRACK="${2:-}"

if [ -e "$DEST" ]; then
  echo "[new] 目标已存在：$DEST（换个目录，避免覆盖）"; exit 1
fi

cp -r "$SKILL_DIR/template" "$DEST"
cp "$DEST/.env.example" "$DEST/.env" 2>/dev/null || true

if [ -n "$TRACK" ]; then
  # 把 config.py 里的 TRACK = "..." 改成指定预设
  python3 - "$DEST/config.py" "$TRACK" <<'PY'
import re, sys
path, track = sys.argv[1], sys.argv[2]
s = open(path, encoding="utf-8").read()
s2 = re.sub(r'^TRACK\s*=\s*".*?"', f'TRACK = "{track}"', s, count=1, flags=re.M)
open(path, "w", encoding="utf-8").write(s2)
print(f"[new] 已设 TRACK = {track}")
PY
fi

echo "[new] 实例已创建：$DEST"
echo "      下一步：编辑 $DEST/config.py（选 TRACK / 调各源查询 / 相关性词表），可选填 $DEST/.env"
echo "      然后：cd $DEST && bash run.sh"

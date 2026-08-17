#!/usr/bin/env bash
# 从 template/ 脚手架出一个新的流水线实例目录。
# 用法：bash scripts/new_pipeline.sh <目标目录> [示例名]
#   示例名可选，取自 examples/ 下的子目录（如 ai-agents），会用其 config.py 覆盖默认。
# 例：
#   bash scripts/new_pipeline.sh ~/my-community-digest
#   bash scripts/new_pipeline.sh ~/ai-agents-digest ai-agents
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${1:?用法: bash scripts/new_pipeline.sh <目标目录> [示例名]}"
EXAMPLE="${2:-}"

if [ -e "$DEST" ]; then
  echo "[new] 目标已存在：$DEST（换个目录，避免覆盖）"; exit 1
fi

cp -r "$SKILL_DIR/template" "$DEST"
cp "$DEST/.env.example" "$DEST/.env" 2>/dev/null || true

if [ -n "$EXAMPLE" ]; then
  EX_CFG="$SKILL_DIR/examples/$EXAMPLE/config.py"
  if [ -f "$EX_CFG" ]; then
    cp "$EX_CFG" "$DEST/config.py"
    echo "[new] 已套用示例配置：$EXAMPLE"
  else
    echo "[new] 未找到示例 $EXAMPLE（$EX_CFG），保留默认 config.py"
  fi
fi

echo "[new] 实例已创建：$DEST"
echo "      下一步：编辑 $DEST/config.py（主题/源/词表），可选填 $DEST/.env（发布/推送凭证）"
echo "      然后：cd $DEST && bash run.sh"

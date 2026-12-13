#!/usr/bin/env bash
# 每日 PostgreSQL 滚动备份脚本（默认保留最近 7 天，保存完整的文章发现轨迹、AI 评分与日报归档）
set -euo pipefail
cd "$(dirname "$0")"

BACKUP_DIR="${BACKUP_DIR:-./.data/backups}"
KEEP_DAYS="${KEEP_DAYS:-7}"
mkdir -p "$BACKUP_DIR"

OUT_FILE="${BACKUP_DIR}/myhot-$(date +%F).dump.gz"
docker compose exec -T db pg_dump -U aihot aihot < /dev/null | gzip > "$OUT_FILE"

# 滚动清理超出保留份数的旧备份
ls -1t "${BACKUP_DIR}"/myhot-*.dump.gz 2>/dev/null | tail -n +"$((KEEP_DAYS + 1))" | while IFS= read -r old; do
  rm -f "$old"
done
echo "✓ 已备份至 $OUT_FILE"

#!/usr/bin/env bash
# 本地 GPU 自愈与 GitHub Trending 时间戳补齐脚本（建议由 systemd timer / cron 每 30 分钟执行一次）：
#   1. 为 RSSHub GitHub Trending 无 pubDate 条目自动回填首次上榜时间（discovered_at）并放行展示；
#   2. 可选探测外部反向代理/隧道健康状态（仅当配置了 PANEL_PUBLIC_HEALTHCHECK_URL 时启用）；
#   3. 探测本地 GPU（如 RTX 4090 Ollama / vLLM）当他项训练/仿真释放显存恢复空闲后，自动将积压的 failed 文章重新入队分析。
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
set -uo pipefail
cd "$(dirname "$0")"

LOG="${RECOVER_LOG:-/tmp/myhot-local-recover.log}"
ts() { date '+%m-%d %H:%M:%S'; }

env_val() {
  grep -E "^${1}=" .env 2>/dev/null | head -n1 | cut -d= -f2- || true
}

SITE_BASE="$(env_val SITE_URL)"
SITE_BASE="${SITE_BASE:-http://localhost:3000}"

# 1) RSSHub 的 GitHub Trending 源默认不携带每条目的 pubDate，幂等回填 discovered_at 作为上榜时间
docker compose exec -T db psql -U aihot -d aihot -q -c "
update articles set published_at = discovered_at where source_id like 'github%' and published_at is null;
update publications p set published_at = a.discovered_at, eligible = true
  from articles a where a.id = p.article_id and p.source_id like 'github%'
  and (p.published_at is null or p.eligible = false);" >> "$LOG" 2>&1

# 2) 可选：公网/内网面板隧道自愈（仅在显式配置 PANEL_PUBLIC_HEALTHCHECK_URL 与 PANEL_TUNNEL_SERVICE 时触发）
HEALTH_URL="$(env_val PANEL_PUBLIC_HEALTHCHECK_URL)"
TUNNEL_SVC="$(env_val PANEL_TUNNEL_SERVICE)"
if [ -n "$HEALTH_URL" ] && [ -n "$TUNNEL_SVC" ]; then
  if ! curl -sS -m 20 -o /dev/null -w '%{http_code}' "$HEALTH_URL" 2>/dev/null | grep -q 200; then
    echo "$(ts) 面板健康检查未返回 200 ($HEALTH_URL)，尝试重启 $TUNNEL_SVC" >> "$LOG"
    sudo systemctl restart "$TUNNEL_SVC" >> "$LOG" 2>&1 || true
  fi
fi

# 3) 探测本地 GPU 推理吞吐（需在 90 秒内完整返回 finish_reason=stop，防止 GPU 满载时盲目重排导致二次超时）
RAW_LLM_URL="$(env_val LOCAL_LLM_PROBE_URL)"
if [ -z "$RAW_LLM_URL" ]; then
  RAW_LLM_URL="$(env_val LLM_BASE_URL)"
  RAW_LLM_URL="${RAW_LLM_URL//host.docker.internal/127.0.0.1}"
fi
RAW_LLM_URL="${RAW_LLM_URL%/}"
LLM_MODEL_NAME="$(env_val LLM_MODEL)"
LLM_API_TOKEN="$(env_val LLM_API_KEY)"

if [ -z "$RAW_LLM_URL" ] || [ -z "$LLM_MODEL_NAME" ]; then
  exit 0
fi

if ! curl -sS -m 90 "${RAW_LLM_URL}/chat/completions" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer ${LLM_API_TOKEN:-ollama}" \
    -d "{\"model\":\"${LLM_MODEL_NAME}\",\"messages\":[{\"role\":\"user\",\"content\":\"从1数到25,用逗号分隔,数完就停\"}],\"max_tokens\":260,\"think\":false,\"chat_template_kwargs\":{\"enable_thinking\":false}}" 2>/dev/null \
    | grep -q '"finish_reason":"stop"'; then
  echo "$(ts) 模型端点暂不可用或 GPU 高负载忙 ($RAW_LLM_URL)，跳过重排队" >> "$LOG"
  exit 0
fi

# 4) 检查是否存在因 GPU 忙而暂存的 failed 文章，若有则自动通过管理接口重新入队
FAILED=$(docker compose exec -T db psql -U aihot -d aihot -t -A -c "select count(*) from articles where processing_state='failed'" 2>/dev/null | tr -d '[:space:]')
echo "$(ts) 模型端点就绪 ($LLM_MODEL_NAME), failed=${FAILED:-0}" >> "$LOG"
[ "${FAILED:-0}" = "0" ] && exit 0

PW="$(env_val ADMIN_PASSWORD)"
COOKIE_JAR="/tmp/myhot-recover-cookies.$$"
trap 'rm -f "$COOKIE_JAR"' EXIT

curl -sS -m 15 -c "$COOKIE_JAR" -o /dev/null -X POST "http://127.0.0.1:3000/api/auth/password" \
  --data-urlencode "password=$PW" --data-urlencode "return=/admin"
CSRF=$(curl -sS -m 10 -b "$COOKIE_JAR" "http://127.0.0.1:3000/api/admin/me" | python3 -c "import json,sys;print(json.load(sys.stdin)['csrf'])" 2>/dev/null || true)
[ -z "$CSRF" ] && { echo "$(ts) 管理后台鉴权失败，请检查 .env 中的 ADMIN_PASSWORD" >> "$LOG"; exit 1; }

RESULT=$(curl -sS -m 60 -b "$COOKIE_JAR" -H "x-csrf-token: $CSRF" -X POST \
  "http://127.0.0.1:3000/api/admin/processing/requeue" -H 'Content-Type: application/json' \
  -d '{"group":null,"reason":"auto: local GPU model available again"}')
echo "$(ts) 已重排队积压条目: $RESULT" >> "$LOG"

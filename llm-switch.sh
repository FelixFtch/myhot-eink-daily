#!/usr/bin/env bash
# 一键切换推理后端：
#   ./llm-switch.sh local   -> 切到本地 GPU（默认 Ollama 标准端口 http://host.docker.internal:11434/v1）
#   ./llm-switch.sh cloud   -> 切到云端 OpenAI 兼容 API（读取 ~/.config/myhot/cloud-llm.json 或环境变量）
set -euo pipefail
cd "$(dirname "$0")"

MODE="${1:-}"
if [ "$MODE" != "local" ] && [ "$MODE" != "cloud" ]; then
  echo "用法: $0 local | cloud"
  echo "  local 可选环境变量: LOCAL_LLM_BASE_URL (默认 http://host.docker.internal:11434/v1), LOCAL_LLM_MODEL (默认 qwen2.5:32b)"
  echo "  cloud 读取配置路径: \${CLOUD_LLM_CONFIG:-~/.config/myhot/cloud-llm.json} (包含 base_url, api_key, model, translate_model)"
  exit 1
fi

python3 - "$MODE" <<'PY'
import json, os, pathlib, re, sys

mode = sys.argv[1]
env_path = pathlib.Path(".env")
if not env_path.exists():
    sys.exit("错误: 未找到 .env，请先运行 node scripts/init-env.ts --local-gpu")

text = env_path.read_text("utf-8")

def set_kv(src: str, key: str, val: str) -> str:
    line = f"{key}={val}"
    if re.search(rf"^{re.escape(key)}=", src, flags=re.M):
        return re.sub(rf"^{re.escape(key)}=.*$", lambda _: line, src, flags=re.M)
    return src.rstrip("\n") + "\n" + line + "\n"

if mode == "local":
    base_url = os.environ.get("LOCAL_LLM_BASE_URL", "http://host.docker.internal:11434/v1").rstrip("/")
    model = os.environ.get("LOCAL_LLM_MODEL", "qwen2.5:32b")
    api_key = os.environ.get("LOCAL_LLM_API_KEY", "ollama")
    extra = os.environ.get("LOCAL_LLM_EXTRA_JSON", '{"think":false,"chat_template_kwargs":{"enable_thinking":false}}')
    text = set_kv(text, "LLM_BASE_URL", base_url)
    text = set_kv(text, "LLM_API_KEY", api_key)
    text = set_kv(text, "LLM_MODEL", model)
    text = set_kv(text, "LLM_EXTRA_JSON", extra)
    text = set_kv(text, "TRANSLATE_MODEL", "default")
    print(f"→ 已切换至本地 GPU 模型: {model} ({base_url})")
else:
    cfg_file = pathlib.Path(os.environ.get("CLOUD_LLM_CONFIG", "~/.config/myhot/cloud-llm.json")).expanduser()
    cfg = json.loads(cfg_file.read_text("utf-8")) if cfg_file.exists() else {}
    base_url = (os.environ.get("CLOUD_LLM_BASE_URL") or cfg.get("base_url") or "").rstrip("/")
    api_key = os.environ.get("CLOUD_LLM_API_KEY") or cfg.get("api_key") or ""
    model = os.environ.get("CLOUD_LLM_MODEL") or cfg.get("model") or "qwen3.8-flash"
    translate = os.environ.get("CLOUD_TRANSLATE_MODEL") or cfg.get("translate_model") or "default"
    extra = json.dumps(cfg.get("extra", {"enable_thinking": False}), ensure_ascii=False)
    if not base_url or not api_key:
        sys.exit(f"错误: 请在 {cfg_file} 中配置 base_url 与 api_key，或传入 CLOUD_LLM_BASE_URL / CLOUD_LLM_API_KEY")
    text = set_kv(text, "LLM_BASE_URL", base_url)
    text = set_kv(text, "LLM_API_KEY", api_key)
    text = set_kv(text, "LLM_MODEL", model)
    text = set_kv(text, "LLM_EXTRA_JSON", extra)
    text = set_kv(text, "TRANSLATE_MODEL", translate)
    print(f"→ 已切换至云端 API 模型: {model} ({base_url})")

env_path.write_text(text, "utf-8")
PY

docker compose up -d api worker setup 2>&1 | tail -3
echo "✓ 已生效。查看最近 10 分钟模型调用回执："
echo "  docker compose exec -T db psql -U aihot -d aihot -c \"select model,status,count(*) from receipts where created_at>now()-interval '10 min' group by 1,2\""

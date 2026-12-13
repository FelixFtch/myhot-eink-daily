// Creates .env from .env.example with fresh random secrets and an admin password, and prints the password once.
// Usage:
//   node scripts/init-env.ts --local-gpu [--base-url http://host.docker.internal:11434/v1] [--model qwen2.5:32b]
//   node scripts/init-env.ts --llm-key <your-cloud-api-key>
import { randomBytes } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";

if (existsSync(".env")) {
  console.error(".env 已经存在，没有覆盖。要重新生成，先把它改名或删掉。");
  process.exit(1);
}

const argValue = (flag: string): string | null => {
  const idx = process.argv.indexOf(flag);
  return idx > 0 && process.argv[idx + 1] ? process.argv[idx + 1]! : null;
};

const localGpu = process.argv.includes("--local-gpu");
const baseUrl = argValue("--base-url") ?? (localGpu ? "http://host.docker.internal:11434/v1" : null);
const model = argValue("--model") ?? (localGpu ? "qwen2.5:32b" : null);
const llmKey = argValue("--llm-key") ?? (localGpu ? "ollama" : "");
const password = randomBytes(12).toString("base64url");

let text = readFileSync(".env.example", "utf8")
  .replace(/^ADMIN_PASSWORD=$/m, `ADMIN_PASSWORD=${password}`)
  .replace(/^SESSION_SECRET=$/m, `SESSION_SECRET=${randomBytes(32).toString("hex")}`)
  .replace(/^IMG_PROXY_SIGN_SECRET=$/m, `IMG_PROXY_SIGN_SECRET=${randomBytes(32).toString("hex")}`)
  .replace(/^POSTGRES_PASSWORD=$/m, `POSTGRES_PASSWORD=${randomBytes(18).toString("hex")}`)
  .replace(/^LLM_API_KEY=.*$/m, `LLM_API_KEY=${llmKey}`);

if (baseUrl) text = text.replace(/^LLM_BASE_URL=.*$/m, `LLM_BASE_URL=${baseUrl}`);
if (model) text = text.replace(/^LLM_MODEL=.*$/m, `LLM_MODEL=${model}`);
if (localGpu) {
  text = text.replace(
    /^LLM_EXTRA_JSON=.*$/m,
    'LLM_EXTRA_JSON={"think":false,"chat_template_kwargs":{"enable_thinking":false}}',
  );
}

writeFileSync(".env", text, { mode: 0o600 });
console.log("已生成 .env。");
console.log(`管理员密码：${password}（也写在 .env 的 ADMIN_PASSWORD 里）`);
if (localGpu) {
  console.log(`已配置本地 GPU 推理模式：LLM_BASE_URL=${baseUrl} · LLM_MODEL=${model}`);
} else if (!llmKey) {
  console.log("还差一步：在 .env 里确认 LLM_BASE_URL / LLM_MODEL / LLM_API_KEY（本地 Ollama 可填 LLM_API_KEY=ollama）。");
}

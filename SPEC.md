# SPEC.md — MyHOT E-Ink Daily Architecture & Milestone Specification

Present-tense specification for **MyHOT E-Ink Daily**, an MIT-licensed derivative of [`KKKKhazix/AIHOT`](https://github.com/KKKKhazix/AIHOT) extending the multi-source editorial engine with **local GPU summarization (RTX 4090 / Ollama / vLLM)**, **self-hosted GitHub Trending ingestion**, and a **1-bit `800×480` E-Paper newspaper renderer**.

---

## 1. System Scope & Boundaries

1. **Upstream Editorial Core (`apps/`, `packages/`, `industry/`, `site/`, `database/`)**:
   - Preserves full compatibility with upstream standard ports (`:3000` Web/SSR/MCP/API gateway, `:3001` internal API, `:5432` internal PostgreSQL 17) and public endpoints (`/api/v1/*`, `/openapi-v1.json`, `/llms.txt`, `/rss/*`, `/mcp`, `/admin`).
   - Uses neutral template branding (`MyHOT` / `MyHOT DAILY`) in accordance with [`NOTICE`](NOTICE).
2. **Local GPU Compute & Self-Healing Layer (`scripts/init-env.ts`, `llm-switch.sh`, `recover-local.sh`)**:
   - Targets standard OpenAI-compatible local inference servers (`http://host.docker.internal:11434/v1` for Ollama or `:8000/v1` for vLLM).
   - Bounds worker queue pressure on single-GPU hosts via `LLM_ANALYZE_CONCURRENCY` (default `2`) and `LLM_TIMEOUT_MS` (default `600000`).
   - Automatically probes local GPU completion throughput (`finish_reason="stop"`) and requeues transient `failed` articles when shared GPU workloads finish.
3. **GitHub Trending Zone & Hash Normalization (`docker-compose.override.yml`, `materials.ts`, `topics.ts`)**:
   - Runs an internal `rsshub:1200` service bound strictly to `127.0.0.1:${RSSHUB_PORT:-1200}` on the host and allowlisted via `PRIVATE_FEED_HOSTS=rsshub`.
   - Strips volatile trailing `Stars: X Forks: Y` counters prior to `contentHash` computation so trending repositories are not repeatedly re-scored on every poll.
   - Supports source-backed zone topics (`sources: [...]` in `industry/topics.json`) alongside curated tag-based topics.
4. **1-Bit `800×480` E-Paper Panel Renderer (`reterminal-gen.py`, `panels.Caddyfile`)**:
   - Dynamically subsets `DM Serif Display`, `Space Mono`, and `Noto Serif SC` (`SIL OFL 1.1`) into inline base64 `woff2` `@font-face` blocks per page.
   - Rasterizes HTML layouts via headless Chromium and thresholds pixels via Pillow into crisp `1-bit` monochrome `800×480` PNGs (`p1..p4.png`, `proj-1..5.png`) plus companion RSS XML feeds.
   - Serves extensionless routes (`/p1..4`, `/proj-1..5`) via `panels` Caddy (`127.0.0.1:${PANELS_PORT:-8791}`) to prevent stale static `.png` edge caching on e-paper cloud importers.

---

## 2. OPSEC & Configuration Contract

- Zero hardcoded private LAN/VPN/Tailscale IP addresses, personal domains, email addresses, custom SSH tunnel ports, or plaintext API keys in tracked files or Git history.
- All deployment-specific secrets and endpoints reside exclusively in gitignored `.env` or `~/.config/myhot/cloud-llm.json`.

---

## 3. Milestones & Verification Checklist

- [x] Preserve upstream `KKKKhazix/AIHOT` MIT license, copyright notice, brand disclaimer, and standard Web/API/MCP port contracts (`:3000` / `:3001` / `:5432`).
- [x] Normalize GitHub Trending live `Stars/Forks` counters before content hashing and expose `/topics/github` source-zone routing.
- [x] Parameterize local GPU concurrency, timeouts, `.env` initialization (`--local-gpu`), backend switching (`llm-switch.sh`), and shared-GPU backlog self-healing (`recover-local.sh`).
- [x] Deliver offline-testable `800×480` 1-bit E-Ink newspaper renderer (`reterminal-gen.py --demo`) with dynamic WOFF2 font subsetting, QR codes, and extensionless Caddy static serving (`:8791`).
- [x] Pass full TypeScript `npm run typecheck`, standalone test suite (`npm run test:standalone`), and automated zero-leak OPSEC repository verification (`python3 scripts/verify_clean_repo.py`).

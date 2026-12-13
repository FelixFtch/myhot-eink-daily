# MyHOT E-Ink Daily — 本地 GPU 驱动的技术日报引擎与 1-Bit 电子墨水屏看板

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-176b75?style=flat-square" alt="MIT License"></a>
  <a href="https://github.com/KKKKhazix/AIHOT"><img src="https://img.shields.io/badge/Upstream-KKKKhazix%2FAIHOT-202a30?style=flat-square" alt="Upstream AIHOT"></a>
  <img src="https://img.shields.io/badge/Local_LLM-RTX_4090_%2F_Ollama_%2F_vLLM-176b75?style=flat-square" alt="Local GPU LLM">
  <img src="https://img.shields.io/badge/E--Paper-800%C3%97480_1--bit_PNG-202a30?style=flat-square" alt="800x480 1-bit E-Paper">
  <img src="https://img.shields.io/badge/Node.js-24-176b75?style=flat-square&logo=nodedotjs&logoColor=white" alt="Node.js 24">
  <img src="https://img.shields.io/badge/PostgreSQL-17-176b75?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL 17">
</p>

<p align="center">
  <b>自己抓信源、用本地显卡（如 RTX 4090）做双盲打分与摘要聚簇、自动排版推送到桌面电子墨水屏的开源日报系统。</b><br>
  零云端 Token 账单 · 纸媒级 800×480 纯黑白衬线排版 · Web / RSS / OpenAPI / MCP 全接口保留
</p>

---

## 二次开源与上游致谢（Upstream Attribution）

本项目是基于 **[数字生命卡兹克（@KKKKhazix）](https://github.com/KKKKhazix)** 开源的行业热点与日报引擎 **[`KKKKhazix/AIHOT`](https://github.com/KKKKhazix/AIHOT)**（MIT License）进行的二次开发与本地算力/硬件衍生版：

- **上游核心引擎归属**：六类信源采集框架、两轮独立盲评打分、双周事件聚簇与热度衰减算法、日/周/月报自动成刊、Web SSR 前端、管理后台、RSS / OpenAPI v1 / `llms.txt` / MCP 接口及行业提示词架构，均源自 [`KKKKhazix/AIHOT`](https://github.com/KKKKhazix/AIHOT)（保留原 MIT 版权声明，见 [`LICENSE`](LICENSE) 与 [`NOTICE`](NOTICE)）。
- **品牌合规声明**：遵照上游 [`NOTICE`](NOTICE) 约定，`"AIHOT"` 名称与原站 Logo 不在 MIT 授权范围内；本衍生仓库统一使用上游示范模板的中性名称 **`MyHOT` / `MyHOT DAILY`**，部署你自己的站点时也请更换为你自己的品牌名与图标（修改 [`site/site.ts`](site/site.ts) 与 [`site/brand/`](site/brand/)）。

### 本衍生版新增的核心能力

| 模块 | 新增工程改进 | 对应文件 |
|---|---|---|
| **1. 1-Bit 电子墨水屏报纸排版引擎** | 面向 `800×480` 单色墨水屏（Seeed **reTerminal E1001**、**TRMNL**、微雪 7.5" ePaper 等），用 `fonttools` 按当期实际字符动态子集化内嵌 `DM Serif Display` + `Space Mono` + `思源宋体`（`woff2`），经无头 Chromium 光栅化与 Pillow 纯二值阈值化生成 **5–10 KB** 的零噪点 1-bit PNG（含三榜 Top 5、全站最新动态与带仓库二维码的单项目焦点大版面） | [`reterminal-gen.py`](reterminal-gen.py)、[`panels.Caddyfile`](panels.Caddyfile)、[`assets/fonts/`](assets/fonts/) |
| **2. 本地 GPU（RTX 4090）推理适配与自愈队列** | 针对单卡工作站本地部署（Ollama `:11434` / vLLM `:8000`）增加并发度与排队超时可配置化（`LLM_ANALYZE_CONCURRENCY`、`LLM_TIMEOUT_MS`），提供本地/云端一键热切换脚本，以及当显卡被训练/仿真占满后自动探测空闲吞吐并重排积压文章的自愈守护 | [`scripts/init-env.ts`](scripts/init-env.ts)、[`llm-switch.sh`](llm-switch.sh)、[`recover-local.sh`](recover-local.sh)、[`deploy/systemd/`](deploy/systemd/) |
| **3. 内置自托管 RSSHub 与 GitHub 开源榜专区** | Docker Compose 内网集成 `diygod/rsshub`（`PRIVATE_FEED_HOSTS=rsshub`），自动采集 GitHub Trending 日榜/周榜/Python 榜；支持按信源直出主题专区（`/topics/github`），并在计算内容哈希前**自动剥离动态波动的 `Stars / Forks` 计数后缀**，消除热门仓库每天 20+ 次冗余大模型重评 | [`docker-compose.override.yml`](docker-compose.override.yml)、[`packages/backend/src/content/materials.ts`](packages/backend/src/content/materials.ts)、[`packages/backend/src/publication/topics.ts`](packages/backend/src/publication/topics.ts) |

---

## 墨水屏实机渲染效果（`800×480` · 纯 1-Bit 二值 PNG）

<p align="center">
  <img src="docs/assets/eink-panel-trending.png" alt="800x480 1-bit GitHub 日榜 Top 5 墨水屏面板" width="49%">
  <img src="docs/assets/eink-panel-project.png" alt="800x480 1-bit 单项目焦点与二维码墨水屏面板" width="49%">
</p>

<p align="center">
  <sub>左：<code>p1.png</code>（GitHub 日榜 Top 5 概览页，约 9 KB） · 右：<code>proj-1.png</code>（单项目深度卡片，含本地大模型综合评分条与扫码直达二维码，约 5.5 KB）</sub>
</p>

---

## 系统全链路原理：本地怎么抓取？本地算力怎么总结？

整套系统完全运行在你的本地局域网或单台带显卡的工作站上，**读者打开网页或墨水屏拉取面板时绝对不会触发大模型调用**，所有抓取与推理均由后台 `worker` 异步流水线完成：

```mermaid
flowchart LR
  subgraph Ingest["1. 本地多源抓取层"]
    EXT["公开 RSS / 网页列表 / JSON 接口"]
    GH["GitHub Trending<br/>(内置容器 rsshub:1200)"]
    PUSH["自定义脚本推送<br/>POST /api/ingest/items"]
  end

  subgraph Core["2. PostgreSQL + Worker 六步精选引擎"]
    DEDUP["① URL 规范化与哈希判重<br/>(剥离动态 Star/Fork 抖动)"]
    SCORE["② 预筛 + 双盲独立打分<br/>(按 T1 / T1.5 / T2 分级卡门槛)"]
    WRITE["③ 事实抽取 + 答案先行中文摘要<br/>(防幻觉校验 + 外文翻译)"]
    CLUSTER["④ 14 天窗口事件聚簇 + 48h 热度衰减<br/>(每独立信源只计一票)"]
    EDITION["⑤ 定时汇编日报 / 周报 / 月报"]
  end

  subgraph GPU["3. 本地算力节点 (如 RTX 4090 24GB)"]
    LLM["Ollama (:11434/v1) 或 vLLM (:8000/v1)<br/>Qwen2.5-32B / Qwen3-32B 量化模型"]
    HEAL["recover-local.sh 自愈探针<br/>(GPU 空闲后自动重排积压队列)"]
  end

  subgraph Output["4. 多端发布出口"]
    WEB["Web 站点 + /admin 后台 (:3000)<br/>RSS · OpenAPI v1 · llms.txt · MCP"]
    GEN["reterminal-gen.py<br/>动态 WOFF2 子集 + 1-bit 阈值化"]
    CADDY["panels 静态服务 (127.0.0.1:8791)<br/>无后缀路径 /p1..4 /proj-1..5 防缓存"]
    EINK["7.5 寸 800×480 电子墨水屏<br/>(reTerminal E1001 / TRMNL)"]
  end

  EXT --> DEDUP
  GH --> DEDUP
  PUSH --> DEDUP
  DEDUP --> SCORE --> WRITE --> CLUSTER --> EDITION
  SCORE <--> LLM
  WRITE <--> LLM
  CLUSTER <--> LLM
  EDITION <--> LLM
  HEAL -. "探测推理吞吐 & 重排 failed" .-> Core
  HEAL -. "测试 finish_reason=stop" .-> LLM
  Core --> WEB
  Core --> GEN --> CADDY --> EINK
```

### 一、本地抓取机制（Local Multi-Source Crawling）

1. **六类原生采集器 + 自托管 `RSSHub`**：
   - `worker` 按信源产出频率自适应调整轮询间隔（最快 15 分钟，安静源自动退避），支持标准 **RSS/Atom**、**网页列表（CSS 选择器抽取）**、**JSON API**、**外部脚本 Webhook 推送（`POST /api/ingest/items`）**，以及可选的 X / 微信公众号采集器（详见 [`docs/sources.md`](docs/sources.md)）。
   - 针对 GitHub Trending 等没有官方 RSS 的榜单，`docker-compose.override.yml` 在同一私有 Docker 网络中启动了 `rsshub:1200`，并在 `.env` 中通过 `PRIVATE_FEED_HOSTS=rsshub` 仅对该内部主机名做白名单放行（仍严格阻断 `169.254.0.0/16` 等云元数据与任意内网跳转 SSRF）。
2. **动态计数器哈希归一化（防止本地显卡无效空转）**：
   - RSSHub 的 GitHub Trending 描述末尾会附带实时变化的 `Stars: 58,420 Forks: 9,130`。若直接对原文算哈希，热门项目每次轮询都会被误判为“正文修订”，导致同一项目一天触发二十余次大模型重评。
   - [`packages/backend/src/content/materials.ts`](packages/backend/src/content/materials.ts) 在入库哈希前自动剥离尾部的实时 Star/Fork 统计串（星标数改由 `reterminal-gen.py` 渲染面板时直接从实时流读取），确保**每个项目只在首次上榜或实质简介变更时消耗一次本地算力**。

### 二、本地 GPU 算力归约与总结机制（Local GPU Summarization）

所有大模型调用都通过标准 **OpenAI 兼容接口（`/v1/chat/completions`）** 发出，提示词全文公开在 [`industry/prompts/`](industry/prompts/)，随时可按你关注的领域定制：

1. **第一步 · 相关性预筛（`prefilter`）**：快速剔除招聘广告、纯链接转发、营销软文与非目标领域噪声。
2. **第二步 · 双盲独立打分（`selection-score.md`）**：对通过预筛的文章，**用同一套五维评分标准独立调用两次大模型**取均值，并按信源等级（`T1` 官方一手、`T1.5` 准官方、`T2` 媒体与个人）卡不同入选门槛，大幅压低小参数/量化模型单次采样的偶然抖动。
3. **第三步 · 事实抽取与“答案先行”中文摘要写作**：先结构化抽取分类、实体标签与核心事实（校验模型不得把原文未提及的公司硬塞进标题），再生成**一句讲清结论的中文标题、答案先行摘要与推荐理由**。
4. **第四步 · 跨信源事件聚簇与热度计算**：在最近 14 天候选池中用向量（或无向量服务时的词面重合度）召回相似报道，交由模型判定属于“同一事件合并”“后续进展挂接”还是“独立新事件”。热度按**独立事件**而非单篇文章计分（48 小时窗口、24 小时半衰期、同一媒体连发十篇也只计一票）。
5. **第五步 · 定时自动成刊**：默认每天 `08:00` 汇编日报（已报过的旧事件只有在出现新进展时才跟进，不浪费算力），每周一 `10:00` 与每月 1 日 `10:30` 从日报自动归约周报和月报（模型只写总述与栏目导语）。
6. **第六步 · 共享工作站显卡自愈（`recover-local.sh`）**：如果你用来跑推理的 **RTX 4090** 白天还要跑深度学习训练、仿真或游戏，推理超时产生的 `failed` 条目不会丢失；`recover-local.sh` 每 30 分钟测试一次本地端点能否在 90 秒内完整输出 `finish_reason="stop"`，一旦显卡恢复空闲便自动调用后台 `/api/admin/processing/requeue` 将积压文章平滑消化完毕。

---

## 本地算力硬件配置建议（以 RTX 4090 为参考基准）

本系统对云端 API **零强依赖**。只要你有一台能运行 **Ollama**、**vLLM**、**SGLang** 或 **LM Studio** 的算力设备（既可以是与 Docker 同机的 Linux / Windows WSL2 工作站，也可以是局域网内另一台有显卡的主机 + 树莓派/迷你主机常驻跑 Web 与墨水屏渲染），即可 24 小时免账单运行：

| 算力档位 | 代表硬件 | 推荐本地开源模型（量化精度） | 显存占用 | 并发建议 (`LLM_ANALYZE_CONCURRENCY`) | 实际体验说明 |
|---|---|---|---|:-:|---|
| **主力推荐档** | **NVIDIA RTX 4090 (24 GB)** / RTX 3090 24GB / Apple Silicon 32GB+ 统一内存 | `Qwen2.5-32B-Instruct` 或 `Qwen3-32B` / `Qwen3-27B` (`Q4_K_M` / `Q3_K_M`, `16k` 上下文) | ~16–20 GB | `2`（Ollama）<br>`4`（vLLM） | **最佳甜点档**：双盲打分稳定性、长文事实抽取与中文科技编辑文风接近云端旗舰模型；日均数百至上千条信源轻松实时消化 |
| **主流甜点档** | RTX 4070 Ti / 4080 (12–16 GB) / Mac mini 24GB | `Qwen2.5-14B-Instruct` 或 `Qwen3-14B` (`Q4_K_M`, `16k` 上下文) | ~9.5–11 GB | `2` | JSON 结构化输出稳定，适合 20–50 个精选信源规模的个人日报站 |
| **轻量入门档** | 8 GB 独显 / MacBook 16GB | `Qwen2.5-7B-Instruct` 或 `Qwen3-8B` (`Q4_K_M`) | ~5.5–6.5 GB | `1–2` | 建议关闭推理模型的长思考链（`{"think":false}`），速度极快，适合轻量订阅汇总 |

> **混合推理提示**：若使用带思考模式（Thinking / Reasoning）的本地模型，建议在 `.env` 中保持 `LLM_EXTRA_JSON={"think":false,"chat_template_kwargs":{"enable_thinking":false}}`，把显卡算力集中在高确定性的 JSON 打分与摘要写作上；若希望保留思考链，请同时设置 `LLM_REASONING_TOKENS=4000` 防止输出被截断。

---

## 5 分钟快速部署指南

### 1. 准备本地大模型服务（以 RTX 4090 运行 Ollama 为例）

- **单机部署（Docker 与显卡在同一台机器）**：
  ```bash
  ollama pull qwen2.5:32b
  # 若 Docker 运行在 Linux 宿主机，请确保 Ollama 监听宿主机网桥（默认 127.0.0.1 仅本机进程可达，设 OLLAMA_HOST=0.0.0.0:11434 并用防火墙限制仅内网/docker0 访问）
  ```
- **局域网分离部署（如树莓派 / NUC 24h 常驻跑 Docker，局域网另一台 RTX 4090 工作站提供算力）**：
  在 RTX 4090 主机启动 Ollama（`:11434`）或 vLLM（`:8000`），记下其局域网地址 `http://<YOUR_4090_LAN_IP>:11434/v1`（仅在局域网防火墙放行，请勿裸露至公网）。

### 2. 初始化配置并启动全套容器

需要 **Docker Compose** 与 **Node.js >= 24.22**（仅在首次生成 `.env` 或本地开发时用到）：

```bash
git clone https://github.com/FelixFtch/myhot-eink-daily.git
cd myhot-eink-daily

# 情况 A：本机 GPU（默认指向 http://host.docker.internal:11434/v1 与 qwen2.5:32b）
node scripts/init-env.ts --local-gpu

# 情况 B：局域网独立 RTX 4090 算力机（替换为你自己的局域网地址与模型名）
# node scripts/init-env.ts --local-gpu --base-url http://<YOUR_4090_LAN_IP>:11434/v1 --model qwen2.5:32b

# （可选）在 .env 中填入只读 GITHUB_ACCESS_TOKEN 以提升 RSSHub 抓取 GitHub Trending 的限流配额

# 一键构建并启动 PostgreSQL 17 + API + Worker + Web + RSSHub + E-Ink Panels Caddy
docker compose up -d --build
```

启动后打开 **<http://localhost:3000>** 即可访问完整 Web 日报站；打开 **`http://localhost:3000/admin`** 使用终端打印出的随机 `ADMIN_PASSWORD` 登录管理后台查看采集进度、模型耗时回执与评分诊断。

### 3. 生成并预览 `800×480` 1-Bit 电子墨水屏面板

宿主机安装渲染所需的 4 个轻量 Python 依赖及无头 Chromium / Chrome：

```bash
pip install -r requirements-eink.txt

# 无需数据库即可先跑一次离线 Demo 自测，立即查看 1-bit 渲染成图：
python3 reterminal-gen.py --demo --out /tmp/eink-demo

# 生产模式：从正在运行的 Docker PostgreSQL 与本地 RSSHub 生成最新面板至 ./reterminal-panels/
python3 reterminal-gen.py
```

生成的面板立即由 `panels` 容器在 **`http://127.0.0.1:8791`** 提供服务：

| 无后缀防缓存地址（推荐填进墨水屏固件） | 对应文件 | 版面内容（`800×480` · 1-Bit 纯黑白 PNG） |
|---|---|---|
| `http://<HOST_OR_DOMAIN>:8791/p1` | `p1.png` / `p1.xml` | **GitHub 日榜 Top 5**（全语言实时名次 + 本地大模型中文一句话摘要） |
| `http://<HOST_OR_DOMAIN>:8791/p2` | `p2.png` / `p2.xml` | **GitHub Python 日榜 Top 5** |
| `http://<HOST_OR_DOMAIN>:8791/p3` | `p3.png` / `p3.xml` | **GitHub 周榜 Top 5** |
| `http://<HOST_OR_DOMAIN>:8791/p4` | `p4.png` / `p4.xml` | **全站最新行业精选 Top 5**（跨所有非 GitHub 信源） |
| `http://<HOST_OR_DOMAIN>:8791/proj-1` ～ `/proj-5` | `proj-1..5.png` | **单项目深度焦点大版面**（含大号等宽仓库名、中文副标、5 行摘要、12 格综合评分条与扫码直达二维码） |

> **如何接入物理墨水屏？**
> - **Seeed Studio reTerminal E1001（SenseCraft / URL 导入）**：将面板服务通过你的局域网网关或 HTTPS 反向代理暴露后，在图片 URL 轮播列表中填入无后缀地址（如 `.../p1`、`.../p4`、`.../proj-1`）。[`panels.Caddyfile`](panels.Caddyfile) 会将无后缀路径内部重写至 `.png` 并附带 `Cache-Control: public, max-age=120`，彻底规避 CDN 对 `.png` 静态后缀的强边缘缓存。
> - **定时自动刷新与 GPU 自愈**：将 [`deploy/systemd/`](deploy/systemd/) 下的 `reterminal-gen.{service,timer}` 与 `myhot-recover.{service,timer}` 放入 `~/.config/systemd/user/`（或 `/etc/systemd/system/`）启用即可实现每 30 分钟自动更新面板与队列自愈。

---

## 端口与公开接口契约表（与上游 `AIHOT` 100% 兼容）

为确保上游生态工具、RSS 阅读器与 MCP 智能体零修改直接接入，**上游原有的全部标准端口与 API 路由均完整保留**，所有机器相关的地址统一收敛在 `.env`（绝不写死在代码内）：

| 端口 / 路径 | 默认绑定范围 | 来源归属 | 作用说明 |
|---|---|---|---|
| **`:3000`** (`PORT` / `WEB_PORT`) | `0.0.0.0:3000`（生产反代下可设 `127.0.0.1:3000`） | **上游标准保留** | Web SSR 主站、`/admin` 管理后台、`/rss/*` 订阅流、`/api/v1/*` 公开只读接口、`/openapi-v1.json`、`/llms.txt` 及 `/mcp` 智能体接口 |
| **`:3001`** (`API_PORT`) | Docker 内部网络 `http://api:3001` | **上游标准保留** | 后端业务与采集管理 API（仅对 `web` 容器内部可见，不暴露宿主机端口） |
| **`:5432`** | Docker 内部网络 `db:5432` | **上游标准保留** | `PostgreSQL 17` 数据库（不暴露宿主机端口；每日备份可调用 `./backup-db.sh`） |
| **`:11434`** / **`:8000`** | `.env` 中的 `LLM_BASE_URL` | **开源推理标准端口** | 本地算力 OpenAI 兼容端点（Ollama 标准默认 `:11434/v1`，vLLM 标准默认 `:8000/v1`） |
| **`:1200`** (`RSSHUB_PORT`) | `127.0.0.1:1200`（仅本机环回 + 容器内网） | **扩展组件默认端口** | 内置自建 `RSSHub` 服务，供 `worker` 采集 GitHub Trending 与宿主机 `reterminal-gen.py` 对齐实时排名 |
| **`:8791`** (`PANELS_PORT`) | `127.0.0.1:8791`（仅本机环回） | **墨水屏扩展默认端口** | `panels` Caddy 静态图片服务，对外提供 `/p1..4` 与 `/proj-1..5` 墨水屏 1-bit PNG 面板 |

---

## 把它改成你自己的行业与校验测试

行业分类、信源列表、打分提示词与入选门槛与上游一样集中在 [`site/`](site/) 与 [`industry/`](industry/) 目录中，详细定制手册请查阅 [`docs/`](docs/)：

- [把它改成你的行业](docs/customize.md) · [六类信源配置](docs/sources.md) · [精选评分与 SelectBench 校准](docs/selection.md) · [本地与生产部署](docs/deploy.md) · [系统架构详解](docs/architecture.md) · [公开接口与 MCP](docs/api.md)

### 本地离线验证命令

```bash
# 1. 全仓 TypeScript 严格类型检查
npm run typecheck

# 2. 构建前端 SSR 产物并运行免数据库独立单测套件（含墨水屏离线渲染校验）
npm run build -w @aihot/web
npm run test:standalone

# 3. 开源发布前零敏感信息（OPSEC）与模块化行数门禁扫描
python3 scripts/verify_clean_repo.py
```

---

## 开源许可（License）

本项目遵循 **[MIT License](LICENSE)** 开源发布。请同时阅读并遵守 [`NOTICE`](NOTICE) 中的上游署名、第三方开源字体（SIL Open Font License 1.1）及上游原站商标使用约定。

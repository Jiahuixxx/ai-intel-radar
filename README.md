简体中文 | [English](#english)

# AI-Intel-Radar · AI 情报洞察看板

> **你的 AI 竞品情报雷达** —— 每天自动把「AI 产品/能力在各社区·平台·论文·GitHub 上的动向」抓回来、去重、LLM 深度摘要、跨帖洞察，落成一个能筛选搜索的看板 + 每日推送 + 每周周报。改一行 `config.TRACK` 切换追踪方向。

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-8A2BE2)
![Agent Skills](https://img.shields.io/badge/Agent%20Skills-spec-000000)
![Engine](https://img.shields.io/badge/LLM-claude--p%20%7C%20Anthropic%20API-ff6b4f)
![Stars](https://img.shields.io/github/stars/Jiahuixxx/ai-intel-radar?style=social)

**特点**：多源聚合 · 去重沉淀 · `claude -p` 深度摘要（免 API key）· 跨帖洞察 · 自包含离线看板 · 飞书/webhook 推送 + 周报 · 两个内置方向预设 · 免密源开箱即跑。

[产品预览](#产品预览) · [功能](#功能) · [为什么要一个雷达](#为什么要一个雷达) · [数据源](#数据源) · [架构](#架构) · [快速开始](#快速开始) · [接入 AI](#接入-ai摘要引擎) · [实测数据](#实测数据) · [运维](#运维规则)

---

## 产品预览

<p align="center">
  <img src="docs/preview-dashboard.jpeg" alt="AI Intel Radar 看板总览" width="720">
</p>

上图为 `ai-trading` 方向的真实运行实例（自包含单 html 看板）。从上到下：

- **每日洞察卡**：总体概述 + 聚类分析（每簇挂关联帖）+ 核心痛点 + 趋势/热点 + 对你目标的落地启示
- **分源统计**（1083 总帖 · X/Reddit/EliteTrader/QuantConnect/TradingView/arXiv/GitHub）+ **运行趋势小图**
- **来源 / 模块 / 热门标签 / 高频关键词** 筛选条 + 搜索框 + 排序（跨源综合热度 / 发帖时间…）
- **帖子卡片流**：①②③ 结构化摘要、可展开、跨源综合热度徽标、点标题跳原帖

浅/深色一键切换，纯静态离线可开、可直接托管到 Pages。

---

## 功能

| | 功能 | 说明 |
|---|---|---|
| 📡 | **多源抓取** | 编排器 + 适配器：Reddit · X · GitHub · arXiv · Hacker News · TradingView · QuantConnect · 小红书 · CSDN · (Discord) |
| 🧹 | **去重沉淀 + 联合清理** | `source:id` 命名空间去重、抓过的不重抓；旧帖按 热度 & 发帖时间 联合淘汰，库越攒越精 |
| 🧠 | **LLM 深度摘要** | 每帖 ①原帖要点 ②讨论共识/分歧 ③可操作结论 + 分类/关键词/标签；引擎可切 `claude -p`(免key) / Anthropic API |
| 🧭 | **跨帖每日洞察** | 不是逐条复述——聚类主题(挂关联帖) + 核心痛点 + 趋势 + 对你目标的落地启示 |
| 📊 | **可交互看板** | 自包含单 html：来源/方向/标签/关键词筛选、搜索、跨源综合热度排序、时间筛选、浅深色、运行趋势 |
| 📅 | **每日推送 + 每周周报** | 飞书交互卡片 / 通用 webhook（Slack/Discord/企业微信）；周报汇总一周洞察再合成 |
| 🌐 | **一键发布** | 看板推 GitHub Pages / GitLab Pages，手机可开 |
| 🎛️ | **配置驱动 + 预设** | 两个内置方向预设，切一行 `TRACK`；主题/源/查询/词表全在 `config.py` |
| ⏱️ | **可定时** | launchd / cron / systemd / Windows Task Scheduler，幂等增量跑 |

---

## 为什么要一个雷达

AI 赛道每天都有新产品、新论文、新开源项目、社区里新的吐槽和玩法。靠人天天刷 Reddit / X / arXiv / GitHub / 小红书，刷不完、记不住、更串不起"这周竞品到底在往哪走"。

这个 skill 的做法：**让流水线每天替你把一个方向的动向走一遍**——多源抓取、过滤僵尸/跑题/重复、用 Claude 逐条写深度摘要并打标、再跨帖合成出"今日聚类 / 痛点 / 趋势 / 对我们的启示"，落成一个能筛选搜索排序的看板，并按需推到飞书 + 每周一份周报。你花 3 分钟看看板，就掌握了一个赛道一天/一周的情报。

它**去重沉淀**：抓过、摘要成功的不再重复处理；旧帖按热度 & 发帖时间联合淘汰，是**每天增量跑、越攒越精**的长期情报管道。

### 两个内置方向（切 `config.TRACK` 一行）

| TRACK | 追什么 |
|---|---|
| **`ai-trading`** | AI 量化 / 智能交易 / Agentic trading / 量化工具 |
| **`ai-consumer`** | AI 助手 / AI 工具 / C 端 AI 功能 / AI 金融助手 / 金融 Agent |

每个预设都打包好了：主题措辞、内容分类、启用源、各源查询词、相关性词表、reddit 频道白名单。想加第三个方向（如「AI 编程助手」「AI 医疗」），照抄一个预设块改名即可（`config.py` 末尾有说明）。

---

## 数据源

按 TRACK 罗列各自启用的爬虫源（**免密核心**无需任何凭证；**AnySearch** 类需本机 AnySearch CLI，见 [接入说明](references/adapters.md#接入-anysearch-cliredditxtradingviewquantconnectxiaohongshucsdn)；**进阶**需自建 bot）：

**`ai-trading`（AI 量化）**

| 源 | 类型 | 抓取内容 |
|---|---|---|
| Hacker News | 免密 | AI trading / agentic trading / 量化工具 热帖 |
| arXiv | 免密 | q-fin.TR + RL/LLM/multi-agent 交易论文 |
| GitHub | 免密(token 可选) | ML/LLM trading、回测框架 高星仓库 |
| Reddit | AnySearch | r/algotrading·quant·mltraders… 的策略/Agent/踩坑 |
| X/Twitter | AnySearch | AI trading bot / agent / alpha 讨论 |
| TradingView · QuantConnect | AnySearch 站点搜索 | 策略脚本 / LEAN 回测 / ML 交易 |

**`ai-consumer`（C 端 AI）**

| 源 | 类型 | 抓取内容 |
|---|---|---|
| Hacker News · arXiv · GitHub | 免密 | AI 助手/copilot 产品、LLM agent 论文、AI app 仓库 |
| RSS | 免密 | 高质量 AI 博客（默认含 Simon Willison） |
| Reddit | AnySearch | r/artificial·machinelearning·LocalLLaMA·openai… |
| X/Twitter | AnySearch | AI assistant / copilot / financial agent 动态 |
| 小红书 · CSDN | AnySearch 站点搜索 | 中文 AI 助手/工具/金融 agent 实践 |

> Discord 作为**进阶源**预留（需自建 bot 并拉进服务器，见 `template/fetch_discord.py`）。

---

## 架构

「**编排器 + 适配器**」——抓取后各阶段源无关，靠记录里的 `source` 字段贯通。接新源只写一个 `fetch_<source>.py`（见 [`references/adapters.md`](references/adapters.md)）。

```
fetch.py (编排器,按 config.TRACK 的 sources)             data/
   ├─ fetch_hn / fetch_arxiv / fetch_github  ┐ 免密           raw/raw_<源>_<日期>.json  每源当日抓取
   ├─ fetch_reddit / fetch_x                 ├─ 统一记录 ─→   posts.jsonl               累积唯一真源(按id去重)
   ├─ fetch_web_search (tradingview/qc/       │  经 pipeline_   seen_ids.json             去重台账(仅摘要成功者)
   │                    xiaohongshu/csdn)     │  common 过滤    run_stats.jsonl           每次运行趋势
   └─ fetch_discord (进阶,需bot)             ┘  /去重/趋势     insights/…                每日洞察 + weekly/ 周报
        │
   summarize.py  → LLM 深度摘要+打标 (llm.py：claude -p 或 Anthropic API)
   prune.py      → 联合清理：之前沉淀过的(seen)不重抓；旧帖按 热度 & 发帖时间 淘汰；无热度源按发布日
   insights.py   → 跨帖合成 (概述 / 聚类挂关联帖 / 痛点 / 趋势 / 落地启示)
   render.py     → out/digest_<日期>.md + out/dashboard.html (自包含可交互看板)
   publish.py    → GitHub / GitLab Pages (可选)   push.py → webhook / 飞书卡片 (可选)
   weekly_report.py → 汇总一周洞察→合成→飞书/webhook 周报 (run_weekly.sh)
```

---

## 快速开始

### 1) 装成 skill —— 各 agent 的安装路径

克隆到你所用 agent 的 skills 目录即可（`SKILL.md` 用通用 [Agent Skills](https://agentskills.io) 规范；能否自动触发取决于该 agent 支持度，但**流水线本身与 agent 无关**，见下方"接入 AI"）：

| Agent | 全局 skills 目录 | 安装命令 |
|---|---|---|
| **Claude Code** | `~/.claude/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.claude/skills/ai-intel-radar` |
| **Codex** | `~/.agents/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.agents/skills/ai-intel-radar` |
| **Cursor** | `~/.cursor/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.cursor/skills/ai-intel-radar` |
| **Gemini CLI** | `~/.gemini/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.gemini/skills/ai-intel-radar` |
| **GitHub Copilot** | `~/.copilot/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.copilot/skills/ai-intel-radar` |
| **OpenCode** | `~/.config/opencode/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.config/opencode/skills/ai-intel-radar` |

> 项目级安装：把上面的全局路径换成项目内对应目录（如 `.claude/skills/`、`.cursor/skills/`、`.agents/skills/`）。

### 2) 跑起来

```bash
# 脚手架一个实例并选方向（ai-trading / ai-consumer）
bash ~/.claude/skills/ai-intel-radar/scripts/new_pipeline.sh ~/my-radar ai-trading

# 跑（免密源 HN+arXiv+GitHub 直接可跑，用本机 claude -p 做摘要）
cd ~/my-radar && bash run.sh
# 周报
bash run_weekly.sh
```

前置：Python 3.9+。免密源无需任何 key；`reddit/x/tradingview/quantconnect/xiaohongshu/csdn` 需 AnySearch CLI；`discord` 需自建 bot。

### 3) 同时追多个方向（并行实例）

一个实例对应一个 `TRACK`。想同时盯 AI 量化**和** C 端 AI，就克隆两份并行跑：

```bash
bash scripts/new_pipeline.sh ~/radar-trading  ai-trading
bash scripts/new_pipeline.sh ~/radar-consumer ai-consumer
# 各自 bash run.sh；数据/看板互不干扰，各配各的定时与推送目标
```

---

## 接入 AI（摘要引擎）

摘要/洞察/周报共用 `llm.py`，引擎由 `config.ENGINE` 一行切换 —— **不用 Claude Code 也能跑**：

| ENGINE | 何时用 | 需要 |
|---|---|---|
| **`claude_cli`（默认）** | 机器上有 `claude` CLI（哪怕主力用别的 agent） | 无 API key，复用本机 Claude 登录态 |
| **`anthropic_api`** | 没装 `claude` CLI / 用别的 agent / 想固定模型 | `.env` 填 `ANTHROPIC_API_KEY`，模型取 `ANTHROPIC_MODEL` |

> 流水线本身是纯 Python，`cp -r template ~/my-radar && bash run.sh` 即可，与 agent 无关。要接其它 LLM（OpenAI 兼容端点等），在 `llm.py` 加一个分支即可，其余管道不动。详见 [`references/operations.md`](references/operations.md) §9。

---

## 实测数据

来自用它跑的一个 **AI 量化社区雷达**实例（`ai-trading`，7 源，周一/三/五 09:00 无人值守，约 19 天）：

| 指标 | 数值 |
|---|---|
| 数据源 | **7**（Reddit · X · GitHub · arXiv · TradingView · QuantConnect） |
| 原始抓取 → 入库精华 | **4,538 → 1,083**（过滤僵尸 / 跑题 / 重复） |
| LLM 深度摘要 | **983 篇**（约 91%，①要点 ②讨论 ③结论 + 打标） |
| 自动运行 | **11 次**（launchd 定时，跨 19 天） |
| 每日洞察 / 周报 | **10 份 / 3 份** |
| 内容时间跨度 | 发帖估算 **2025-08 → 2026-08**（约 1 年） |
| 自动聚合 | **3,459** 种关键词 · **1,436** 种标签 |
| 看板 | 单个**自包含 html ~1.5MB**，离线可开 |
| 摘要成本 | 本机 `claude -p`，**无 API key 账单** |

**它替代了什么**：

| | 这套雷达 | 手动盯赛道 |
|---|---|---|
| 覆盖 | 多源自动聚合、去重、沉淀 | 靠记忆，总有遗漏 |
| 每天耗时 | 无人值守；看板 3 分钟读完 | 1+ 小时翻帖 |
| 摘要 | 每条 LLM ①②③ 结构化 + 标签 | 无 / 凭印象 |
| 情报连续性 | 跨帖聚类 + 趋势图 + 周报长期沉淀 | 单点信息，串不起来 |

---

## 运维规则

用故障换来的规则（详见 [`references/operations.md`](references/operations.md)）：

- **`claude -p` 三道安全阀**：超时→哨兵、整批留待下次、**绝不二分**；解析失败最多二分一层 + **截断打捞**（数组被截时逐个救回完整对象）；全局时间预算兜底。
- **去重沉淀 + 联合清理**：`source:id` 去重、抓过不重抓；`prune` 按热度 & 发帖时间联合淘汰；无热度源按发布日清；prune 不动去重台账。
- **运行锁 + 陈旧锁(>3h)自动清**：防并发、防某次卡死永久阻塞后续定时。
- **跨源热度归一化**：按"源内百分位"排序，避免某源霸榜。
- **批量解析失败率高**？调小 `SUMMARY_BATCH`（默认已 5）/ 缩 body，见 operations.md §8b。

## 发布 & 推送 & 周报（可选）

- **在线看板**：`config.PUBLISH_TARGET` = `github_pages` / `gitlab_pages`，凭证填 `.env`。
- **每日推送**：`config.PUSH_PROVIDER` = `webhook`（Slack/Discord/企业微信）或 `feishu`（交互卡片）；默认仅当日有新增才推。
- **每周周报**：`run_weekly.sh` 汇总一周洞察 → 合成 → 同渠道推送。

详见 [`references/publishing.md`](references/publishing.md) 与 [`references/scheduling.md`](references/scheduling.md)（含 launchd / cron / systemd / **Windows Task Scheduler**）。

## References

- [`references/adapters.md`](references/adapters.md) — 适配器契约 + 接新源 + **接入 AnySearch CLI**
- [`references/operations.md`](references/operations.md) — 全部运维规则 + 引擎切换 + 排障
- [`references/scheduling.md`](references/scheduling.md) — 定时（四平台）
- [`references/publishing.md`](references/publishing.md) — 发布(Pages) 与推送(webhook/飞书)

## License

MIT，见 [LICENSE](LICENSE)。

---

<a name="english"></a>

[简体中文](#) | English

# AI-Intel-Radar

> **Your AI competitive-intelligence radar** — every day it crawls what AI products / capabilities are doing across communities, platforms, papers, and GitHub, dedups, writes deep LLM summaries, synthesizes cross-post insights, and renders a filterable dashboard + daily push + weekly report. Switch tracking direction with one line of `config.TRACK`.

**Highlights**: multi-source aggregation · dedup & accumulate · `claude -p` deep summaries (no API key) · cross-post insights · self-contained offline dashboard · Feishu/webhook push + weekly report · two built-in direction presets · free sources run out of the box.

[Preview](#preview) · [Features](#features-1) · [Why a radar](#why-a-radar) · [Data sources](#data-sources) · [Architecture](#architecture-1) · [Quick start](#quick-start-1) · [Engine](#engine-summary) · [Field-tested](#field-tested-numbers)

---

## Preview

<p align="center">
  <img src="docs/preview-dashboard.jpeg" alt="AI Intel Radar dashboard" width="720">
</p>

A real `ai-trading` instance (self-contained single-file HTML dashboard). Top to bottom: **daily-insight card** (overview + clusters with linked posts + pain points + trends + takeaways) → **per-source stats** (1083 posts across X/Reddit/EliteTrader/QuantConnect/TradingView/arXiv/GitHub) + **run-trend sparkline** → filter chips (source / module / tag / keyword) + search + sort → **post-card stream** (structured ①②③ summaries, expandable, cross-source heat badge). Light/dark toggle, offline-openable, hostable on Pages.

---

## Features

| | Feature | What |
|---|---|---|
| 📡 | **Multi-source fetch** | Orchestrator + adapters: Reddit · X · GitHub · arXiv · Hacker News · TradingView · QuantConnect · Xiaohongshu · CSDN · (Discord) |
| 🧹 | **Dedup & joint prune** | `source:id` dedup, never re-fetch; old posts pruned by heat & post-date, corpus stays sharp |
| 🧠 | **Deep LLM summaries** | Per post: ①key points ②discussion consensus/disagreement ③actionable takeaway + module/keywords/tags; engine `claude -p` (free) or Anthropic API |
| 🧭 | **Cross-post daily insights** | Not per-post recap — theme clusters (with linked posts) + pain points + trends + takeaways for your goal |
| 📊 | **Interactive dashboard** | Self-contained HTML: filter by source/module/tag/keyword, search, cross-source heat sort, time filter, light/dark, run trend |
| 📅 | **Daily push + weekly report** | Feishu interactive card / generic webhook (Slack/Discord); weekly rollup re-synthesized |
| 🌐 | **One-click publish** | Push dashboard to GitHub Pages / GitLab Pages |
| 🎛️ | **Config-driven presets** | Two built-in tracks, switch one line of `TRACK`; theme/sources/queries/lexicon all in `config.py` |
| ⏱️ | **Schedulable** | launchd / cron / systemd / Windows Task Scheduler, idempotent incremental runs |

---

## Why a radar

The AI space ships new products, papers, repos, and community takes every day. Following Reddit / X / arXiv / GitHub / etc. by hand doesn't scale — you can't read it all, remember it, or connect it into "where are competitors heading this week."

This skill runs the loop for you daily: fetch across sources, filter dead/off-topic/duplicate, write a deep per-item summary with tags via Claude, synthesize cross-post clusters / pain points / trends / takeaways, render a filterable dashboard, optionally push to IM, and produce a weekly report. Three minutes on the dashboard and you have a lane's intel for the day/week. It **dedups and accumulates** — a long-running, incremental pipeline that gets sharper over time.

### Two built-in tracks (switch `config.TRACK`)

| TRACK | Tracks |
|---|---|
| **`ai-trading`** | AI quant / algo trading / agentic trading / quant tooling |
| **`ai-consumer`** | AI assistants / tools / consumer AI features / AI financial assistants / financial agents |

Each preset bundles theme wording, modules, enabled sources, per-source queries, relevance lexicon, and a reddit channel allowlist. Add a third lane by copying a preset block (see the note at the end of `config.py`).

---

## Data sources

Per track (**free core** needs no credentials; **AnySearch** tier needs the local AnySearch CLI, see [setup](references/adapters.md); **advanced** needs a self-hosted bot):

**`ai-trading`**

| Source | Tier | What |
|---|---|---|
| Hacker News · arXiv · GitHub | free | AI-trading / agentic-trading posts, q-fin RL/LLM papers, ML-trading & backtesting repos |
| Reddit · X | AnySearch | r/algotrading·quant·mltraders… strategies/agents/pitfalls; AI trading bot/agent/alpha chatter |
| TradingView · QuantConnect | AnySearch site-search | strategy scripts / LEAN backtests / ML trading |

**`ai-consumer`**

| Source | Tier | What |
|---|---|---|
| Hacker News · arXiv · GitHub · RSS | free | AI assistant/copilot products, LLM-agent papers, AI-app repos, quality AI blogs |
| Reddit · X | AnySearch | r/artificial·machinelearning·LocalLLaMA·openai…; AI assistant/copilot/financial-agent updates |
| Xiaohongshu · CSDN | AnySearch site-search | Chinese AI assistant/tool/financial-agent practice |

> Discord is reserved as an **advanced** source (needs a self-hosted bot; see `template/fetch_discord.py`).

---

## Architecture

**Orchestrator + adapters** — everything after fetch is source-agnostic, tied together by the `source` field on each record. Add a source with one `fetch_<source>.py` (see [`references/adapters.md`](references/adapters.md)).

```
fetch.py (orchestrator, per config.TRACK sources)
  ├─ fetch_hn / fetch_arxiv / fetch_github   (free)      ─┐
  ├─ fetch_reddit / fetch_x                  (AnySearch)  ├─ unified record → pipeline_common (filter/dedup/trend)
  ├─ fetch_web_search (tradingview/qc/xhs/csdn)           │        → data/posts.jsonl · seen_ids.json · run_stats.jsonl
  └─ fetch_discord (advanced, bot)                       ─┘
      → summarize.py (llm.py: claude -p | Anthropic API)  → prune.py (heat & post-date; no-heat by publish date)
      → insights.py (clusters/pains/trends/takeaways)      → render.py (digest.md + dashboard.html)
      → publish.py (GitHub/GitLab Pages)  ·  push.py (webhook/Feishu)  ·  weekly_report.py
```

---

## Quick start

### 1) Install as a skill (per agent)

Clone into your agent's skills dir (`SKILL.md` follows the common [Agent Skills](https://agentskills.io) spec; auto-triggering depends on the agent, but the pipeline itself is agent-agnostic — see Engine below):

| Agent | Global skills dir | Command |
|---|---|---|
| **Claude Code** | `~/.claude/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.claude/skills/ai-intel-radar` |
| **Codex** | `~/.agents/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.agents/skills/ai-intel-radar` |
| **Cursor** | `~/.cursor/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.cursor/skills/ai-intel-radar` |
| **Gemini CLI** | `~/.gemini/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.gemini/skills/ai-intel-radar` |
| **GitHub Copilot** | `~/.copilot/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.copilot/skills/ai-intel-radar` |
| **OpenCode** | `~/.config/opencode/skills/` | `git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.config/opencode/skills/ai-intel-radar` |

> Project-level install: swap the global path for the in-project dir (e.g. `.claude/skills/`, `.cursor/skills/`, `.agents/skills/`).

### 2) Run

```bash
# Scaffold an instance and pick a track (ai-trading / ai-consumer)
bash ~/.claude/skills/ai-intel-radar/scripts/new_pipeline.sh ~/my-radar ai-trading

# Run (free sources HN+arXiv+GitHub work immediately; summaries via local claude -p)
cd ~/my-radar && bash run.sh
# Weekly report
bash run_weekly.sh
```

Prerequisites: Python 3.9+. Free sources need no key; `reddit/x/tradingview/quantconnect/xiaohongshu/csdn` need the AnySearch CLI; `discord` needs a self-hosted bot.

### 3) Track multiple lanes (parallel instances)

One instance = one `TRACK`. To watch AI-trading **and** consumer-AI at once, clone two:

```bash
bash scripts/new_pipeline.sh ~/radar-trading  ai-trading
bash scripts/new_pipeline.sh ~/radar-consumer ai-consumer
# each has its own bash run.sh; data/dashboards independent, separate schedules & push targets
```

---

<a name="engine-summary"></a>

## Engine (no Claude Code? no problem)

Summaries/insights/weekly share `llm.py`; switch with one line of `config.ENGINE`:

| ENGINE | When | Needs |
|---|---|---|
| **`claude_cli`** (default) | machine has the `claude` CLI (even if you mainly use another agent) | no API key, reuses local Claude login |
| **`anthropic_api`** | no `claude` CLI / another agent / fixed model | `ANTHROPIC_API_KEY` in `.env`, model from `ANTHROPIC_MODEL` |

> The pipeline is plain Python — `cp -r template ~/my-radar && bash run.sh`, agent-agnostic. To use another LLM (OpenAI-compatible, etc.), add a branch in `llm.py`; nothing else changes. See [`references/operations.md`](references/operations.md) §9.

---

## Field-tested numbers

From an **AI-trading community radar** instance (`ai-trading`, 7 sources, Mon/Wed/Fri 09:00 unattended, ~19 days):

| Metric | Value |
|---|---|
| Sources | **7** (Reddit · X · GitHub · arXiv · TradingView · QuantConnect) |
| Raw fetched → ingested highlights | **4,538 → 1,083** (dead / off-topic / duplicate filtered) |
| LLM deep summaries | **983** (~91%, ①points ②discussion ③takeaway + tags) |
| Automated runs | **11** (launchd, across 19 days) |
| Daily insights / weekly reports | **10 / 3** |
| Content span | posts est. **2025-08 → 2026-08** (~1 year) |
| Auto-aggregated | **3,459** keywords · **1,436** tags |
| Dashboard / summary cost | self-contained ~1.5 MB html / no API-key bill |

---

## Ops rules

Learned the hard way (see [`references/operations.md`](references/operations.md)): `claude -p` timeout sentinel (never bisect) + truncated-array salvage; `source:id` dedup (prune never touches the ledger); run-lock + stale-lock auto-clear; cross-source heat normalization; no-heat sources pruned by publish date.

## Publish & push & weekly (optional)

- **Online dashboard**: `config.PUBLISH_TARGET` = `github_pages` / `gitlab_pages`, credentials in `.env`.
- **Daily push**: `config.PUSH_PROVIDER` = `webhook` (Slack/Discord) or `feishu`; pushes only when there are new items by default.
- **Weekly report**: `run_weekly.sh` rolls up a week of insights → synthesize → same channel.

See [`references/publishing.md`](references/publishing.md) and [`references/scheduling.md`](references/scheduling.md) (launchd / cron / systemd / **Windows Task Scheduler**).

## License

MIT — see [LICENSE](LICENSE).

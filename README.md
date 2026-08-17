[English](#english) | 中文

# AI Intel Radar · AI 竞品情报雷达

一个 **Claude Code skill**：持续追踪「AI 产品/能力在各社区·平台·论文·GitHub 上的动向」，抓热帖/新论文/高星仓库 → LLM 深度摘要打标 → 去重沉淀 + 联合清理 → 每日日报 + 可交互看板 + 每周周报。**内置两个方向预设**（`ai-trading` / `ai-consumer`），切一行 `config.TRACK` 即换赛道。

实测（一个 AI 量化社区雷达实例，无人值守约 19 天）：**7 个数据源 · 4,538 篇原始抓取过滤成 1,083 篇精华 · 983 篇 `claude -p` 深度摘要 · 10 份每日洞察 + 3 份周报 · 单文件看板 1.5MB · 摘要零 API key 费用**。免密源（HN+arXiv+GitHub）开箱即跑。

## 为什么要一个"雷达"，而不是自己刷

AI 赛道每天都有新产品、新论文、新开源项目、社区里新的吐槽和玩法。靠人天天刷 Reddit / X / arXiv / GitHub / 小红书，刷不完、记不住、更串不起"这周竞品到底在往哪走"。

这个 skill 的做法：**让流水线每天替你把一个方向的动向走一遍——多源抓取、过滤僵尸/跑题/重复、用 Claude 逐条写深度摘要并打标、再跨帖合成出"今日聚类 / 痛点 / 趋势 / 对我们的启示"，落成一个能筛选搜索排序的看板，并按需推到飞书 + 每周一份周报。** 你花 3 分钟看看板，就掌握了一个赛道一天/一周的情报。

它会**去重沉淀**：抓过、摘要成功的不再重复处理；旧帖按热度 & 发帖时间联合淘汰，库越攒越精。

## 两个内置方向（切 `config.TRACK`）

| TRACK | 追什么 | 默认源 |
|---|---|---|
| **`ai-trading`** | AI 量化 / 智能交易 / Agentic trading / 量化工具 | HN · arXiv · GitHub · Reddit · X · TradingView · QuantConnect |
| **`ai-consumer`** | AI 助手 / AI 工具 / C 端 AI 功能 / AI 金融助手 / 金融 Agent | HN · RSS · arXiv · GitHub · Reddit · X · 小红书 · CSDN |

每个预设都打包好了：主题措辞、内容分类、启用源、各源查询词、相关性词表。想加第三个方向（如「AI 编程助手」），照抄一个预设块改名即可（config 末尾有说明）。

## 快速开始

```bash
# 1. 作为 Claude Code skill 安装
git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.claude/skills/ai-intel-radar

# 2. 脚手架一个实例并选方向
bash ~/.claude/skills/ai-intel-radar/scripts/new_pipeline.sh ~/my-radar ai-trading

# 3. 跑（免密源 HN+arXiv+GitHub 直接可跑，用本机 claude -p 做摘要）
cd ~/my-radar && bash run.sh
```

前置：Python 3.9+、本机装了 Claude Code（提供 `claude -p`）。**免密源无需任何 API key。**
`reddit / x / tradingview / quantconnect / 小红书 / csdn` 需要本机 [AnySearch CLI]；`discord` 需自建 bot（进阶，见 `template/fetch_discord.py`）。
装好后也可直接在 Claude Code 里说「帮我搭个 AI 量化竞品情报雷达」，Claude 会读 `SKILL.md` 自动实例化。

> **不用 Claude Code 也能用。** 流水线本身是纯 Python 脚本、与 agent 无关——任何能跑 Python 的机器 `cp -r template ~/my-radar && cd ~/my-radar && bash run.sh` 就能跑。唯一和 Claude Code 绑定的是**摘要引擎 `claude -p`**（复用其登录态、免 API key）。
> - 机器上有 `claude` CLI（哪怕你主力用别的 agent）→ 直接可用。
> - 没有 `claude` CLI → 把摘要引擎换成 Anthropic API（或任意 LLM），改 `summarize.py`/`insights.py`/`weekly_report.py` 里的 `_call_claude` 约 10 行，见 [`references/operations.md`](references/operations.md) §9。
> - 想让**别的 agent**（Cursor / Codex / Gemini CLI 等）把它当"skill"自动识别 → clone 进该 agent 的 skills 目录（如 `.cursor/skills/`、`~/.codex/…/skills`）。`SKILL.md` 用的是通用 [Agent Skills](https://agentskills.io) 规范，但能否自动触发取决于该 agent 的支持程度。

## 一次运行你会得到什么

- **`out/dashboard.html`** —— 自包含可交互看板：顶部每日洞察卡（概述 + 聚类挂关联帖 + 痛点 + 趋势 + 对你的启示）、运行趋势、按 来源/方向/标签/关键词 筛选、搜索、跨源综合热度排序、浅深色。离线可开、可直接托管。
- **`out/digest_<日期>.md`** —— 当日新增表格（标题·来源·方向·①②③摘要·关键词·标签·发布·链接·互动）。
- **`data/posts.jsonl`** —— 去重累积的唯一真源。
- **周报**（`run_weekly.sh`）—— 汇总一周洞察，claude 合成周度总结，推飞书/webhook。

## 实测数据

来自用它跑的一个 **AI 量化社区雷达**实例（`ai-trading` 方向，7 源，周一/三/五 09:00 无人值守，约 19 天）：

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
| 成本 | `claude -p`，无 API key 费用 | 你的时间 |

## 数据源（分级）

| 源 | 依赖 | 状态 |
|---|---|---|
| Hacker News · arXiv · GitHub | 无（github token 可选） | **免密核心**，开箱即跑 |
| Reddit · X | [AnySearch CLI] | 社交热帖，带互动数据；缺依赖优雅跳过 |
| TradingView · QuantConnect · 小红书 · CSDN | [AnySearch CLI] | `site:` 站点搜索，无互动数据 |
| Discord | bot token | **进阶**，预留接口 stub，需自建 bot |

接新源只写一个 `fetch_<source>.py`（约 60 行），见 [`references/adapters.md`](references/adapters.md)。

## 沉淀下来的运维规则（本项目的真正价值）

来自同架构长期在线运行、用故障换来的规则（详见 [`references/operations.md`](references/operations.md)）：

- **`claude -p` 超时防护**：超时→哨兵、整批留待下次、**绝不二分**（分裂只会指数爆炸）；全局时间预算兜底。
- **去重沉淀 + 联合清理**：`source:id` 去重，摘要成功才入 `seen`、之后不再重抓；`prune` 按热度 & 发帖时间联合淘汰；无热度源按发布日清；prune 不动去重台账（否则被重抓）。
- **运行锁 + 陈旧锁(>3h)自动清**：防并发、防某次卡死永久阻塞后续定时。
- **跨源热度归一化**：不同源热度尺度天差地别，按"源内百分位"排序才公平。

## 发布 & 推送 & 周报（可选）

- **在线看板**：`config.PUBLISH_TARGET` 设 `github_pages` / `gitlab_pages`，凭证填 `.env`。
- **每日推送**：`config.PUSH_PROVIDER` 设 `webhook`（Slack/Discord/企业微信）或 `feishu`（交互卡片）；默认仅当日有新增才推。
- **每周周报**：`run_weekly.sh` 汇总一周洞察 → claude 合成 → 同渠道推送。

详见 [`references/publishing.md`](references/publishing.md) 与 [`references/scheduling.md`](references/scheduling.md)（定时）。

## License

MIT，见 [LICENSE](LICENSE)。

---

<a name="english"></a>

[中文](#) | English

# AI Intel Radar

A **Claude Code skill** that continuously tracks what AI products / competitors / capabilities are doing across communities, platforms, papers, and GitHub — fetch top posts / new papers / trending repos → deep LLM summaries with tags → dedup + joint prune → daily digest + interactive dashboard + weekly report. **Two built-in direction presets** (`ai-trading` / `ai-consumer`); switch one line of `config.TRACK` to change lanes.

Field-tested (an AI-trading community radar instance, unattended for ~19 days): **7 sources · 4,538 raw posts filtered to 1,083 highlights · 983 `claude -p` deep summaries · 10 daily insights + 3 weekly reports · a 1.5 MB dashboard file · zero API-key cost.** Free sources (HN + arXiv + GitHub) run out of the box.

## Why a radar instead of scrolling yourself

The AI space ships new products, papers, repos, and community takes every day. Manually following Reddit / X / arXiv / GitHub / etc. doesn't scale — you can't read it all, remember it, or connect it into "where are competitors actually heading this week."

This skill runs the loop for you daily: **fetch across sources, filter dead/off-topic/duplicate, write a deep per-item summary with tags via Claude, synthesize cross-post clusters / pain points / trends / takeaways, render a filterable dashboard, optionally push to IM, and produce a weekly report.** Three minutes on the dashboard and you've got a lane's intel for the day/week. It **dedups and accumulates** — nothing is re-processed, old items are pruned by heat & post-date.

## Two built-in tracks (switch `config.TRACK`)

| TRACK | Tracks | Default sources |
|---|---|---|
| **`ai-trading`** | AI quant / algo trading / agentic trading / quant tooling | HN · arXiv · GitHub · Reddit · X · TradingView · QuantConnect |
| **`ai-consumer`** | AI assistants / tools / consumer AI features / AI financial assistants / financial agents | HN · RSS · arXiv · GitHub · Reddit · X · Xiaohongshu · CSDN |

Each preset bundles theme wording, content modules, enabled sources, per-source queries, and a relevance lexicon. Add a third lane by copying a preset block.

## Quick Start

```bash
# 1. Install as a Claude Code skill
git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.claude/skills/ai-intel-radar

# 2. Scaffold an instance and pick a track
bash ~/.claude/skills/ai-intel-radar/scripts/new_pipeline.sh ~/my-radar ai-trading

# 3. Run (free sources HN+arXiv+GitHub work immediately; summaries via local claude -p)
cd ~/my-radar && bash run.sh
```

Prerequisites: Python 3.9+, Claude Code (`claude -p`). Free sources need no API key. `reddit/x/tradingview/quantconnect/xiaohongshu/csdn` need the AnySearch CLI; `discord` needs a self-hosted bot (advanced).

> **You don't need Claude Code.** The pipeline is plain agent-agnostic Python — any machine with Python can `cp -r template ~/my-radar && cd ~/my-radar && bash run.sh`. The only Claude-Code-specific piece is the **summary engine `claude -p`** (reuses its login, no API key). No `claude` CLI? Swap the engine to the Anthropic API (or any LLM) — ~10 lines in `_call_claude` across `summarize.py`/`insights.py`/`weekly_report.py`, see [`references/operations.md`](references/operations.md) §9. To have **another agent** (Cursor / Codex / Gemini CLI) auto-discover it as a skill, clone into that agent's skills dir (e.g. `.cursor/skills/`); `SKILL.md` follows the common [Agent Skills](https://agentskills.io) spec, though auto-triggering depends on the agent.

## Field-tested numbers

From an **AI-trading community radar** instance (`ai-trading`, 7 sources, Mon/Wed/Fri 09:00 unattended, ~19 days):

| Metric | Value |
|---|---|
| Sources | **7** (Reddit · X · GitHub · arXiv · TradingView · QuantConnect) |
| Raw → ingested highlights | **4,538 → 1,083** |
| LLM deep summaries | **983** (~91%) |
| Automated runs / daily insights / weekly reports | **11 / 10 / 3** |
| Content span | posts est. **2025-08 → 2026-08** (~1 year) |
| Auto-aggregated | **3,459** keywords · **1,436** tags |
| Dashboard / summary cost | self-contained ~1.5 MB html / no API-key bill |

Switch `TRACK` and the same code runs the same playbook for the consumer-AI lane, or any lane you define.

## Hardened operational rules (the real value)

See [`references/operations.md`](references/operations.md): `claude -p` timeout sentinel (never bisect), run-lock + stale-lock auto-clear, `source:id` dedup (prune never touches the ledger), cross-source heat normalization, no-heat sources pruned by publish date.

## License

MIT — see [LICENSE](LICENSE).

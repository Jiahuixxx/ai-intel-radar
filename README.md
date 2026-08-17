[English](#english) | 中文

# Community Highlights Crawler

一个配置驱动的 **Claude Code skill**：抓取任意社区/信息源的精华热帖 → LLM 深度摘要打标 → 每日日报 + 可交互 HTML 看板。改一个 `config.py` 就能换主题、换社区。

实测（一个量化社区看板实例，无人值守运行约 19 天）：**7 个数据源 · 4,538 篇原始抓取过滤成 1,083 篇精华 · 983 篇 `claude -p` 深度摘要 · 10 份每日洞察 + 3 份周报 · 单文件看板 1.5MB · 摘要零 API key 费用**。默认 HN+RSS 开箱即跑，5 分钟出第一版看板。

## 关注一个社区，累的从来不是"找内容"

累的是：每天刷不完、刷完记不住、记住了也串不起趋势。你想知道 r/xxx 或某个论坛这周在聊什么、有哪些值得读的帖、大家共同的痛点是什么——但没人愿意每天花一小时手动翻、手动记。

这个 skill 的做法：**让流水线每天替你走一遍——多源抓热帖、过滤掉僵尸/跑题/重复、用 Claude 逐条写深度摘要并打标、再做一次跨帖合成给出"今日聚类/痛点/趋势/启示"，最后落成一个能筛选、能搜索、能排序的离线看板。** 你打开看板花 3 分钟，就掌握了社区一天的精华。

它不是一次性脚本，是**可每天增量跑、会去重沉淀**的长期管道：库越攒越全，趋势图越拉越长，旧帖自动清理防膨胀。

## 快速开始

```bash
# 1. 作为 Claude Code skill 安装
git clone <repo-url> ~/.claude/skills/community-highlights-crawler

# 2. 脚手架出一个实例（可选：末尾加主题名套用示例配置，如 ai-agents）
bash ~/.claude/skills/community-highlights-crawler/scripts/new_pipeline.sh ~/my-digest

# 3. 跑（默认抓 Hacker News + RSS，用本机 claude -p 做摘要）
cd ~/my-digest && bash run.sh
```

前置条件：Python 3.9+、本机装了 Claude Code（提供 `claude -p`）。**默认源无需任何 API key / 第三方依赖。**
装好后也可以直接在 Claude Code 里说「给 X 社区搭个精华帖看板/日报」，Claude 会读 `SKILL.md` 自动帮你实例化。

## 一次运行你会得到什么

**`out/digest_<日期>.md`** —— 当日新增帖表格：

| 标题 | 来源 | 模块 | 内容总结（①要点②讨论③结论） | 关键词 | 标签 | 发布(约) | 链接 | 互动 |
|---|---|---|---|---|---|---|---|---|

**`out/dashboard.html`** —— 自包含可交互看板（纯静态、离线可开、可直接托管）：

- 顶部**每日洞察卡**：总体概述 + 聚类分析（每簇挂关联帖）+ 核心痛点 + 趋势 + 落地启示
- **运行趋势小图** + 分源/分模块统计
- 按 **来源 / 模块 / 标签 / 关键词** 点选筛选，**搜索**，多种**排序**（跨源综合热度/发布时间/评论数…）
- 摘要按 ①②③ 结构化展开、浅/深色切换、一键重置

**`data/posts.jsonl`** —— 累积数据源（按 id 去重的唯一真源，供二次加工）。

## 实测数据

下面这份成绩单来自用它跑的一个**量化交易社区看板**实例（7 源、周一/三/五 09:00 无人值守，约 19 天）：

| 指标 | 数值 |
|---|---|
| 数据源 | **7**（Reddit · X · GitHub · arXiv · EliteTrader · QuantConnect · TradingView） |
| 原始抓取 → 入库精华 | **4,538 → 1,083**（过滤僵尸 / 跑题 / 重复） |
| LLM 深度摘要 | **983 篇**（约 91%，①要点 ②讨论 ③结论 + 打标） |
| 自动运行 | **11 次**（launchd 定时，跨 19 天） |
| 每日洞察 / 周报 | **10 份 / 3 份**（跨帖聚类 + 痛点 + 趋势 + 启示） |
| 内容时间跨度 | 发帖估算 **2025-08 → 2026-08**（约 1 年，靠帖 ID 反推 + 真实发布日） |
| 分类分布 | 策略分享 532 · 平台工具 467 · AI量化 412 · 痛点 402 |
| 自动聚合 | **3,459** 种关键词 · **1,436** 种标签（看板可点选筛选） |
| 看板 | 单个**自包含 html ~1.5MB**，离线可开、可直接托管 |
| 摘要成本 | 本机 `claude -p`，**无 API key 账单** |

**它替代了什么**：

| | 这套流水线 | 手动刷社区 |
|---|---|---|
| 覆盖 | 7 源自动聚合、去重、沉淀 | 靠记忆，总有遗漏 |
| 每天耗时 | 无人值守；看板 3 分钟读完当天精华 | 1+ 小时翻帖 |
| 摘要 | 每帖 LLM ①②③ 结构化 + 标签 | 无 / 凭印象 |
| 趋势 | 跨帖聚类 + 趋势图长期沉淀 | 单点信息，串不起来 |
| 成本 | `claude -p`，无 API key 费用 | 你的时间 |

> 换个 `config.py`，同一套代码就能给「独立开发者」「某开源项目社区」「行业新闻」等任意主题跑出同样的成绩单。

## 支持的数据源

| 源 | 依赖 | 状态 | 说明 |
|---|---|---|---|
| Hacker News | 无（stdlib） | **默认** | Algolia API，免 key |
| RSS / Atom | 无（stdlib） | **默认** | 任意 feed；无互动数据→按"无热度源"处理 |
| GitHub | `requests` | 可选 | REST search，高星仓库当精华帖；token 可选 |
| Reddit | [AnySearch CLI] | 可选 | 绕过 403，返回真实分数/评论/正文；缺依赖优雅跳过 |
| 任意站点 | [AnySearch CLI] | 可选 | `site:<域>` 通用搜索（论坛/博客/文档） |

接新源只写一个 `fetch_<source>.py`（约 60 行），见 [`references/adapters.md`](references/adapters.md)。

## 换个主题（改 `config.py`）

最少改这 5 处，其余保持默认即可：

```python
PROJECT_TITLE   = "AI Agents 社区精华看板"     # 看板标题
SUMMARY_DOMAIN  = "AI Agent / LLM 应用开发"     # 喂给 LLM 的领域口吻
INSIGHT_FOCUS   = "对构建 AI Agent 产品的启示"  # 洞察卡"落地启示"的视角
MODULES         = ["框架/工具", "工程实践", "观点/趋势", "问题/踩坑"]
ENABLED_SOURCES = ["hn", "rss", "github"]
HN_QUERIES      = [("框架/工具", "AI agent framework"), ...]
RELEVANCE_LEXICON = ["agent", "llm", "rag", "mcp", ...]   # 留空=不过滤
```

完整示例见 [`examples/ai-agents/config.py`](examples/ai-agents/config.py)。

## 流程全景

```
抓取 → 过滤/去重 → 摘要 → 清理 → 洞察 → 渲染 → 发布 → 推送
 |        |          |       |       |       |       |       |
 |        |          |       |       |       |       |       └─ webhook / 飞书卡片（可选）
 |        |          |       |       |       |       └─ GitHub / GitLab Pages（可选）
 |        |          |       |       |       └─ 日报 md + 自包含看板 html
 |        |          |       |       └─ 跨帖合成：聚类/痛点/趋势/启示
 |        |          |       └─ 淘汰旧帖防膨胀（帖龄/热度）
 |        |          └─ claude -p 深度摘要 + 打标（无需 API key）
 |        └─ 相关性/僵尸/重复三层过滤（源无关）
 └─ 多源适配器，产出统一记录结构
```

## 经打磨的运维规则（本项目的真正价值）

来自同类流水线长期在线运行、用故障换来的规则（详见 [`references/operations.md`](references/operations.md)）：

- **`claude -p` 超时防护**：超时→哨兵、整批留待下次、**绝不二分**（分裂只会指数爆炸）；全局时间预算兜底。
- **运行锁 + 陈旧锁(>3h)自动清**：防并发，防某次卡死永久阻塞后续定时任务。
- **去重命名空间 `source:id`**：跨源不撞车；prune 删帖不动去重台账（否则被重抓）。
- **跨源热度归一化**：不同源热度尺度天差地别，按"源内百分位"排序才公平。
- **无热度源豁免**：RSS 等无互动数据的源不按热度误删，按发布日清理。

## 目录结构

```
SKILL.md            触发描述 + 架构 + 实例化 6 步 + 规则（Claude 读它来干活）
template/           可运行流水线模板（复制它得到你的实例）
  config.py         ★ 唯一需要改的文件
  fetch*.py summarize.py prune.py insights.py render.py publish.py push.py run.sh
references/         adapters(适配器契约) · operations(运维规则) · scheduling(定时) · publishing(发布推送)
examples/ai-agents/ 一份填好词表的主题实例配置
scripts/new_pipeline.sh  脚手架：从 template 复制出新实例
```

## 发布 & 推送（可选）

- **在线看板**：`config.PUBLISH_TARGET` 设 `github_pages` / `gitlab_pages`，凭证填 `.env`。看板是自包含 html，也可直接托管到任意静态服务器。
- **IM 推送**：`config.PUSH_PROVIDER` 设 `webhook`（兼容 Slack/Discord/企业微信）或 `feishu`（交互卡片）。默认仅当日有新增才推。

详见 [`references/publishing.md`](references/publishing.md) 与 [`references/scheduling.md`](references/scheduling.md)（定时）。

## License

MIT，见 [LICENSE](LICENSE)。

---

<a name="english"></a>

[中文](#) | English

# Community Highlights Crawler

A config-driven **Claude Code skill** that crawls any community / feed for its top posts → deep LLM summaries → a daily digest plus a self-contained interactive HTML dashboard. Change one `config.py` to retarget any topic or community.

Field-tested (a quant-community dashboard instance, unattended for ~19 days): **7 sources · 4,538 raw posts filtered down to 1,083 highlights · 983 `claude -p` deep summaries · 10 daily insight reports + 3 weekly reports · a single 1.5 MB dashboard file · zero API-key cost for summaries.** The default HN+RSS setup runs out of the box — first dashboard in 5 minutes.

## The hard part of following a community isn't finding content

It's that you can't read it all every day, can't remember what you read, and can't connect it into trends. You want to know what a subreddit or forum is buzzing about this week, which posts are worth reading, what the shared pain points are — but nobody wants to spend an hour a day scrolling and note-taking.

This skill does it for you: **a pipeline walks the community daily — fetches hot posts across sources, filters out dead/off-topic/duplicate ones, writes a deep per-post summary with tags via Claude, then runs a cross-post synthesis giving you today's clusters / pain points / trends / takeaways, and renders it all into an offline dashboard you can filter, search, and sort.** Three minutes on the dashboard and you've got the day's highlights.

It's not a one-shot script — it's a **long-running, incremental, deduplicating** pipeline: the corpus grows more complete over time, the trend chart lengthens, old posts auto-prune to prevent bloat.

## Quick Start

```bash
# 1. Install as a Claude Code skill
git clone <repo-url> ~/.claude/skills/community-highlights-crawler

# 2. Scaffold an instance (optional: append a theme name to apply an example config, e.g. ai-agents)
bash ~/.claude/skills/community-highlights-crawler/scripts/new_pipeline.sh ~/my-digest

# 3. Run (defaults to Hacker News + RSS, summarizes via local claude -p)
cd ~/my-digest && bash run.sh
```

Prerequisites: Python 3.9+, Claude Code installed (provides `claude -p`). **Default sources need no API key or third-party deps.**

## What you get per run

- **`out/digest_<date>.md`** — a table of the day's new posts (title · source · module · ①/②/③ summary · keywords · tags · posted · link · engagement).
- **`out/dashboard.html`** — a self-contained, offline, hostable dashboard: top **daily-insight card** (overview + clusters with linked posts + pain points + trends + takeaways), a run-trend sparkline, filter chips (source / module / tag / keyword), search, multiple sort orders, structured ①②③ summaries, light/dark toggle.
- **`data/posts.jsonl`** — the deduplicated cumulative source of truth.

## Field-tested numbers

From a **quant-trading community dashboard** instance built with this skill (7 sources, unattended on a Mon/Wed/Fri 09:00 schedule, ~19 days):

| Metric | Value |
|---|---|
| Sources | **7** (Reddit · X · GitHub · arXiv · EliteTrader · QuantConnect · TradingView) |
| Raw fetched → ingested highlights | **4,538 → 1,083** (dead / off-topic / duplicate filtered) |
| LLM deep summaries | **983** (~91%, ①points ②discussion ③takeaway + tags) |
| Automated runs | **11** (launchd schedule, across 19 days) |
| Daily insights / weekly reports | **10 / 3** (cross-post clusters + pain points + trends + takeaways) |
| Content time span | posts est. **2025-08 → 2026-08** (~1 year) |
| Auto-aggregated | **3,459** keywords · **1,436** tags (clickable filters) |
| Dashboard | one **self-contained ~1.5 MB html**, offline, hostable |
| Summary cost | local `claude -p`, **no API-key bill** |

Swap `config.py` and the same code produces the same kind of scorecard for indie-hackers, an OSS project's community, industry news — any topic.

## Data sources

| Source | Dependency | Status |
|---|---|---|
| Hacker News | none (stdlib) | **default** |
| RSS / Atom | none (stdlib) | **default** |
| GitHub | `requests` | optional (token optional) |
| Reddit | AnySearch CLI | optional (degrades gracefully) |
| Any site | AnySearch CLI | optional (`site:` search) |

Adding a source is one ~60-line `fetch_<source>.py`, see [`references/adapters.md`](references/adapters.md).

## Hardened operational rules (the real value here)

From a long-running sibling pipeline, learned the hard way (see [`references/operations.md`](references/operations.md)):

- **`claude -p` timeout guard**: on timeout → sentinel, whole batch retried next run, **never bisect** (splitting a struggling endpoint only explodes exponentially); a global time budget backstops it.
- **Run lock + stale-lock (>3h) auto-clear**: prevents concurrency and prevents one hung run from blocking all future scheduled runs.
- **`source:id` dedup namespace**; prune never touches the dedup ledger (else deleted posts get re-fetched).
- **Cross-source heat normalization** (per-source percentile) so no single source dominates the ranking.
- **No-heat sources** (RSS etc.) are exempt from heat filtering; pruned by publish date instead.

## License

MIT — see [LICENSE](LICENSE).

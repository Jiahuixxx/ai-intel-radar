---
name: community-highlights-crawler
description: >-
  Scaffold and run a source-agnostic pipeline that crawls a community's or feed's
  best/most-discussed posts, filters out dead/off-topic/duplicate items, writes deep
  LLM summaries with tags, and renders a daily Markdown digest plus a self-contained
  interactive HTML dashboard (with cross-post "insights"), optionally publishing to
  GitHub/GitLab Pages and pushing an IM card. Use this whenever the user wants to
  crawl / scrape / aggregate / track / digest / monitor a community, forum, subreddit,
  Hacker News, RSS feed, GitHub, or any site's highlight/hot/top posts — or wants a
  "daily digest", "community dashboard", "热帖看板", "精华帖日报", or a recurring
  summary of what a community is talking about. Also use when adding a new data source
  to, or operating/scheduling, such a pipeline. Config-driven: works for any topic
  (not just one domain) — the user picks the sources, queries, and theme.
---

# Community Highlights Crawler

一个**源无关、配置驱动**的社区精华帖流水线脚手架。核心价值不是某个爬虫，而是一套经长期在线运行打磨过的**架构 + 运维规则**：多源抓取 → 过滤/去重 → LLM 深度摘要打标 → 清库 → 跨帖洞察 → 可交互看板 → 发布/推送 → 定时。

改一个 `config.py` 就能为任意社区/信息源（Hacker News、RSS、GitHub、Reddit、任意站点…）生成日报 + 看板。默认配置零凭证、零外部依赖即可跑通。

## 什么时候用这个 skill

用户想「抓某社区/子版块/HN/RSS/GitHub 的精华帖/热帖做日报或看板」「定期爬取并汇总某社区在聊什么」「monitor/track/digest a community」「给某主题搭个热帖看板」，或想给这套流水线**加数据源 / 排定时 / 排障**时。这不是一次性抓取——它建的是可每日增量运行、会沉淀去重的长期管道。

## 架构（编排器 + 适配器）

```
fetch.py (编排器,按 ENABLED_SOURCES)         data/
   ├─ fetch_hn.py    ┐                          raw/raw_<source>_<date>.json  每源当日抓取
   ├─ fetch_rss.py   ├─ 统一记录结构 ──→        posts.jsonl                   累积唯一真源(按id去重)
   ├─ fetch_github.py│   经 pipeline_common      seen_ids.json                 去重台账(仅成功摘要者)
   ├─ fetch_reddit.py│   (过滤/去重/写raw/趋势)  run_stats.jsonl               每次运行趋势
   └─ fetch_<你的源> ┘                          insights/insight_<date>.json  每日洞察
        │
   summarize.py  → claude -p 深度摘要+打标(module/summary①②③/keywords/tags)  → posts.jsonl
   prune.py      → 淘汰旧帖(帖龄/热度;无热度源按发布日)
   insights.py   → 跨帖合成(概述/聚类挂关联帖/痛点/趋势/落地启示)
   render.py     → out/digest_<date>.md + out/dashboard.html(自包含可交互看板)
   publish.py    → GitHub/GitLab Pages(可选)      push.py → webhook/飞书卡片(可选)
   run.sh        → 串起全流程 + 运行锁 + 陈旧锁清理 + 时间预算
```

后续所有阶段**源无关**，靠记录里的 `source` 字段贯通。接新源只写一个 `fetch_<source>.py`（见 `references/adapters.md`）。

## 为新社区实例化（6 步）

1. **拷模板**：`bash scripts/new_pipeline.sh ~/my-digest`（或直接 `cp -r template ~/my-digest`）。
   想要现成主题示例：`bash scripts/new_pipeline.sh ~/my-digest ai-agents`。
2. **改主题措辞**（`config.py`）：`PROJECT_TITLE` / `SUMMARY_DOMAIN` / `INSIGHT_FOCUS`（喂 LLM + 看板文案）。
3. **定分类**：`MODULES`（你的内容维度，摘要时 LLM 从中选、看板按此筛选统计）。
4. **选源 + 写查询**：`ENABLED_SOURCES` + 各源查询（`HN_QUERIES`/`RSS_FEEDS`/`GITHUB_QUERIES`/`THEME_QUERIES`）。
   默认 `["hn","rss"]` 免凭证即可跑；`github` 加 `.env` 的 `GITHUB_TOKEN`；`reddit`/`web` 需 AnySearch CLI。
5. **（强烈建议）填相关性词表**：`RELEVANCE_LEXICON` 放几个强信号词提信噪比（留空=不过滤）；歧义词进 `NEGATIVE_TERMS`。
6. **跑**：`cd ~/my-digest && bash run.sh` → 自动产出并打开 `out/dashboard.html`。
   要在线看板 / IM 推送 / 定时：见 `references/publishing.md`、`references/scheduling.md`。

单步调试：`python3 fetch.py`、`python3 summarize.py --date <日期>`、`python3 push.py --dry-run`、`python3 prune.py --dry-run`。

## 摘要引擎

默认用 headless **`claude -p --output-format json`**：复用本机 Claude 登录态，**无需 API key**，是最省事路径。也可改用 Anthropic API（见 `references/operations.md` §9）。

## 必须知道的规则（细节见 references/operations.md）

这些是用故障换来的、非显然的规则，别在没读懂前删改：

- **`claude -p` 三道安全阀**：超时→哨兵、整批留待下次、**绝不二分**（分裂救不了卡顿端点，只会指数爆炸）；解析失败最多二分一层；全局时间预算 `SUMMARY_BUDGET_SEC` 兜底。insights 用独立更长的超时。
- **运行锁 + 陈旧锁(>3h)自动清**：防并发，也防某次卡死后永久阻塞后续定时任务。
- **去重命名空间 `source:id`**：跨源 id 不撞车；仅摘要成功者入 `seen_ids`；prune 删帖**不动 seen_ids**（否则被删帖会被重抓）。
- **跨源热度归一化**：各源热度尺度不同，看板按"源内百分位 `heat_norm`"排序才公平。
- **无热度源**（RSS/站点搜索，heat=0）：不做热度过滤/清理，仅相关性把关，按发布日清；看板里按来源筛或按时间排序看。
- **相关性三层**：负面词 > 频道白/黑名单 > 反垃圾 > 强信号词；词表留空=不过滤；同形歧义靠负面词收敛。

## 参考文档（按需读）

- `references/adapters.md` —— 统一记录结构（适配器契约）+ 如何新增一个数据源
- `references/operations.md` —— 全部运维规则（超时/锁/去重/热度/backfill/换引擎）
- `references/scheduling.md` —— 定时：macOS launchd / Linux cron / systemd timer
- `references/publishing.md` —— 发布(GitHub/GitLab Pages) 与推送(webhook/飞书)
- `examples/ai-agents/config.py` —— 一份填好词表的主题实例（HN+RSS+GitHub）
- `template/README.md` —— 实例级快速上手

## 安装（给别人用）

```bash
git clone <repo-url> ~/.claude/skills/community-highlights-crawler
```
装好后在 Claude Code 里让它"给某社区搭个精华帖看板/日报"，它会读本 SKILL.md 并按上面 6 步实例化。

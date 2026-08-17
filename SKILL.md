---
name: community-highlights-crawler
description: |
  Use when the user wants to crawl, scrape, aggregate, track, monitor, or digest a
  community / forum / subreddit / Hacker News / RSS feed / GitHub — turning its best or
  most-discussed posts into a daily digest plus a self-contained interactive dashboard.
  Trigger phrases: "给 X 社区搭个精华帖看板/日报", "抓 X 的热帖做摘要", "追踪某社区在聊什么",
  "community digest", "crawl community highlights", "热帖看板", "精华帖日报", "monitor a subreddit".
  Source-agnostic and config-driven — the user picks the sources, queries, and theme; works
  for any topic, not one domain. Also use when adding a new data source to, or operating /
  scheduling / debugging, such a pipeline.
  Pipeline: multi-source fetch → filter/dedup → claude -p deep summaries → prune →
  cross-post insights → interactive HTML dashboard → optional GitHub/GitLab Pages publish +
  IM push → scheduling. Dependency-free defaults (Hacker News + RSS) run out of the box, no API key.
---

# Community Highlights Crawler

**一个配置驱动的社区精华帖流水线脚手架。** 改一个 `config.py`，就能为任意社区/信息源
（Hacker News、RSS、GitHub、Reddit、任意站点…）持续抓取热帖精华 → LLM 深度摘要 →
生成每日日报 + 可交互 HTML 看板。

核心资产不是某个爬虫，而是一套**经长期在线运行打磨的架构 + 运维规则**（`claude -p` 超时防护、
去重命名空间、跨源热度归一、库存清理…）。默认源零凭证、零依赖即可跑通。

---

## 实测

同架构已在一个**量化社区看板**实例上无人值守跑约 19 天（这份成绩单说明它撑得起真实规模；
换 `config.py` 即可复制到任意主题）：

| 指标 | 数值 |
|---|---|
| 数据源 | 7（Reddit · X · GitHub · arXiv · 3 论坛） |
| 原始抓取 → 入库精华 | 4,538 → 1,083（去僵尸/跑题/重复） |
| LLM 深度摘要 | 983 篇（约 91%，①要点②讨论③结论 + 打标） |
| 自动运行 / 每日洞察 / 周报 | 11 次 / 10 份 / 3 份 |
| 内容时间跨度 | 发帖估算约 1 年（2025-08 → 2026-08） |
| 看板 / 摘要成本 | 自包含 html ~1.5MB / `claude -p` 无 API key 账单 |

开箱路径：默认 HN+RSS，5 分钟出第一版看板。

---

## 何时用这个 skill

**触发**：用户想「抓某社区/子版块/HN/RSS/GitHub 的精华帖做日报或看板」「定期爬取并汇总某社区在聊什么」
「给某主题搭个热帖看板」「monitor / track / digest a community」，或想给这套流水线**加数据源 / 排定时 / 排障**。

**不是**：一次性抓一个网页、单篇文章总结、通用网络搜索——那些用基础工具即可。本 skill 建的是
**可每日增量运行、会沉淀去重的长期管道**，值得脚手架化。

---

## 它做什么（编排器 + 适配器架构）

```
fetch.py (编排器,按 config.ENABLED_SOURCES 跑各源)        data/
   ├─ fetch_hn.py     ┐  Hacker News (免key)                raw/raw_<源>_<日期>.json  每源当日抓取
   ├─ fetch_rss.py    │  RSS/Atom (stdlib)                   posts.jsonl               累积唯一真源(按id去重)
   ├─ fetch_github.py ├─ 统一记录结构 ─→ pipeline_common ─→  seen_ids.json             去重台账(仅摘要成功者)
   ├─ fetch_reddit.py │  (相关性/僵尸过滤·去重·写raw·趋势)   run_stats.jsonl           每次运行趋势(看板小图)
   └─ fetch_<你的源>  ┘                                      insights/insight_<日期>.json 每日洞察
        │
   summarize.py  → claude -p 深度摘要+打标 (module / summary①②③ / keywords / tags) → posts.jsonl
   prune.py      → 淘汰旧帖 (帖龄/热度；无热度源按发布日)，防库无限膨胀
   insights.py   → 跨帖合成 (概述 / 聚类挂关联帖 / 痛点 / 趋势 / 落地启示)
   render.py     → out/digest_<日期>.md  +  out/dashboard.html (自包含可交互看板)
   publish.py    → GitHub / GitLab Pages (可选)      push.py → webhook / 飞书卡片 (可选)
   run.sh        → 串起全流程 + 运行锁 + 陈旧锁自动清 + 时间预算
```

**关键设计**：抓取拆成「编排器 + 各源适配器」，各适配器只产出**统一记录结构**；
其后 summarize/prune/insights/render/push **完全源无关**，靠记录里的 `source` 字段贯通。
接新平台 = 只写一个 `fetch_<source>.py`（见 `references/adapters.md`）。

---

## 文件结构

```
community-highlights-crawler/
├── SKILL.md                     # ← 你在读的这个：触发 + 架构 + 实例化 + 规则
├── README.md · LICENSE(MIT)
├── template/                    # 可运行流水线模板（复制它 = 一个实例）
│   ├── config.py                #   ★ 唯一需要改的文件（主题/源/查询/词表）
│   ├── fetch.py + fetch_*.py    #   编排器 + 各源适配器
│   ├── pipeline_common.py       #   源无关的过滤/去重/写raw/趋势
│   ├── summarize.py insights.py prune.py render.py publish.py push.py
│   ├── envcfg.py .env.example   #   项目本地凭证（发布/推送用）
│   └── run.sh requirements.txt README.md
├── references/                  # 按需深读
│   ├── adapters.md              #   适配器契约 + 如何新增数据源
│   ├── operations.md            #   运维规则（超时/锁/去重/热度/backfill）★
│   ├── scheduling.md            #   定时：launchd / cron / systemd
│   └── publishing.md            #   发布(Pages) 与推送(webhook/飞书)
├── examples/ai-agents/config.py # 一份填好词表的主题实例
└── scripts/new_pipeline.sh      # 脚手架：从 template 复制出新实例
```

---

## 为新社区实例化（6 步）

| 步 | 做什么 | 命令 / 改哪里 |
|---|---|---|
| 1 | 拷一个实例 | `bash scripts/new_pipeline.sh ~/my-digest`（套主题示例：末尾加 `ai-agents`） |
| 2 | 定主题措辞 | `config.py`：`PROJECT_TITLE` / `SUMMARY_DOMAIN` / `INSIGHT_FOCUS`（喂 LLM + 看板文案） |
| 3 | 定分类维度 | `config.py`：`MODULES`（摘要时 LLM 从中选、看板按此筛选统计） |
| 4 | 选源 + 写查询 | `ENABLED_SOURCES` + `HN_QUERIES`/`RSS_FEEDS`/`GITHUB_QUERIES`/`THEME_QUERIES` |
| 5 | 填相关性词表 | `RELEVANCE_LEXICON`（放几个强信号词提信噪比；留空=不过滤）；歧义词进 `NEGATIVE_TERMS` |
| 6 | 跑 | `cd ~/my-digest && bash run.sh` → 自动产出并打开 `out/dashboard.html` |

在线看板 / IM 推送 / 定时另见 `references/publishing.md`、`references/scheduling.md`。
单步调试：`python3 fetch.py`、`python3 summarize.py --date <日期>`、`push.py --dry-run`、`prune.py --dry-run`。

---

## 数据源

| 源 | 依赖 | 说明 |
|---|---|---|
| `hn` | 无（stdlib） | Hacker News Algolia API，免 key。**默认源** |
| `rss` | 无（stdlib） | 通用 RSS/Atom；无互动数据→heat=0（按无热度源处理）。**默认源** |
| `github` | `requests` | REST search，高星仓库当精华帖；token 放 `.env` 的 `GITHUB_TOKEN`（可选，匿名亦可） |
| `reddit` | AnySearch CLI | 绕过 reddit 403；含发帖时间反推。**可选**（缺依赖优雅跳过） |
| `web` | AnySearch CLI | `site:<域>` 通用站点搜索。**可选** |

默认 `ENABLED_SOURCES=["hn","rss"]`，任何人 clone 下来即可跑通。

---

## 摘要引擎

默认用 headless **`claude -p --output-format json`**：复用本机 Claude 登录态，**无需 API key**——
最省事路径。也可换 Anthropic API（`ANTHROPIC_API_KEY`），见 `references/operations.md` §9。

---

## 必须知道的规则（用故障换来的，别在没读懂前删改）

细节全在 `references/operations.md`。最关键几条：

- **`claude -p` 三道安全阀**：超时→返回哨兵、整批留待下次、**绝不二分**（分裂救不了卡顿端点，
  只会指数级爆炸）；解析失败最多二分一层；全局 `SUMMARY_BUDGET_SEC` 预算兜底。insights 用独立更长超时。
- **运行锁 + 陈旧锁(>3h)自动清**：防并发，也防某次卡死后永久阻塞后续定时任务。
- **去重命名空间 `source:id`**：跨源 id 不撞车；仅摘要成功者入 `seen_ids`；prune 删帖**不动 seen_ids**（否则被删帖会被重抓）。
- **跨源热度归一化**：各源热度尺度不同，看板按"源内百分位 `heat_norm`"排序才公平。
- **无热度源**（RSS/站点搜索，heat=0）：不做热度过滤/清理，仅相关性把关、按发布日清；看板里按来源筛或按时间排序看。
- **相关性三层**：负面词 > 频道白/黑名单 > 反垃圾 > 强信号词；词表留空=不过滤；同形歧义靠负面词收敛。

---

## 参考文档（按需读）

| 文件 | 何时读 |
|---|---|
| `references/adapters.md` | 要**接新数据源**时——统一记录结构（契约）+ 3 步接入 |
| `references/operations.md` | 排障、或改摘要/清理逻辑前——全部运维规则 + 换引擎 |
| `references/scheduling.md` | 要**排定时**——macOS launchd / Linux cron / systemd timer |
| `references/publishing.md` | 要**在线看板 / IM 推送**——GitHub/GitLab Pages · webhook/飞书 |
| `examples/ai-agents/config.py` | 想看一份填好词表的完整主题配置示例 |
| `template/README.md` | 实例级快速上手 |

---

## 安装（给别人用）

```bash
git clone <repo-url> ~/.claude/skills/community-highlights-crawler
```

装好后在 Claude Code 里说「给 X 社区搭个精华帖看板/日报」，Claude 会读本 SKILL.md 并按上面 6 步实例化。

---
name: ai-intel-radar
description: |
  Use when the user wants to track / monitor / crawl what AI products, competitors, or
  capabilities are doing across communities, platforms, papers, and GitHub — turning the
  best/most-discussed items into a daily digest, an interactive dashboard, and a weekly report.
  Two built-in direction presets (switch config.TRACK): "ai-trading" (AI量化 / 智能交易 /
  Agentic trading / 量化工具) and "ai-consumer" (AI 助手 / AI 工具 / C 端 AI 功能 / AI 金融助手 /
  金融 Agent). Sources per track are configurable: Reddit · X · GitHub · arXiv · TradingView ·
  QuantConnect · 小红书 · CSDN · (Discord, advanced).
  Trigger phrases: "追踪 AI 竞品/竞对动向", "AI 竞品情报雷达", "看某类 AI 产品社区在聊什么",
  "AI 量化社区动向", "C 端 AI 助手竞品监控", "track what AI competitors are shipping",
  "AI capability radar", "monitor AI trading community". Also use when adding a data source to,
  or operating / scheduling / debugging, such a radar.
  Pipeline: multi-source fetch → filter/dedup → claude -p deep summaries → prune → cross-post
  insights → interactive HTML dashboard → optional Pages publish + IM push → weekly report →
  scheduling. Free sources (Hacker News + arXiv + GitHub) run with no API key.
---

# AI Intel Radar · AI 竞品情报雷达

**专门追踪「AI 产品/能力在各社区·平台·论文·GitHub 上的动向」的流水线脚手架。**
多源抓取热帖/新论文/高星仓库 → LLM 深度摘要打标 → 去重沉淀 + 联合清理 → 跨帖洞察 →
可交互看板 + 每日推送 + 每周周报。

它不是通用爬虫：**内置两个方向预设**（切 `config.TRACK` 一行即可），把「抓哪些源 + 追哪个方向的 AI 能力 + 相关性词表」都打包好了：

- **`ai-trading`** —— AI 量化 / 智能交易 / Agentic trading / 量化工具
- **`ai-consumer`** —— AI 助手 / AI 工具 / C 端 AI 功能 / AI 金融助手 / 金融 Agent

可 config 调的三件事：**① 选哪个 TRACK ② 需要哪些源 ③ 追哪个方向（查询词 + 相关性词表）**。其余（去重/清理/摘要/洞察/看板/推送/周报）已内置。

---

## 实测

同架构已在一个 **AI 量化社区雷达**实例上无人值守跑约 19 天（说明撑得起真实规模；换 `TRACK` 即可复制到 C 端 AI 方向）：

| 指标 | 数值 |
|---|---|
| 数据源 | 7（Reddit · X · GitHub · arXiv · TradingView · QuantConnect） |
| 原始抓取 → 入库精华 | 4,538 → 1,083（去僵尸/跑题/重复） |
| LLM 深度摘要 | 983 篇（约 91%，①要点②讨论③结论 + 打标） |
| 自动运行 / 每日洞察 / 周报 | 11 次 / 10 份 / 3 份 |
| 内容时间跨度 | 发帖估算约 1 年（2025-08 → 2026-08） |
| 看板 / 摘要成本 | 自包含 html ~1.5MB / `claude -p` 无 API key 账单 |

免密路径：`hn + arxiv + github` 三源开箱即跑（无需任何 key），5 分钟出第一版看板。

---

## 何时用这个 skill

**触发**：用户想「追踪 AI 竞品/竞对在各平台的动向」「盯某类 AI 产品/能力社区在聊什么、出了什么新东西」
「AI 量化 / C 端 AI 助手 社区雷达」「track what AI competitors are shipping」，或想给这套雷达**加源 / 排定时 / 排障**。

**不是**：一次性抓一个网页、单篇总结、通用网络搜索——基础工具即可。本 skill 建的是**每日增量、会去重沉淀**的长期情报管道。

---

## 架构（编排器 + 适配器）

```
fetch.py (编排器,按 config.TRACK 的 sources)             data/
   ├─ fetch_hn / fetch_arxiv / fetch_github  ┐ 免密           raw/raw_<源>_<日期>.json  每源当日抓取
   ├─ fetch_reddit / fetch_x                 ├─ 统一记录 ─→   posts.jsonl               累积唯一真源(按id去重)
   ├─ fetch_web_search (tradingview/qc/       │  经 pipeline_   seen_ids.json             去重台账(仅摘要成功者)
   │                    xiaohongshu/csdn)     │  common 过滤    run_stats.jsonl           每次运行趋势
   └─ fetch_discord (进阶,需bot)             ┘  /去重/趋势     insights/…                每日洞察 + weekly/ 周报
        │
   summarize.py  → claude -p 深度摘要+打标 (module / summary①②③ / keywords / tags)
   prune.py      → 联合清理：之前沉淀过的(seen)不重抓；旧帖按 热度 & 发帖时间 淘汰；无热度源按发布日
   insights.py   → 跨帖合成 (概述 / 聚类挂关联帖 / 痛点 / 趋势 / 落地启示)
   render.py     → out/digest_<日期>.md + out/dashboard.html (自包含可交互看板)
   publish.py    → GitHub / GitLab Pages (可选)   push.py → webhook / 飞书卡片 (可选)
   weekly_report.py → 汇总一周洞察→claude 合成→飞书/webhook 周报 (run_weekly.sh)
```

抓取后各阶段**源无关**，靠记录里的 `source` 字段贯通。接新源只写一个 `fetch_<source>.py`（见 `references/adapters.md`）。

---

## 文件结构

```
ai-intel-radar/
├── SKILL.md                     # ← 触发 + 定位 + 实测 + 架构 + 实例化 + 规则
├── README.md · LICENSE(MIT)
├── template/                    # 可运行雷达模板（复制它 = 一个实例）
│   ├── config.py                #   ★ 唯一需要改的文件：TRACK 预设 + 各源查询 + 词表
│   ├── fetch.py + fetch_*.py    #   编排器 + 各源适配器（hn/arxiv/github/reddit/x/web/discord）
│   ├── pipeline_common.py       #   源无关的过滤/去重/写raw/趋势
│   ├── summarize insights prune render publish push  weekly_report
│   ├── envcfg.py .env.example   #   项目本地凭证（发布/推送/discord）
│   └── run.sh run_weekly.sh requirements.txt README.md
├── references/                  # 按需深读：adapters / operations / scheduling / publishing
└── scripts/new_pipeline.sh      # 脚手架：从 template 复制出新实例（可指定 TRACK）
```

---

## 为新方向实例化（5 步）

| 步 | 做什么 | 命令 / 改哪里 |
|---|---|---|
| 1 | 拷一个实例并选方向 | `bash scripts/new_pipeline.sh ~/my-radar ai-trading`（或 `ai-consumer`） |
| 2 | 确认/微调 TRACK | `config.py` 顶部 `TRACK="ai-trading"`；两个预设的措辞/分类/源都已配好 |
| 3 | 挑源 | 预设 `sources`：免密核心 `hn/arxiv/github` 直接可用；`reddit/x/tradingview/quantconnect/小红书/csdn` 需 AnySearch CLI；`discord` 需 bot（进阶） |
| 4 | 调查询 + 词表 | 预设里的 `*_queries`（追哪个 AI 能力方向）+ `lexicon`（相关性把关）+ `negative`（消歧义） |
| 5 | 跑 | `cd ~/my-radar && bash run.sh` → 产出并打开 `out/dashboard.html`；周报 `bash run_weekly.sh` |

在线看板 / IM 推送 / 定时见 `references/publishing.md`、`references/scheduling.md`。
单步调试：`python3 fetch_arxiv.py`（免密单跑）、`summarize.py --date <日期>`、`push.py --dry-run`、`prune.py --dry-run`。

---

## 数据源（分级）

| 源 | 依赖 | 说明 |
|---|---|---|
| `hn` · `arxiv` · `github` | 无（github token 可选） | **免密核心**，开箱即跑 |
| `reddit` · `x` | AnySearch CLI | 社交热帖，带真实互动数据；缺依赖优雅跳过 |
| `tradingview` · `quantconnect` · `xiaohongshu` · `csdn` | AnySearch CLI | `site:` 站点搜索，无互动数据（NO_HEAT，仅相关性把关） |
| `discord` | bot token | **进阶**，预留接口 stub，需自建 bot（见 `fetch_discord.py`） |

---

## 必须知道的规则（用故障换来的，别在没读懂前删改）

细节全在 `references/operations.md`。最关键几条：

- **`claude -p` 三道安全阀**：超时→哨兵、整批留待下次、**绝不二分**（分裂救不了卡顿端点，只会指数爆炸）；解析失败最多二分一层；全局 `SUMMARY_BUDGET_SEC` 预算兜底。
- **去重沉淀 + 联合清理**：`source:id` 命名空间去重，**之前沉淀过的（摘要成功入 `seen`）不再重抓**；`prune.py` 按 (帖龄≥1年) 或 (半年且低热) 或 (heat<下限) 联合淘汰旧帖；无热度源（arXiv/RSS/站点搜索）按发布日清、绝不按热度误删。prune **不动 seen_ids**（否则被删帖被重抓）。
- **运行锁 + 陈旧锁(>3h)自动清**：防并发，防某次卡死永久阻塞后续定时。
- **跨源热度归一化**：各源热度尺度不同，看板按"源内百分位"排序才公平。
- **相关性三层**：负面词 > 频道白/黑名单 > 反垃圾(X) > 强信号词；同形歧义（quant→量化 vs 模型量化；agent→AI vs 保险经纪）靠 `negative` 收敛。

---

## 参考文档（按需读）

| 文件 | 何时读 |
|---|---|
| `references/adapters.md` | 要**接新数据源**——统一记录结构（契约）+ 3 步接入 + 内置源清单 |
| `references/operations.md` | 排障、或改摘要/清理逻辑前——全部运维规则 + 换引擎 |
| `references/scheduling.md` | 要**排定时**——主流水线 + 周报（launchd / cron / systemd） |
| `references/publishing.md` | 要**在线看板 / IM 推送**——GitHub/GitLab Pages · webhook/飞书 |
| `template/README.md` | 实例级快速上手 |

---

## 安装（给别人用）

```bash
git clone https://github.com/Jiahuixxx/ai-intel-radar.git ~/.claude/skills/ai-intel-radar
```

装好后在 Claude Code 里说「帮我搭个 AI 量化/AI 助手 竞品情报雷达」，Claude 会读本 SKILL.md 并按上面 5 步实例化。

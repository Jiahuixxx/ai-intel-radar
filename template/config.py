# -*- coding: utf-8 -*-
"""
config.py —— 社区精华帖流水线 · 全局配置（唯一需要改的文件）。

所有可调项集中在此，fetch / summarize / prune / insights / render / publish / push 共享。
默认这份配置就能跑：抓 Hacker News + 两个 RSS 源，无需任何 API key / 外部依赖。
把它改成你自己的社区/信息源，即可为任意主题生成日报 + 可交互看板。

【最少要改这几处】
  1. PROJECT_TITLE / SUMMARY_DOMAIN / INSIGHT_FOCUS —— 主题措辞（喂给 LLM + 看板标题）
  2. MODULES                                        —— 你的内容分类维度
  3. ENABLED_SOURCES + 各源的 *_QUERIES / *_FEEDS   —— 抓哪里、搜什么
  4. RELEVANCE_LEXICON（可留空=不过滤）             —— 相关性把关词
"""
import os

# ---------------------------------------------------------------------------
# 路径（一般不用改）
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
LOG_DIR = os.path.join(DATA_DIR, "logs")
INSIGHTS_DIR = os.path.join(DATA_DIR, "insights")
OUT_DIR = os.path.join(BASE_DIR, "out")

POSTS_JSONL = os.path.join(DATA_DIR, "posts.jsonl")          # 唯一累积数据源（按 id 去重）
SEEN_IDS_JSON = os.path.join(DATA_DIR, "seen_ids.json")      # 去重台账（仅成功摘要者入账）
RUN_STATS_JSONL = os.path.join(DATA_DIR, "run_stats.jsonl")  # 每次运行趋势日志

# ---------------------------------------------------------------------------
# 主题措辞 —— 决定 LLM 摘要/洞察的口吻，以及看板文案。改成你的领域即可。
# ---------------------------------------------------------------------------
PROJECT_TITLE = "社区精华看板"                 # 看板 <h1>
SUMMARY_DOMAIN = "技术社区"                      # 喂给 LLM："你是<SUMMARY_DOMAIN>内容分析助手"
# 洞察卡里"落地启示"那一块的标题与视角（例：某产品团队可写"对我们产品路线的启示"）。
INSIGHT_FOCUS = "对你的目标（如产品方向 / 研究选题 / 内容选题）的启示"

# 你的内容分类维度（module）。摘要时 LLM 会从中选 1-2 个；看板按此做筛选与统计。
MODULES = ["深度好文", "工具/项目", "观点/趋势", "问题/踩坑"]

# ---------------------------------------------------------------------------
# 摘要引擎：headless Claude（复用本机 `claude` 登录态，无需 API key）
# 也可改用 Anthropic API，见 references/operations.md。
# ---------------------------------------------------------------------------
CLAUDE_BIN = "claude"
CLAUDE_MODEL = ""          # 置空=继承默认模型；省 token 可设 "claude-sonnet-4-6"

# ---------------------------------------------------------------------------
# 启用的数据源 & 展示名
#   默认 ["hn", "rss"]：零凭证、零外部依赖，任何人可直接跑通。
#   github：只需一个只读 token（放 .env 的 GITHUB_TOKEN，可选，匿名亦可但限流低）。
#   reddit / web_search：依赖本机 AnySearch CLI（可选），见 references/adapters.md。
# ---------------------------------------------------------------------------
ENABLED_SOURCES = ["hn", "rss"]

SOURCE_LABELS = {
    "hn": "Hacker News",
    "rss": "RSS",
    "github": "GitHub",
    "reddit": "Reddit",
    "web": "Web",
}

# 无互动数据的源（heat 恒为 0，不是"冷门"信号）→ 跳过热度过滤/清理，仅靠相关性把关。
NO_HEAT_SOURCES = ["rss"]

# ---------------------------------------------------------------------------
# 各源的查询 / 订阅配置
# ---------------------------------------------------------------------------
# Hacker News（Algolia API，无需 key）。(module, keyword)
HN_QUERIES = [
    ("工具/项目", "AI agent framework"),
    ("工具/项目", "open source LLM tool"),
    ("深度好文", "how we built"),
    ("观点/趋势", "AI coding assistant"),
    ("问题/踩坑", "lessons learned production"),
]
HN_MIN_POINTS = 20         # HN 分数下限（低于视为低热）

# RSS / Atom 订阅源（标题 / 链接 / 摘要 / 发布时间；无互动数据 → heat=0）
RSS_FEEDS = [
    ("观点/趋势", "https://hnrss.org/frontpage"),           # HN 头版 RSS（演示用，稳定）
    ("深度好文", "https://simonwillison.net/atom/everything/"),  # 一个高质量技术博客示例
]
RSS_MAX_ITEMS = 20         # 每个 feed 取最新 N 条

# GitHub（REST search；仓库当"精华帖"，star/fork 即热度）。(module, keyword)
GITHUB_QUERIES = [
    ("工具/项目", "AI agent framework"),
    ("工具/项目", "LLM application"),
]
GITHUB_MIN_STARS = 50
GITHUB_PER_PAGE = 10

# Reddit（可选，需 AnySearch CLI）。(module, keyword)
THEME_QUERIES = [
    ("深度好文", "best resources guide"),
    ("问题/踩坑", "common mistakes lessons"),
]
# Web 通用站点搜索（可选，需 AnySearch general）。site -> [(module, keyword), ...]
WEB_CFG = {
    # "example.com": [("观点/趋势", "your keyword")],
}

# AnySearch CLI（仅 reddit / web 源需要；默认源不依赖它）
ANYSEARCH_CLI = os.path.expanduser("~/.claude/skills/anysearch/scripts/anysearch_cli.py")
ANYSEARCH_DOMAIN = "social_media"
ANYSEARCH_SUB_DOMAIN = "social_media.social_media"
ANYSEARCH_MAX_RESULTS = 10

# reddit 频道白名单/黑名单（channel = 版块名，命中白名单直接判相关；黑名单直接剔除）
ALLOWLIST_SOURCES = ["reddit"]      # 哪些源启用"频道白名单"机制
CHANNEL_ALLOWLIST = set()           # 例：{"machinelearning", "programming"}
CHANNEL_BLOCKLIST = set()           # 例：{"某个跑题版块"}

# ---------------------------------------------------------------------------
# 相关性过滤（把无关帖挡在库外）
# ---------------------------------------------------------------------------
# 强信号词：标题/正文命中任一才放行。**留空 = 不做相关性过滤（默认，方便先跑起来）。**
# 你聚焦某主题时，填几个强信号词能显著提升信噪比。
RELEVANCE_LEXICON = []

# 负面词：命中任一直接剔除（优先级最高，消同形歧义/垃圾）。
NEGATIVE_TERMS = []

# 反垃圾：仅对 SPAM_SOURCES 内的源生效（如社交源的涨粉/荐单话术）。
SPAM_SOURCES = ["web"]
SPAM_TERMS = ["follow me", "link in bio", "giveaway", "dm me", "join my", "telegram"]

# ---------------------------------------------------------------------------
# 过滤阈值
# ---------------------------------------------------------------------------
HEAT_WEIGHTS = (1, 2)      # heat = score*1 + comments*2（保留"低赞高评论"的争议好帖）
MIN_HEAT = 20              # 通用热度下限
MIN_COMMENTS_FLOOR = 0     # 评论下限（reddit 用；0=不卡）
# 各源单独的热度下限（覆盖 MIN_HEAT）；未列出的源用 MIN_HEAT。
SOURCE_MIN_HEAT = {"hn": HN_MIN_POINTS, "reddit": 20}

# 抓取行为
QUERY_DELAY_SEC = 2        # query 间隔（缓解限流）
QUERY_RETRY = 1            # 失败重试次数

# 摘要行为（安全阀，详见 references/operations.md）
SUMMARY_BATCH = 8          # 每次 claude -p 处理的帖数
SUMMARY_RETRY = 1
CLAUDE_TIMEOUT_SEC = 180   # summarize 单批超时（健康调用 <60s）
SUMMARY_BUDGET_SEC = 1800  # summarize 全局时间预算(30min)，超出剩余帖留待下次，防跑飞
INSIGHTS_TIMEOUT_SEC = 300 # insights 单次大 prompt 超时（单独配，不被 summarize 短超时连累）

# 洞察
INSIGHTS_MIN_TODAY = 5     # 当日新增不足此数则并入全库分析，保证有料
INSIGHTS_MAX_POSTS = 25    # 洞察分析帖数封顶（取热度最高，控 prompt 规模，越小越不易超时）

# 渲染
KEYWORD_TOP_N = 30         # 关键词聚合展示数量

# ---------------------------------------------------------------------------
# 库存清理（prune.py）：淘汰旧帖，防 posts.jsonl 无限膨胀
#   规则：(帖龄≥半年 且 heat<PRUNE_HEAT_LOW) 或 (帖龄≥1年) 或 (heat<PRUNE_HEAT_MIN)
#   无热度源（NO_HEAT_SOURCES）：按发表日/入库日 ≥ PRUNE_NOHEAT_AGE_DAYS 清。
# ---------------------------------------------------------------------------
PRUNE_AGE_YEAR_DAYS = 365
PRUNE_AGE_HALF_DAYS = 182
PRUNE_HEAT_LOW = 10
PRUNE_HEAT_MIN = 5
PRUNE_NOHEAT_AGE_DAYS = 365

# ---------------------------------------------------------------------------
# 发布 / 推送目标（凭证从项目本地 .env 读，见 .env.example）
# ---------------------------------------------------------------------------
PUBLISH_TARGET = "none"    # none | github_pages | gitlab_pages
PUSH_PROVIDER = "none"     # none | webhook | feishu


def heat_score(score: int, comments: int) -> int:
    ws, wc = HEAT_WEIGHTS
    return int(score) * ws + int(comments) * wc


def github_heat(stars: int, forks: int) -> int:
    return int(stars) + 3 * int(forks)   # fork 权重更高（代表真实被使用）


def ensure_dirs() -> None:
    for d in (DATA_DIR, RAW_DIR, LOG_DIR, INSIGHTS_DIR, OUT_DIR):
        os.makedirs(d, exist_ok=True)

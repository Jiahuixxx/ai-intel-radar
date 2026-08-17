# -*- coding: utf-8 -*-
"""
config.py —— AI 竞品情报雷达 · 全局配置（唯一需要改的文件）。

这套流水线专门用于**追踪 AI 产品/能力在各社区·平台·论文·GitHub 上的动向**。
你要调的只有三件事：
  1. TRACK             —— 选一个内置方向预设（ai-trading / ai-consumer），或自定义第三个
  2. 预设里的 sources  —— 需要哪些源头（reddit/x/github/arxiv/tradingview/…）
  3. 预设里的 queries + lexicon —— 要爬哪个方向的 AI 能力（查询词 + 相关性把关词）

去重沉淀、联合清理、摘要、洞察、看板、发布、飞书推送、周报——都已内置，无需改。
"""
import os

# ===========================================================================
# 一、选方向：切换这一行即可（两个内置预设见下方 TRACKS）
# ===========================================================================
TRACK = "ai-trading"      # ai-trading | ai-consumer

# ===========================================================================
# 二、方向预设（每个预设打包：主题措辞 + 分类 + 启用源 + 各源查询 + 相关性词表）
#     想加第三个方向？照抄一个块改名即可（见文末「自定义 TRACK」）。
# ===========================================================================
TRACKS = {
    # ------------------------------------------------------------------ #
    # 方向 A：AI 量化 / AI trading / 智能交易 / Agentic trading / 量化工具
    #   源：reddit / X / TradingView / QuantConnect / GitHub / arXiv / (discord 进阶)
    # ------------------------------------------------------------------ #
    "ai-trading": {
        "title": "AI 量化情报雷达",
        "domain": "AI 量化 / 智能交易 / Agentic trading",
        "insight_focus": "对做 AI 量化产品/策略的启示",
        "modules": ["AI量化/策略", "Agentic交易", "量化工具/平台", "痛点/风险"],
        # 免密核心源 hn/arxiv/github 无需任何配置即可跑；reddit/x/tv/qc 需 AnySearch CLI
        "sources": ["hn", "arxiv", "github", "reddit", "x", "tradingview", "quantconnect"],
        # reddit 频道白名单：命中即判相关（绕过词表），提升这些高信噪版块的召回
        "reddit_allowlist": ["algotrading", "quant", "algorithmictrading", "quanttrading",
                             "quantfinance", "mltraders", "ai_trading", "reinforcementlearning"],
        "hn_queries": [
            ("AI量化/策略", "AI trading strategy"),
            ("Agentic交易", "agentic trading LLM agent"),
            ("量化工具/平台", "algorithmic trading framework backtesting"),
            ("痛点/风险", "algo trading overfitting live trading"),
        ],
        "rss_feeds": [],
        "github_queries": [
            ("AI量化/策略", "machine learning trading"),
            ("Agentic交易", "LLM trading agent"),
            ("量化工具/平台", "backtesting framework engine"),
            ("痛点/风险", "reinforcement learning trading"),
        ],
        "reddit_queries": [
            ("AI量化/策略", "AI LLM machine learning trading strategy"),
            ("Agentic交易", "AI agent autonomous trading experiment"),
            ("量化工具/平台", "algo trading platform backtesting tool broker API"),
            ("痛点/风险", "why algo trading hard overfitting losing money"),
        ],
        "x_queries": [
            ("AI量化/策略", "AI trading bot alpha"),
            ("Agentic交易", "LLM trading agent autonomous"),
            ("量化工具/平台", "python backtesting quant framework"),
            ("痛点/风险", "quant strategy alpha decay overfitting"),
        ],
        "arxiv_queries": [
            ("AI量化/策略", 'cat:q-fin.TR AND (abs:"reinforcement learning" OR abs:"deep learning" OR abs:"machine learning")'),
            ("Agentic交易", '(abs:"multi-agent" OR abs:"agentic" OR abs:"LLM agent") AND (abs:trading OR abs:"stock market" OR abs:financial)'),
            ("量化工具/平台", '(abs:backtesting OR abs:"limit order book" OR abs:"trading system") AND (cat:q-fin.TR OR cat:q-fin.CP)'),
            ("AI量化/策略", '(abs:"large language model" OR abs:"LLM") AND (abs:trading OR abs:financial OR abs:portfolio)'),
        ],
        "web_cfg": {   # AnySearch general `site:<域>` 搜索；无互动数据（NO_HEAT）。{源名:{site,queries}}
            "tradingview": {"site": "tradingview.com/scripts", "queries": [
                ("量化工具/平台", "strategy backtest results"), ("AI量化/策略", "AI machine learning strategy")]},
            "quantconnect": {"site": "quantconnect.com/forum", "queries": [
                ("量化工具/平台", "LEAN backtesting data"), ("Agentic交易", "machine learning trading algorithm")]},
        },
        "lexicon": [
            "algo trading", "algorithmic trading", "quant", "quantitative", "systematic trading",
            "trading strategy", "trading bot", "trading agent", "agentic trading", "ai trading",
            "backtest", "backtesting", "sharpe", "drawdown", "mean reversion", "momentum",
            "statistical arbitrage", "market making", "machine learning", "deep learning",
            "reinforcement learning", "llm trading", "autonomous trading", "quantconnect",
            "backtrader", "vectorbt", "freqtrade", "alpha", "order book", "market microstructure",
        ],
        "negative": [
            "quantization", "quantize", "quantized", "kv cache", "kv-cache",
            "$qnt", "quant network", "qnt price", "quant coin", "quant token",
        ],
    },

    # ------------------------------------------------------------------ #
    # 方向 B：AI 助手 / AI 工具 / AI 伴随 / C 端 AI 功能 / AI 金融助手 / 金融 Agent
    #   源：reddit / X / GitHub / arXiv / 小红书 / CSDN / (discord 进阶)
    # ------------------------------------------------------------------ #
    "ai-consumer": {
        "title": "C 端 AI 产品情报雷达",
        "domain": "面向 C 端的 AI 助手 / AI 工具 / AI 金融助手",
        "insight_focus": "对做 C 端 AI 助手/金融 Agent 产品的启示",
        "modules": ["AI助手/工具", "C端AI功能", "AI金融/Agent", "痛点/需求"],
        "sources": ["hn", "rss", "arxiv", "github", "reddit", "x", "xiaohongshu", "csdn"],
        "reddit_allowlist": ["artificial", "artificialintelligence", "machinelearning", "localllama",
                             "singularity", "openai", "chatgpt", "chatgptcoding", "aiassistants"],
        "hn_queries": [
            ("AI助手/工具", "AI assistant app"),
            ("C端AI功能", "AI copilot consumer product"),
            ("AI金融/Agent", "AI financial assistant agent"),
            ("痛点/需求", "AI chatbot limitations problems"),
        ],
        "rss_feeds": [
            ("C端AI功能", "https://simonwillison.net/atom/everything/"),
        ],
        "github_queries": [
            ("AI助手/工具", "AI assistant app"),
            ("AI金融/Agent", "financial AI agent"),
            ("C端AI功能", "LLM chatbot application"),
        ],
        "reddit_queries": [
            ("AI助手/工具", "best AI assistant app daily use"),
            ("AI金融/Agent", "AI financial assistant robo advisor"),
            ("痛点/需求", "AI assistant frustrating limitations"),
        ],
        "x_queries": [
            ("AI助手/工具", "AI assistant copilot launch"),
            ("AI金融/Agent", "AI financial agent fintech"),
            ("C端AI功能", "consumer AI app feature"),
        ],
        "arxiv_queries": [
            ("AI助手/工具", '(abs:"LLM agent" OR abs:"personal assistant" OR abs:"conversational agent") AND (abs:user OR abs:application)'),
            ("AI金融/Agent", '(abs:"financial" OR abs:"finance") AND (abs:"large language model" OR abs:"LLM agent" OR abs:"advisor")'),
        ],
        "web_cfg": {   # {源名:{site,queries}}
            "xiaohongshu": {"site": "xiaohongshu.com", "queries": [
                ("C端AI功能", "AI 助手 工具 推荐"), ("AI金融/Agent", "AI 理财 助手")]},
            "csdn": {"site": "csdn.net", "queries": [
                ("AI助手/工具", "AI agent 应用 实践"), ("AI金融/Agent", "金融 大模型 agent")]},
        },
        "lexicon": [
            "ai assistant", "ai copilot", "copilot", "ai agent", "llm agent", "chatbot",
            "ai app", "ai companion", "assistant app", "personal assistant", "voice assistant",
            "rag", "agentic", "financial assistant", "robo advisor", "robo-advisor",
            "fintech", "金融助手", "ai 助手", "ai 理财", "智能助手", "大模型应用",
        ],
        "negative": [
            "real estate agent", "insurance agent", "travel agent", "free agent",
        ],
    },
}

# ===========================================================================
# 三、把选中的预设摊到模块级变量（下面这些被各脚本读取，一般不用动）
# ===========================================================================
_T = TRACKS[TRACK]
PROJECT_TITLE = _T["title"]
SUMMARY_DOMAIN = _T["domain"]
INSIGHT_FOCUS = _T["insight_focus"]
MODULES = _T["modules"]
ENABLED_SOURCES = _T["sources"]
HN_QUERIES = _T.get("hn_queries", [])
RSS_FEEDS = _T.get("rss_feeds", [])
GITHUB_QUERIES = _T.get("github_queries", [])
THEME_QUERIES = _T.get("reddit_queries", [])     # reddit 适配器读 THEME_QUERIES
X_QUERIES = _T.get("x_queries", [])
ARXIV_QUERIES = _T.get("arxiv_queries", [])
WEB_CFG = _T.get("web_cfg", {})
RELEVANCE_LEXICON = _T.get("lexicon", [])
NEGATIVE_TERMS = _T.get("negative", [])

# ===========================================================================
# 四、共享配置（与方向无关，一般不用动）
# ===========================================================================
# --- 路径 ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
LOG_DIR = os.path.join(DATA_DIR, "logs")
INSIGHTS_DIR = os.path.join(DATA_DIR, "insights")
WEEKLY_DIR = os.path.join(INSIGHTS_DIR, "weekly")
OUT_DIR = os.path.join(BASE_DIR, "out")
POSTS_JSONL = os.path.join(DATA_DIR, "posts.jsonl")
SEEN_IDS_JSON = os.path.join(DATA_DIR, "seen_ids.json")
RUN_STATS_JSONL = os.path.join(DATA_DIR, "run_stats.jsonl")

# --- 摘要引擎（summarize/insights/weekly 共用；见 llm.py）---
#   claude_cli    : headless `claude -p`，复用本机 Claude 登录态，**无需 API key**（默认）
#   anthropic_api : Anthropic Messages API，填 .env 的 ANTHROPIC_API_KEY（适合没装 claude CLI / 别的 agent）
ENGINE = "claude_cli"          # claude_cli | anthropic_api
CLAUDE_BIN = "claude"
CLAUDE_MODEL = ""              # 置空=引擎默认；claude_cli 继承登录默认模型，anthropic_api 用下方 ANTHROPIC_MODEL
ANTHROPIC_MODEL = "claude-sonnet-4-6"    # ENGINE=anthropic_api 且 CLAUDE_MODEL 为空时使用
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_MAX_TOKENS = 4096

# --- 源展示名 ---
SOURCE_LABELS = {
    "hn": "Hacker News", "rss": "RSS", "github": "GitHub", "reddit": "Reddit",
    "x": "X/Twitter", "arxiv": "arXiv", "tradingview": "TradingView",
    "quantconnect": "QuantConnect", "xiaohongshu": "小红书", "csdn": "CSDN",
    "discord": "Discord",
}
# 无互动数据的源（heat 恒 0）：arxiv + rss + discord + 所有 WEB_CFG 站点 → 跳过热度过滤/清理，仅相关性把关
NO_HEAT_SOURCES = ["arxiv", "rss", "discord"] + list(WEB_CFG.keys())

# --- AnySearch CLI（reddit/x/web 站点搜索需要；hn/arxiv/github 免密不需要）---
ANYSEARCH_CLI = os.path.expanduser("~/.claude/skills/anysearch/scripts/anysearch_cli.py")
ANYSEARCH_DOMAIN = "social_media"
ANYSEARCH_SUB_DOMAIN = "social_media.social_media"
ANYSEARCH_MAX_RESULTS = 10

# --- arXiv API（免密）---
ARXIV_API = "http://export.arxiv.org/api/query"
ARXIV_MAX_RESULTS = 12
ARXIV_DELAY_SEC = 3

# --- HN / GitHub / RSS ---
HN_MIN_POINTS = 20
GITHUB_MIN_STARS = 30
GITHUB_PER_PAGE = 10
RSS_MAX_ITEMS = 20

# --- X/Twitter 热度 & 反垃圾 ---
X_MIN_HEAT = 60
X_MIN_VIEWS = 1000
X_SPAM_TERMS = [
    "comment the", "like and repost", "rt & follow", "drop a ", "i'll dm", "dm me",
    "giving away", "giveaway", "follow me", "link in bio", "join my", "telegram",
    "signals group", "guaranteed", "100x", "1000x", "financial freedom",
]

def x_heat(likes, retweets, replies, bookmarks, views):
    return int(likes) + 2 * int(retweets) + 2 * int(replies) + int(bookmarks) + int(views) // 1000

# --- 频道白/黑名单（reddit）+ 反垃圾源 ---
ALLOWLIST_SOURCES = ["reddit"]
CHANNEL_ALLOWLIST = set(_T.get("reddit_allowlist", []))   # 从当前 TRACK 预设取
CHANNEL_BLOCKLIST = set()
SPAM_SOURCES = ["x"]
SPAM_TERMS = X_SPAM_TERMS

# --- 过滤阈值 ---
HEAT_WEIGHTS = (1, 2)          # heat = score + 2*comments
MIN_HEAT = 20
MIN_COMMENTS_FLOOR = 2     # reddit 评论下限：保证有讨论可摘要，剔除零讨论水帖（原项目=3）
SOURCE_MIN_HEAT = {"hn": HN_MIN_POINTS, "reddit": 20, "x": X_MIN_HEAT}
SOURCE_MIN_VIEWS = {"x": X_MIN_VIEWS}   # 浏览量下限（仅对有 views 的源）

QUERY_DELAY_SEC = 2
QUERY_RETRY = 1

# --- 摘要行为（安全阀，见 references/operations.md）---
SUMMARY_BATCH = 5          # 每次调用处理的帖数（调小=输出更短、更不易被截断/解析失败；见 operations.md §8）
SUMMARY_RETRY = 1
CLAUDE_TIMEOUT_SEC = 180
SUMMARY_BUDGET_SEC = 1800
INSIGHTS_TIMEOUT_SEC = 300
INSIGHTS_MIN_TODAY = 5
INSIGHTS_MAX_POSTS = 25
KEYWORD_TOP_N = 30

# --- 库存联合清理（prune.py）---
PRUNE_AGE_YEAR_DAYS = 365
PRUNE_AGE_HALF_DAYS = 182
PRUNE_HEAT_LOW = 10
PRUNE_HEAT_MIN = 5
PRUNE_NOHEAT_AGE_DAYS = 365

# --- 周报（weekly_report.py）---
WEEKLY_WINDOW_DAYS = 7
WEEKLY_TIMEOUT_SEC = 300

# --- 发布 / 推送目标（凭证从 .env 读）---
PUBLISH_TARGET = "none"    # none | github_pages | gitlab_pages
PUSH_PROVIDER = "none"     # none | webhook | feishu


def heat_score(score, comments):
    ws, wc = HEAT_WEIGHTS
    return int(score) * ws + int(comments) * wc


def github_heat(stars, forks):
    return int(stars) + 3 * int(forks)


def ensure_dirs():
    for d in (DATA_DIR, RAW_DIR, LOG_DIR, INSIGHTS_DIR, WEEKLY_DIR, OUT_DIR):
        os.makedirs(d, exist_ok=True)


# ===========================================================================
# 自定义 TRACK：想追第三个方向（如「AI 编程助手」「AI 医疗」），照抄一个预设块改名，
# 再把 TRACK 指向它即可。每个预设至少要有 title/domain/insight_focus/modules/sources/lexicon，
# 以及所启用源对应的 *_queries（hn_queries/x_queries/arxiv_queries/web_cfg…）。
# ===========================================================================

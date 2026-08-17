# -*- coding: utf-8 -*-
"""
示例配置：追踪「AI Agents / LLM 开发者」社区精华（HN + RSS + GitHub）。

用法：把本文件覆盖到你的实例目录，改成 config.py 即可：
    cp examples/ai-agents/config.py <你的实例目录>/config.py
它演示了如何定制主题措辞、分类、多源查询、以及**填相关性词表**提升信噪比。
字段含义与完整注释见 template/config.py。
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
LOG_DIR = os.path.join(DATA_DIR, "logs")
INSIGHTS_DIR = os.path.join(DATA_DIR, "insights")
OUT_DIR = os.path.join(BASE_DIR, "out")
POSTS_JSONL = os.path.join(DATA_DIR, "posts.jsonl")
SEEN_IDS_JSON = os.path.join(DATA_DIR, "seen_ids.json")
RUN_STATS_JSONL = os.path.join(DATA_DIR, "run_stats.jsonl")

CLAUDE_BIN = "claude"
CLAUDE_MODEL = ""

# ---- 主题措辞 ----
PROJECT_TITLE = "AI Agents 社区精华看板"
SUMMARY_DOMAIN = "AI Agent / LLM 应用开发"
INSIGHT_FOCUS = "对构建 AI Agent 产品的启示"
MODULES = ["框架/工具", "工程实践", "观点/趋势", "问题/踩坑"]

# ---- 源 ----
ENABLED_SOURCES = ["hn", "rss", "github"]   # github 需 .env 的 GITHUB_TOKEN（匿名亦可）
SOURCE_LABELS = {"hn": "Hacker News", "rss": "RSS", "github": "GitHub", "reddit": "Reddit", "web": "Web"}
NO_HEAT_SOURCES = ["rss"]

HN_QUERIES = [
    ("框架/工具", "AI agent framework"),
    ("框架/工具", "LLM orchestration tool"),
    ("工程实践", "building LLM agents production"),
    ("观点/趋势", "agentic workflow"),
    ("问题/踩坑", "LLM agent reliability failure"),
]
HN_MIN_POINTS = 20

RSS_FEEDS = [
    ("观点/趋势", "https://hnrss.org/newest?q=AI+agent"),
    ("深度好文", "https://simonwillison.net/atom/everything/"),
]
RSS_MAX_ITEMS = 20

GITHUB_QUERIES = [
    ("框架/工具", "AI agent framework"),
    ("框架/工具", "LLM agent orchestration"),
    ("工程实践", "retrieval augmented generation"),
]
GITHUB_MIN_STARS = 100
GITHUB_PER_PAGE = 10

THEME_QUERIES = []          # 未启用 reddit
WEB_CFG = {}
ANYSEARCH_CLI = os.path.expanduser("~/.claude/skills/anysearch/scripts/anysearch_cli.py")
ANYSEARCH_DOMAIN = "social_media"
ANYSEARCH_SUB_DOMAIN = "social_media.social_media"
ANYSEARCH_MAX_RESULTS = 10
ALLOWLIST_SOURCES = ["reddit"]
CHANNEL_ALLOWLIST = set()
CHANNEL_BLOCKLIST = set()

# ---- 相关性把关（示例：聚焦 AI agent / LLM，剔除泛 AI 噪声）----
RELEVANCE_LEXICON = [
    "agent", "agents", "agentic", "llm", "large language model", "rag",
    "retrieval augmented", "tool use", "function calling", "mcp",
    "orchestration", "multi-agent", "autonomous", "prompt", "fine-tun",
    "claude", "gpt", "openai", "anthropic", "langchain", "llamaindex",
]
NEGATIVE_TERMS = ["real estate agent", "insurance agent", "travel agent", "free agent"]
SPAM_SOURCES = ["web"]
SPAM_TERMS = ["follow me", "link in bio", "giveaway", "dm me", "join my", "telegram"]

HEAT_WEIGHTS = (1, 2)
MIN_HEAT = 20
MIN_COMMENTS_FLOOR = 0
SOURCE_MIN_HEAT = {"hn": HN_MIN_POINTS, "reddit": 20}
QUERY_DELAY_SEC = 2
QUERY_RETRY = 1

SUMMARY_BATCH = 8
SUMMARY_RETRY = 1
CLAUDE_TIMEOUT_SEC = 180
SUMMARY_BUDGET_SEC = 1800
INSIGHTS_TIMEOUT_SEC = 300
INSIGHTS_MIN_TODAY = 5
INSIGHTS_MAX_POSTS = 25
KEYWORD_TOP_N = 30

PRUNE_AGE_YEAR_DAYS = 365
PRUNE_AGE_HALF_DAYS = 182
PRUNE_HEAT_LOW = 10
PRUNE_HEAT_MIN = 5
PRUNE_NOHEAT_AGE_DAYS = 365

PUBLISH_TARGET = "none"
PUSH_PROVIDER = "none"


def heat_score(score, comments):
    ws, wc = HEAT_WEIGHTS
    return int(score) * ws + int(comments) * wc


def github_heat(stars, forks):
    return int(stars) + 3 * int(forks)


def ensure_dirs():
    for d in (DATA_DIR, RAW_DIR, LOG_DIR, INSIGHTS_DIR, OUT_DIR):
        os.makedirs(d, exist_ok=True)

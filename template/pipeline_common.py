# -*- coding: utf-8 -*-
"""
pipeline_common.py —— 多源共享件（平台无关）。

各平台适配器（fetch_hn / fetch_rss / …）负责「抓取+解析」，输出**统一结构**的帖子 dict：

  {
    "id": str,               # 源内唯一 id
    "source": str,           # 源名（对应 config.SOURCE_LABELS 的 key）
    "title": str,
    "url": str,
    "channel": str,          # 频道/分区/来源细分（如 subreddit、feed 名）；无则空串
    "author": str,
    "score": int,            # 赞/点数（无则 0）
    "comments": int,         # 评论/回复数（无则 0）
    "heat": int,             # 热度分（无互动数据的源填 0）
    "created_est": str|None, # 发布日期 "YYYY-MM-DD"（能拿到就填真实值）
    "body": str,             # 正文/摘要
    "comments_text": str,    # 评论区文本（无则空串）
    "engagement": dict,      # 原始平台指标（自由字段，喂给摘要/看板展示）
    "query_modules": [str],  # 命中的分类
    "query_keywords": [str], # 命中的查询词
  }

本模块提供共享的：去重台账、相关性/僵尸过滤（按 source 参数化）、写 raw、记趋势日志。
过滤规则**全部由 config 驱动**，不含任何领域硬编码——换主题只改 config 即可。
"""
import json
import os
from collections import Counter
from datetime import datetime

import config as C


# --- 去重台账（按 "source:id" 命名空间，避免跨平台 id 撞车）------------------
def seen_key(source: str, pid: str) -> str:
    return f"{source}:{pid}"


def load_seen() -> set:
    try:
        with open(C.SEEN_IDS_JSON, encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


# --- 过滤（source 感知，规则来自 config）-------------------------------------
def _haystack(post: dict) -> str:
    eng = post.get("engagement", {}) or {}
    topics = " ".join(eng.get("topics", []) or []) if isinstance(eng, dict) else ""
    return (post.get("title", "") + " " + post.get("body", "") + " " + topics).lower()


def is_relevant(post: dict, source: str) -> bool:
    hay = _haystack(post)
    # 1) 负面词最高优先级
    if any(neg in hay for neg in C.NEGATIVE_TERMS):
        return False
    # 2) 频道白名单/黑名单（仅对启用该机制的源，如 reddit）
    if source in getattr(C, "ALLOWLIST_SOURCES", []):
        ch = (post.get("channel", "") or "").lower()
        if ch in C.CHANNEL_BLOCKLIST:
            return False
        if ch in C.CHANNEL_ALLOWLIST:
            return True
    # 3) 反垃圾（仅对指定源）
    if source in getattr(C, "SPAM_SOURCES", []):
        if any(sp in hay for sp in C.SPAM_TERMS):
            return False
    # 4) 强信号词；词表留空 = 不做相关性过滤（方便先跑起来）
    if not C.RELEVANCE_LEXICON:
        return True
    return any(term in hay for term in C.RELEVANCE_LEXICON)


def is_dead(post: dict, source: str) -> bool:
    """低热度/僵尸判定（按源阈值）。无互动数据的源永不判死，仅靠相关性把关。"""
    if source in C.NO_HEAT_SOURCES:
        return False
    if source == "github":
        return (post.get("engagement", {}) or {}).get("stars", 0) < C.GITHUB_MIN_STARS
    min_views = getattr(C, "SOURCE_MIN_VIEWS", {}).get(source)
    if min_views and (post.get("engagement", {}) or {}).get("views", 0) < min_views:
        return True   # 如 X：浏览量过低=零触达，判死
    min_heat = C.SOURCE_MIN_HEAT.get(source, C.MIN_HEAT)
    if post.get("heat", 0) < min_heat:
        return True
    if source == "reddit":
        if post.get("comments", 0) < C.MIN_COMMENTS_FLOOR:
            return True
        if post.get("author") in ("[deleted]", ""):
            return True
        if post.get("title", "").strip().lower() in ("[removed]", "[deleted]"):
            return True
    return False


# --- 输出 -------------------------------------------------------------------
def write_raw(source: str, kept: list, day: str) -> str:
    path = f"{C.RAW_DIR}/raw_{source}_{day}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, indent=2)
    return path


def count_lib() -> int:
    if not os.path.exists(C.POSTS_JSONL):
        return 0
    with open(C.POSTS_JSONL, encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


def log_run_stats(day: str, per_source: dict) -> None:
    """把本次运行（可含多源）汇总为**一条**趋势日志，保证趋势图一天一柱。

    per_source: {source: {"stats": {...}, "kept": [...]}}
    """
    lib_before = count_lib()
    total_new = sum(len(v["kept"]) for v in per_source.values())
    agg = Counter()
    new_by_source = {}
    by_module = Counter()
    for src, v in per_source.items():
        for k in ("raw", "irrelevant", "dead", "dup"):
            agg[k] += v["stats"].get(k, 0)
        new_by_source[src] = len(v["kept"])
        for p in v["kept"]:
            for m in p.get("query_modules", []):
                by_module[m] += 1
    rec = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "date": day,
        "raw": agg["raw"], "irrelevant": agg["irrelevant"],
        "dead": agg["dead"], "dup": agg["dup"],
        "new": total_new,
        "lib_before": lib_before,
        "lib_after": lib_before + total_new,
        "new_by_source": new_by_source,
        "new_by_module": dict(by_module),
    }
    with open(C.RUN_STATS_JSONL, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

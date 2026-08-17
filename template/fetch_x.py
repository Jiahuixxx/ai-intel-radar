# -*- coding: utf-8 -*-
"""
fetch_x.py —— X/Twitter 适配器（**可选**，依赖本机 AnySearch x_top）。

X 数据丰富：Likes/Retweets/Replies/Quotes/Bookmarks/Views/Followers/verified。
热度用 config.x_heat；反垃圾（涨粉引流/荐单）由 pipeline_common 的 SPAM_SOURCES/SPAM_TERMS 兜住。
未装 AnySearch 时优雅跳过。run(day, seen) -> (kept, stats)；写 data/raw/raw_x_<day>.json。
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime

import config as C
import pipeline_common as PC

SOURCE = "x"

RE_HEAD = re.compile(r"^###\s+\d+\.\s+(.*)$")
RE_URL = re.compile(r"\*\*URL\*\*:\s*(\S+)")
RE_ID = re.compile(r"/status/(\d+)")
RE_AUTHOR = re.compile(r"---\s*Author:\s*(.*?)\s*\((@\w+)\)")
RE_POSTED = re.compile(r"Posted:\s*(.+?)\s*\|\s*Lang:")


def _num(field: str, s: str) -> int:
    m = re.search(field + r":\s*([\d,]+)", s)
    return int(m.group(1).replace(",", "")) if m else 0


def _parse_date(s: str):
    try:
        return datetime.strptime(s.strip(), "%a %b %d %H:%M:%S %z %Y").date().isoformat()
    except (ValueError, TypeError):
        return None


def _run_anysearch(keyword: str) -> str:
    if not os.path.exists(C.ANYSEARCH_CLI):
        print(f"    [warn] 未找到 AnySearch CLI（{C.ANYSEARCH_CLI}），X 源跳过。", file=sys.stderr)
        return ""
    sdp = json.dumps({"type": "x_top", "keyword": keyword}, ensure_ascii=False)
    cmd = [sys.executable, C.ANYSEARCH_CLI, "search", keyword,
           "-d", C.ANYSEARCH_DOMAIN, "-s", C.ANYSEARCH_SUB_DOMAIN,
           "--sdp", sdp, "-m", str(C.ANYSEARCH_MAX_RESULTS)]
    for attempt in range(C.QUERY_RETRY + 1):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and "### " in r.stdout:
                return r.stdout
        except Exception:  # noqa: BLE001
            pass
        if attempt < C.QUERY_RETRY:
            time.sleep(C.QUERY_DELAY_SEC)
    print(f"    [warn] X 查询失败: {keyword!r}", file=sys.stderr)
    return ""


def _parse(md: str, module: str, keyword: str) -> list:
    lines = md.split("\n")
    heads = [i for i, ln in enumerate(lines) if RE_HEAD.match(ln)]
    heads.append(len(lines))
    posts = []
    for bi in range(len(heads) - 1):
        block = lines[heads[bi]:heads[bi + 1]]
        head_txt = RE_HEAD.match(block[0]).group(1).strip()
        url, metric_line = "", ""
        for ln in block:
            mu = RE_URL.search(ln)
            if mu and not url:
                url = mu.group(1)
            if "--- Author:" in ln and "Likes:" in ln:
                metric_line = ln
        if not url or not metric_line:
            continue
        pid_m = RE_ID.search(url)
        if not pid_m:
            continue
        pid = pid_m.group(1)
        body = metric_line.split("--- Author:")[0].lstrip("- ").strip()
        am = RE_AUTHOR.search(metric_line)
        author = am.group(2).lstrip("@") if am else ""
        pm = RE_POSTED.search(metric_line)
        created = _parse_date(pm.group(1)) if pm else None
        likes = _num("Likes", metric_line); retweets = _num("Retweets", metric_line)
        replies = _num("Replies", metric_line); quotes = _num("Quotes", metric_line)
        bookmarks = _num("Bookmarks", metric_line); views = _num("Views", metric_line)
        followers = _num("Followers", metric_line); verified = "[verified]" in metric_line
        posts.append({
            "id": pid, "source": SOURCE, "title": head_txt[:120], "url": url,
            "channel": "", "author": author,
            "score": likes, "comments": replies,
            "heat": C.x_heat(likes, retweets, replies, bookmarks, views),
            "created_est": created, "body": body or head_txt, "comments_text": "",
            "engagement": {"likes": likes, "retweets": retweets, "replies": replies,
                           "quotes": quotes, "bookmarks": bookmarks, "views": views,
                           "followers": followers, "verified": verified},
            "query_modules": [module], "query_keywords": [keyword],
        })
    return posts


def run(day: str, seen: set):
    merged, stats = {}, {"raw": 0, "irrelevant": 0, "dead": 0, "dup": 0}
    for module, keyword in C.X_QUERIES:
        print(f"[x] {module} :: {keyword}")
        parsed = _parse(_run_anysearch(keyword), module, keyword)
        stats["raw"] += len(parsed)
        for p in parsed:
            if not PC.is_relevant(p, SOURCE):
                stats["irrelevant"] += 1; continue
            if PC.is_dead(p, SOURCE):
                stats["dead"] += 1; continue
            if PC.seen_key(SOURCE, p["id"]) in seen:
                stats["dup"] += 1; continue
            if p["id"] in merged:
                m = merged[p["id"]]
                if module not in m["query_modules"]:
                    m["query_modules"].append(module)
                if keyword not in m["query_keywords"]:
                    m["query_keywords"].append(keyword)
            else:
                p["fetched_date"] = day
                merged[p["id"]] = p
        time.sleep(C.QUERY_DELAY_SEC)
    kept = sorted(merged.values(), key=lambda x: x["heat"], reverse=True)
    PC.write_raw(SOURCE, kept, day)
    print(f"[x] 原始 {stats['raw']} | 无关 {stats['irrelevant']} / 僵尸 {stats['dead']} / 重复 {stats['dup']} | 保留 {len(kept)}")
    return kept, stats

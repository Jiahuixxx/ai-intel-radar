# -*- coding: utf-8 -*-
"""
fetch_reddit.py —— Reddit 适配器（**可选**，依赖本机 AnySearch CLI）。

为什么走 AnySearch：很多网络环境直连 reddit.com/*.json = HTTP 403；AnySearch 走后端代理，
匿名即可用，且返回真实 Score/评论数/作者/正文/评论区。未装 AnySearch 时本适配器优雅跳过。

前置：config.ANYSEARCH_CLI 指向可用的 anysearch_cli.py（见 references/adapters.md）。
run(day, seen) -> (kept_list, stats)；写 data/raw/raw_reddit_<day>.json。
"""
import json
import os
import re
import subprocess
import sys
import time

import config as C
import pipeline_common as PC
import postid_time

SOURCE = "reddit"

RE_TITLE = re.compile(r"^###\s+\d+\.\s+(.*\S)\s*$")
RE_URL = re.compile(r"^-\s+\*\*URL\*\*:\s*(\S+)")
RE_META = re.compile(
    r"^-\s+Subreddit:\s*r/(\S+)\s+Author:\s*u/(\S+)\s+"
    r"Score:\s*(-?\d+)\s*\|\s*Comments:\s*(\d+)\s*(.*)$"
)
RE_ID = re.compile(r"/comments/([0-9a-z]+)/")
COMMENTS_SEP = "--- Comments ---"


def _run_anysearch(keyword: str) -> str:
    if not os.path.exists(C.ANYSEARCH_CLI):
        print(f"    [warn] 未找到 AnySearch CLI（{C.ANYSEARCH_CLI}），reddit 源跳过。", file=sys.stderr)
        return ""
    sdp = json.dumps({"type": "reddit_post", "keyword": keyword}, ensure_ascii=False)
    cmd = [sys.executable, C.ANYSEARCH_CLI, "search", keyword,
           "-d", C.ANYSEARCH_DOMAIN, "-s", C.ANYSEARCH_SUB_DOMAIN,
           "--sdp", sdp, "-m", str(C.ANYSEARCH_MAX_RESULTS)]
    last_err = ""
    for attempt in range(C.QUERY_RETRY + 1):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and "### " in r.stdout:
                return r.stdout
            last_err = (r.stderr or r.stdout)[:200]
        except Exception as e:  # noqa: BLE001
            last_err = str(e)
        if attempt < C.QUERY_RETRY:
            time.sleep(C.QUERY_DELAY_SEC)
    print(f"    [warn] Reddit 查询失败: {keyword!r} -> {last_err}", file=sys.stderr)
    return ""


def _parse(md: str, module: str, keyword: str) -> list:
    lines = md.split("\n")
    posts, i, n = [], 0, len(lines)
    while i < n:
        mt = RE_TITLE.match(lines[i])
        if not mt:
            i += 1
            continue
        title, url = mt.group(1), ""
        sub = author = ""
        score = comments = 0
        body = comments_text = ""
        j = i + 1
        while j < min(i + 4, n):
            mu = RE_URL.match(lines[j])
            if mu:
                url = mu.group(1)
            mm = RE_META.match(lines[j])
            if mm:
                sub, author = mm.group(1), mm.group(2)
                score, comments = int(mm.group(3)), int(mm.group(4))
                blob = mm.group(5).strip()
                if COMMENTS_SEP in blob:
                    body, comments_text = blob.split(COMMENTS_SEP, 1)
                else:
                    body = blob
                body, comments_text = body.strip(), comments_text.strip()
                break
            j += 1
        pid_m = RE_ID.search(url)
        pid = pid_m.group(1) if pid_m else url
        if title and url and pid:
            posts.append({
                "id": pid, "source": SOURCE, "title": title, "url": url,
                "channel": sub, "subreddit": sub, "author": author,
                "score": score, "comments": comments,
                "heat": C.heat_score(score, comments),
                "created_est": postid_time.estimate_date(pid),
                "body": body, "comments_text": comments_text,
                "engagement": {"score": score, "comments": comments},
                "query_modules": [module], "query_keywords": [keyword],
            })
        i = j + 1
    return posts


def run(day: str, seen: set):
    merged, stats = {}, {"raw": 0, "irrelevant": 0, "dead": 0, "dup": 0}
    for module, keyword in C.THEME_QUERIES:
        print(f"[reddit] {module} :: {keyword}")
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
    print(f"[reddit] 原始 {stats['raw']} | 无关 {stats['irrelevant']} / 僵尸 {stats['dead']} / 重复 {stats['dup']} | 保留 {len(kept)}")
    return kept, stats

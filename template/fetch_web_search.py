# -*- coding: utf-8 -*-
"""
fetch_web_search.py —— 通用站点搜索适配器（**可选**，依赖本机 AnySearch general）。

用 AnySearch general 做 `site:<域>` 搜索，把任意站点（论坛/博客/文档）的帖子纳入流水线。
general 只返回 标题/URL/正文，**无互动数据** → heat=0，按无热度源处理（config.NO_HEAT_SOURCES 加 "web"）。

配置：config.WEB_CFG = { "example.com": [(module, keyword), ...], ... }
编排器 fetch.py 会用 functools.partial 给每个站点绑定 source=<域>。
run(day, seen, site) -> (kept_list, stats)；写 data/raw/raw_<site>_<day>.json。
"""
import os
import re
import subprocess
import sys
import time

import config as C
import pipeline_common as PC

RE_TITLE = re.compile(r"^###\s+\d+\.\s+(.*\S)\s*$")
RE_URL = re.compile(r"^-\s+\*\*URL\*\*:\s*(\S+)")


def _run_anysearch(query: str) -> str:
    if not os.path.exists(C.ANYSEARCH_CLI):
        print(f"    [warn] 未找到 AnySearch CLI（{C.ANYSEARCH_CLI}），web 源跳过。", file=sys.stderr)
        return ""
    cmd = [sys.executable, C.ANYSEARCH_CLI, "search", query,
           "-d", "general", "-s", "general.general", "-m", str(C.ANYSEARCH_MAX_RESULTS)]
    for attempt in range(C.QUERY_RETRY + 1):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and "### " in r.stdout:
                return r.stdout
        except Exception:  # noqa: BLE001
            pass
        if attempt < C.QUERY_RETRY:
            time.sleep(C.QUERY_DELAY_SEC)
    return ""


def _parse(md: str, source: str, module: str, keyword: str) -> list:
    lines, posts, i, n = md.split("\n"), [], 0, len(md.split("\n"))
    while i < n:
        mt = RE_TITLE.match(lines[i])
        if not mt:
            i += 1; continue
        title, url, body = mt.group(1), "", ""
        j = i + 1
        while j < min(i + 6, n) and not RE_TITLE.match(lines[j]):
            mu = RE_URL.match(lines[j])
            if mu:
                url = mu.group(1)
            elif lines[j].strip() and not lines[j].startswith("-"):
                body += lines[j].strip() + " "
            j += 1
        if title and url:
            posts.append({
                "id": url, "source": source, "title": title, "url": url,
                "channel": source, "author": "",
                "score": 0, "comments": 0, "heat": 0,
                "created_est": None, "body": body.strip()[:2000], "comments_text": "",
                "engagement": {"site": source},
                "query_modules": [module], "query_keywords": [keyword],
            })
        i = j
    return posts


def run(day: str, seen: set, site: str = "web"):
    queries = C.WEB_CFG.get(site, [])
    merged, stats = {}, {"raw": 0, "irrelevant": 0, "dead": 0, "dup": 0}
    for module, keyword in queries:
        q = f"site:{site} {keyword}"
        print(f"[web:{site}] {module} :: {keyword}")
        parsed = _parse(_run_anysearch(q), site, module, keyword)
        stats["raw"] += len(parsed)
        for p in parsed:
            if not PC.is_relevant(p, site):
                stats["irrelevant"] += 1; continue
            if PC.seen_key(site, p["id"]) in seen:
                stats["dup"] += 1; continue
            if p["id"] not in merged:
                p["fetched_date"] = day
                merged[p["id"]] = p
        time.sleep(C.QUERY_DELAY_SEC)
    kept = list(merged.values())
    PC.write_raw(site, kept, day)
    print(f"[web:{site}] 原始 {stats['raw']} | 无关 {stats['irrelevant']} / 重复 {stats['dup']} | 保留 {len(kept)}")
    return kept, stats

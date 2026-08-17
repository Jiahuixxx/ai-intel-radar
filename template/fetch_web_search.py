# -*- coding: utf-8 -*-
"""
fetch_web_search.py —— 通用站点搜索适配器（**可选**，依赖本机 AnySearch general）。

用 AnySearch **general** 搜索 `site:<域> <关键词>`（一套代码接多站，由 config.WEB_CFG 驱动）。
general 只返回 标题/URL/正文，**无互动数据** → heat=0、不做热度过滤，仅靠相关性词表把关。
（general 搜索不传 -d/-s/--sdp，直接 `search "<query>"`——与社交垂搜不同。）

配置：config.WEB_CFG = { "<源名>": {"site": "<域>", "queries": [(module, keyword), ...]}, ... }
编排器 fetch.py 用 functools.partial 给每个源绑定 site=<源名>。
run(day, seen, site) -> (kept_list, stats)；写 data/raw/raw_<源名>_<day>.json。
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
        print(f"    [warn] 未找到 AnySearch CLI（{C.ANYSEARCH_CLI}），站点搜索源跳过。", file=sys.stderr)
        return ""
    # general 搜索：不传 -d/-s/--sdp（与 reddit/x 垂搜不同）
    cmd = [sys.executable, C.ANYSEARCH_CLI, "search", query, "-m", str(C.ANYSEARCH_MAX_RESULTS)]
    for attempt in range(C.QUERY_RETRY + 1):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if r.returncode == 0 and "### " in r.stdout:
                return r.stdout
        except Exception:  # noqa: BLE001
            pass
        if attempt < C.QUERY_RETRY:
            time.sleep(C.QUERY_DELAY_SEC)
    print(f"    [warn] 站点搜索失败: {query!r}", file=sys.stderr)
    return ""


def _parse(md: str, source: str, module: str, keyword: str) -> list:
    lines = md.split("\n")
    heads = [i for i, ln in enumerate(lines) if RE_TITLE.match(ln)]
    heads.append(len(lines))
    posts = []
    for bi in range(len(heads) - 1):
        block = lines[heads[bi]:heads[bi + 1]]
        title = RE_TITLE.match(block[0]).group(1)
        url, body_parts = "", []
        for ln in block[1:]:
            mu = RE_URL.match(ln)
            if mu:
                url = mu.group(1)
            elif ln.strip().startswith("- "):
                body_parts.append(ln.strip()[2:].strip())
            elif ln.strip():
                body_parts.append(ln.strip())
        if not url:
            continue
        posts.append({
            "id": url, "source": source, "title": title, "url": url,
            "channel": source, "author": "",
            "score": 0, "comments": 0, "heat": 0,
            "created_est": None,           # general 搜索无日期
            "body": " ".join(body_parts).strip()[:2000], "comments_text": "",
            "engagement": {"site": source},
            "query_modules": [module], "query_keywords": [keyword],
        })
    return posts


def run(day: str, seen: set, site: str = "web"):
    cfg = C.WEB_CFG.get(site, {})
    domain = cfg.get("site", site)
    queries = cfg.get("queries", [])
    merged, stats = {}, {"raw": 0, "irrelevant": 0, "dead": 0, "dup": 0}
    for module, keyword in queries:
        query = f"site:{domain} {keyword}"
        print(f"[{site}] {module} :: {keyword}")
        parsed = _parse(_run_anysearch(query), site, module, keyword)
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
    print(f"[{site}] 原始 {stats['raw']} | 无关 {stats['irrelevant']} / 重复 {stats['dup']} | 保留 {len(kept)}")
    return kept, stats

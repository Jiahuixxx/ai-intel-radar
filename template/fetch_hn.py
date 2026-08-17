# -*- coding: utf-8 -*-
"""
fetch_hn.py —— Hacker News 适配器（Algolia Search API，无需 key）。

免密、免外部依赖，是默认演示源之一。任何人 clone 下来即可跑通。
API: https://hn.algolia.com/api/v1/search  （tags=story，按相关性；返回 points/评论数/正文）

run(day, seen) -> (kept_list, stats)；写 data/raw/raw_hn_<day>.json。
"""
import time
import urllib.parse
import urllib.request
import json as _json

import config as C
import pipeline_common as PC

SOURCE = "hn"
API = "https://hn.algolia.com/api/v1/search"


def _search(keyword: str) -> list:
    params = urllib.parse.urlencode({
        "query": keyword, "tags": "story",
        "numericFilters": f"points>={C.HN_MIN_POINTS}",
        "hitsPerPage": 20,
    })
    url = f"{API}?{params}"
    for attempt in range(C.QUERY_RETRY + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "community-highlights-crawler"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return _json.loads(r.read().decode("utf-8")).get("hits", [])
        except Exception:  # noqa: BLE001
            if attempt < C.QUERY_RETRY:
                time.sleep(C.QUERY_DELAY_SEC)
    return []


def _normalize(hit: dict, module: str, keyword: str) -> dict:
    points = hit.get("points") or 0
    ncomments = hit.get("num_comments") or 0
    oid = str(hit.get("objectID") or "")
    hn_url = f"https://news.ycombinator.com/item?id={oid}"
    title = hit.get("title") or hit.get("story_title") or ""
    body = (hit.get("story_text") or "").strip()
    ext = hit.get("url") or ""
    if ext:
        body = (body + f"\n[外链] {ext}").strip()
    return {
        "id": oid, "source": SOURCE, "title": title, "url": hn_url,
        "channel": "Hacker News", "author": hit.get("author") or "",
        "score": points, "comments": ncomments,
        "heat": C.heat_score(points, ncomments),
        "created_est": (hit.get("created_at") or "")[:10] or None,
        "body": body, "comments_text": "",
        "engagement": {"points": points, "num_comments": ncomments, "external_url": ext},
        "query_modules": [module], "query_keywords": [keyword],
    }


def run(day: str, seen: set):
    merged, stats = {}, {"raw": 0, "irrelevant": 0, "dead": 0, "dup": 0}
    for module, keyword in C.HN_QUERIES:
        print(f"[hn] {module} :: {keyword}")
        for hit in _search(keyword):
            p = _normalize(hit, module, keyword)
            stats["raw"] += 1
            if not p["id"]:
                continue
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
    print(f"[hn] 原始 {stats['raw']} | 无关 {stats['irrelevant']} / 低热 {stats['dead']} / 重复 {stats['dup']} | 保留 {len(kept)}")
    return kept, stats

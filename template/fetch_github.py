# -*- coding: utf-8 -*-
"""
fetch_github.py —— GitHub 适配器（REST search API）。

把高星仓库当作"精华帖"：stars/forks/topics/语言/最近推送。
token 从项目本地 .env 的 GITHUB_TOKEN 读（可选；匿名也能跑，但限流更低）。

run(day, seen) -> (kept_list, stats)；写 data/raw/raw_github_<day>.json。
"""
import time

import requests

import config as C
import pipeline_common as PC
import envcfg

SOURCE = "github"
API = "https://api.github.com/search/repositories"


def _search(query: str, token: str) -> list:
    q = f"{query} stars:>={C.GITHUB_MIN_STARS}"
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    for attempt in range(C.QUERY_RETRY + 1):
        try:
            r = requests.get(API, headers=headers, timeout=30,
                             params={"q": q, "sort": "stars", "order": "desc",
                                     "per_page": C.GITHUB_PER_PAGE})
            if r.status_code == 200:
                return r.json().get("items", [])
        except requests.RequestException:
            pass
        if attempt < C.QUERY_RETRY:
            time.sleep(C.QUERY_DELAY_SEC)
    return []


def _normalize(repo: dict, module: str, keyword: str) -> dict:
    stars = repo.get("stargazers_count", 0)
    forks = repo.get("forks_count", 0)
    topics = repo.get("topics", []) or []
    desc = repo.get("description") or ""
    pushed = (repo.get("pushed_at") or "")[:10] or None
    return {
        "id": repo.get("full_name"), "source": SOURCE,
        "title": repo.get("full_name"), "url": repo.get("html_url"),
        "channel": (repo.get("language") or "").strip(),
        "author": (repo.get("owner") or {}).get("login", ""),
        "score": stars, "comments": forks,
        "heat": C.github_heat(stars, forks),
        "created_est": pushed,   # 用最近推送日期作"时间"，衡量活跃度
        "body": (desc + " | topics: " + ", ".join(topics)).strip(),
        "comments_text": "",
        "engagement": {"stars": stars, "forks": forks,
                       "open_issues": repo.get("open_issues_count", 0),
                       "language": repo.get("language"), "topics": topics,
                       "pushed_at": pushed},
        "query_modules": [module], "query_keywords": [keyword],
    }


def run(day: str, seen: set):
    token = envcfg.get("GITHUB_TOKEN")
    merged, stats = {}, {"raw": 0, "irrelevant": 0, "dead": 0, "dup": 0}
    for module, keyword in C.GITHUB_QUERIES:
        print(f"[github] {module} :: {keyword}")
        items = _search(keyword, token)
        stats["raw"] += len(items)
        for repo in items:
            p = _normalize(repo, module, keyword)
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
    print(f"[github] 原始 {stats['raw']} | 无关 {stats['irrelevant']} / 低星 {stats['dead']} / 重复 {stats['dup']} | 保留 {len(kept)}")
    return kept, stats

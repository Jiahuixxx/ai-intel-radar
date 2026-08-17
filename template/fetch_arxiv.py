# -*- coding: utf-8 -*-
"""
fetch_arxiv.py —— arXiv 学术论文适配器（官方 API export.arxiv.org，Atom XML，**免密**）。

把相关论文当作"精华帖"：标题=论文题、body=摘要、created_est=真实发表日、channel=主类目。
无互动数据 → heat=0（NO_HEAT，不做热度过滤，靠 config.ARXIV_QUERIES 类目/关键词 + 相关性词表把关）。
run(day, seen) -> (kept, stats)；写 data/raw/raw_arxiv_<day>.json。可单跑：python3 fetch_arxiv.py
"""
import re
import time
import xml.etree.ElementTree as ET

import requests

import config as C
import pipeline_common as PC

SOURCE = "arxiv"
NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def _search(query: str) -> str:
    params = {"search_query": query, "start": 0, "max_results": C.ARXIV_MAX_RESULTS,
              "sortBy": "submittedDate", "sortOrder": "descending"}
    for attempt in range(C.QUERY_RETRY + 1):
        try:
            r = requests.get(C.ARXIV_API, params=params, timeout=30)
            if r.status_code == 200 and "<entry" in r.text:
                return r.text
        except requests.RequestException:
            pass
        if attempt < C.QUERY_RETRY:
            time.sleep(C.ARXIV_DELAY_SEC)
    return ""


def _parse(xml_text: str, module: str, keyword: str) -> list:
    posts = []
    if not xml_text:
        return posts
    try:
        root = ET.fromstring(xml_text.encode("utf-8"))
    except ET.ParseError:
        return posts
    for e in root.findall("atom:entry", NS):
        idu = (e.findtext("atom:id", default="", namespaces=NS) or "").strip()
        aid = idu.rsplit("/abs/", 1)[-1] if "/abs/" in idu else idu.rsplit("/", 1)[-1]
        aid = re.sub(r"v\d+$", "", aid)   # 去版本号，跨版本稳定去重
        if not aid:
            continue
        title = " ".join((e.findtext("atom:title", default="", namespaces=NS) or "").split())
        summary = " ".join((e.findtext("atom:summary", default="", namespaces=NS) or "").split())
        published = (e.findtext("atom:published", default="", namespaces=NS) or "")[:10] or None
        updated = (e.findtext("atom:updated", default="", namespaces=NS) or "")[:10] or None
        authors = [(a.findtext("atom:name", default="", namespaces=NS) or "").strip()
                   for a in e.findall("atom:author", NS)]
        authors = [a for a in authors if a]
        cats = [c.get("term") for c in e.findall("atom:category", NS) if c.get("term")]
        prim = e.find("arxiv:primary_category", NS)
        primary = prim.get("term") if prim is not None else (cats[0] if cats else "")
        pdf = ""
        for ln in e.findall("atom:link", NS):
            if ln.get("title") == "pdf":
                pdf = ln.get("href", "")
        author_disp = (authors[0] + (" 等" if len(authors) > 1 else "")) if authors else ""
        posts.append({
            "id": aid, "source": SOURCE, "title": title, "url": f"https://arxiv.org/abs/{aid}",
            "channel": primary, "author": author_disp, "score": 0, "comments": 0, "heat": 0,
            "created_est": published, "body": summary, "comments_text": "",
            "engagement": {"authors": authors, "categories": cats, "primary_category": primary,
                           "updated": updated, "pdf_url": pdf or f"https://arxiv.org/pdf/{aid}"},
            "query_modules": [module], "query_keywords": [keyword],
        })
    return posts


def run(day: str, seen: set):
    merged, stats = {}, {"raw": 0, "irrelevant": 0, "dead": 0, "dup": 0}
    for module, query in C.ARXIV_QUERIES:
        print(f"[arxiv] {module} :: {query[:64]}")
        parsed = _parse(_search(query), module, query)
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
                if query not in m["query_keywords"]:
                    m["query_keywords"].append(query)
            else:
                p["fetched_date"] = day
                merged[p["id"]] = p
        time.sleep(C.ARXIV_DELAY_SEC)
    kept = sorted(merged.values(), key=lambda x: (x.get("created_est") or ""), reverse=True)
    PC.write_raw(SOURCE, kept, day)
    print(f"[arxiv] 原始 {stats['raw']} | 无关 {stats['irrelevant']} / 重复 {stats['dup']} | 保留 {len(kept)}")
    return kept, stats


if __name__ == "__main__":
    from datetime import date
    C.ensure_dirs()
    run(date.today().isoformat(), PC.load_seen())

# -*- coding: utf-8 -*-
"""
fetch_rss.py —— 通用 RSS / Atom 适配器（stdlib 解析，无需第三方依赖）。

免密、免外部依赖，是默认演示源之一。支持大多数 RSS 2.0 与 Atom feed。
无互动数据 → heat=0；配 config.NO_HEAT_SOURCES 含 "rss" → 跳过热度过滤，仅相关性把关。

run(day, seen) -> (kept_list, stats)；写 data/raw/raw_rss_<day>.json。
"""
import re
import time
import urllib.request
from datetime import datetime
from xml.etree import ElementTree as ET

import config as C
import pipeline_common as PC

SOURCE = "rss"
_TAG = re.compile(r"<[^>]+>")


def _text(el):
    return (el.text or "").strip() if el is not None else ""


def _strip_html(s: str) -> str:
    return _TAG.sub("", s or "").strip()


def _parse_date(s: str):
    """把常见 RSS/Atom 时间格式归一到 'YYYY-MM-DD'；失败返回 None。"""
    s = (s or "").strip()
    for fmt in ("%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z",
                "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    return m.group(0) if m else None


def _localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]   # 去 XML 命名空间


def _fetch_feed(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "community-highlights-crawler"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def _parse(xml_bytes: bytes, module: str, feed_url: str) -> list:
    posts = []
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return posts
    # 兼容 RSS(<item>) 与 Atom(<entry>)
    items = [e for e in root.iter() if _localname(e.tag) in ("item", "entry")]
    feed_name = ""
    for e in root.iter():
        if _localname(e.tag) == "title":
            feed_name = _text(e); break
    for it in items[:C.RSS_MAX_ITEMS]:
        title = link = desc = pub = author = ""
        for ch in it:
            ln = _localname(ch.tag)
            if ln == "title":
                title = _text(ch)
            elif ln == "link":
                link = ch.get("href") or _text(ch)     # Atom 用 href 属性
            elif ln in ("description", "summary", "content"):
                desc = desc or _strip_html(_text(ch))
            elif ln in ("pubDate", "published", "updated"):
                pub = pub or _text(ch)
            elif ln in ("creator", "author"):
                author = author or _strip_html(_text(ch))
        pid = link or title
        if not title or not pid:
            continue
        posts.append({
            "id": pid, "source": SOURCE, "title": title, "url": link,
            "channel": feed_name or feed_url, "author": author,
            "score": 0, "comments": 0, "heat": 0,
            "created_est": _parse_date(pub),
            "body": desc[:2000], "comments_text": "",
            "engagement": {"feed": feed_name or feed_url},
            "query_modules": [module], "query_keywords": [feed_url],
        })
    return posts


def run(day: str, seen: set):
    merged, stats = {}, {"raw": 0, "irrelevant": 0, "dead": 0, "dup": 0}
    for module, feed_url in C.RSS_FEEDS:
        print(f"[rss] {module} :: {feed_url}")
        try:
            parsed = _parse(_fetch_feed(feed_url), module, feed_url)
        except Exception as e:  # noqa: BLE001
            print(f"    [warn] RSS 抓取失败 {feed_url}: {e}")
            parsed = []
        stats["raw"] += len(parsed)
        for p in parsed:
            if not PC.is_relevant(p, SOURCE):
                stats["irrelevant"] += 1; continue
            if PC.is_dead(p, SOURCE):
                stats["dead"] += 1; continue
            if PC.seen_key(SOURCE, p["id"]) in seen:
                stats["dup"] += 1; continue
            if p["id"] not in merged:
                p["fetched_date"] = day
                merged[p["id"]] = p
        time.sleep(C.QUERY_DELAY_SEC)
    # RSS 无热度，按发布时间倒序更有意义
    kept = sorted(merged.values(), key=lambda x: x.get("created_est") or "", reverse=True)
    PC.write_raw(SOURCE, kept, day)
    print(f"[rss] 原始 {stats['raw']} | 无关 {stats['irrelevant']} / 重复 {stats['dup']} | 保留 {len(kept)}")
    return kept, stats

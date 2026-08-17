# -*- coding: utf-8 -*-
"""
summarize.py —— 用 headless `claude -p` 对当日抓取的帖子做深度摘要与打标。

输入：data/raw/raw_<source>_<date>.json（当日所有源）
输出：追加/更新 data/posts.jsonl（按 id 覆盖去重）；更新 data/seen_ids.json（仅成功者入账）
每条富化字段：module / summary(①原帖要点 ②讨论共识与分歧 ③可操作结论) / keywords[] / tags[]

摘要引擎：`claude -p --output-format json`（headless，复用本机登录态，无需 API key）。
关键安全阀（见 references/operations.md，勿轻易删）：
  · 超时 → 返回哨兵 "TIMEOUT"，整批留待下次，**不做二分**（分裂救不了卡顿的端点，只会指数爆炸）
  · 解析失败(None) → 最多二分**一层**，防跑飞
  · 全局时间预算 SUMMARY_BUDGET_SEC，超出则剩余帖留待下次，绝不永久阻塞流水线
"""
import argparse
import glob
import json
import re
import subprocess
import sys
import time
from datetime import date

import config as C
import pipeline_common as PC
import llm

BODY_MAX = 1200
COMMENTS_MAX = 1800


def _prompt_header() -> str:
    mods = "、".join(f'"{m}"' for m in C.MODULES)
    return (
        f"你是{C.SUMMARY_DOMAIN}内容分析助手。下面是若干社区帖子（含原帖正文与部分评论/讨论）。\n"
        "请对每一条做结构化深度分析。\n\n"
        "【输出要求】严格只输出一个 JSON 数组，不要任何解释性文字，不要 markdown 代码围栏。\n"
        "数组每个元素字段：\n"
        '- "id": 原样回填该帖 id（务必与输入一致）\n'
        f'- "module": 数组，从 [{mods}] 中选 1-2 个最贴切的分类\n'
        '- "summary": 中文深度整理，150-300字，分三层：'
        '①原帖核心要点 ②讨论区共识与分歧（若无讨论内容则写"（讨论区未抓取）"）③可操作结论/启示\n'
        '- "keywords": 3-8 个关键词数组（中英文皆可）\n'
        '- "tags": 2-5 个"趋势/亮点/问题"标签数组\n\n'
        "【待分析帖子】\n"
    )


def _load_raw(day: str) -> list:
    posts = []
    for path in sorted(glob.glob(f"{C.RAW_DIR}/raw_*_{day}.json")):
        try:
            with open(path, encoding="utf-8") as f:
                posts.extend(json.load(f))
        except (json.JSONDecodeError, OSError):
            pass
    return posts


def _meta_line(p: dict) -> str:
    src = p.get("source", "")
    label = C.SOURCE_LABELS.get(src, src)
    eng = p.get("engagement", {}) or {}
    if src == "hn":
        return f"来源: {label} | ▲{eng.get('points',0)} 💬{eng.get('num_comments',0)}"
    if src == "github":
        return (f"来源: {label} 仓库 | ⭐{eng.get('stars',0)} 🍴{eng.get('forks',0)} "
                f"| 语言 {eng.get('language') or '?'} | topics: {', '.join((eng.get('topics') or [])[:8])}")
    if src == "reddit":
        return f"来源: {label} r/{p.get('channel','')} | 赞 {p.get('score',0)} | 评论 {p.get('comments',0)}"
    if src == "x":
        return (f"来源: {label} | 作者 @{(p.get('author') or '').lstrip('@')} | 赞 {eng.get('likes',0)} "
                f"转 {eng.get('retweets',0)} 评 {eng.get('replies',0)} 浏览 {eng.get('views',0)}")
    if src == "arxiv":
        return (f"来源: {label} 论文 | 作者 {p.get('author','')} "
                f"| 类目 {', '.join((eng.get('categories') or [])[:4])} | 发表 {p.get('created_est','')}")
    if src == "rss":
        return f"来源: {label} · {p.get('channel','')} | 发布 {p.get('created_est','')}"
    ch = p.get("channel", "")
    return f"来源: {label}" + (f" · {ch}" if ch else "")


def _build_prompt(batch: list) -> str:
    parts = [_prompt_header()]
    for k, p in enumerate(batch, 1):
        body = (p.get("body") or "").strip()[:BODY_MAX]
        comments = (p.get("comments_text") or "").strip()[:COMMENTS_MAX] or "（无）"
        parts.append(
            f"\n[POST {k}]\n"
            f"id: {p['id']}\n"
            f"{_meta_line(p)}\n"
            f"标题: {p['title']}\n"
            f"正文: {body}\n"
            f"讨论: {comments}\n"
        )
    parts.append("\n【现在输出 JSON 数组】")
    return "".join(parts)


def _extract_json_array(text: str):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, list):
            return obj
    except json.JSONDecodeError:
        pass
    i, j = text.find("["), text.rfind("]")
    if i != -1 and j != -1 and j > i:
        try:
            obj = json.loads(text[i:j + 1])
            if isinstance(obj, list):
                return obj
        except json.JSONDecodeError:
            pass
    # 打捞：数组被截断（缺右 ]）时，用花括号配对逐个提取**完整**的 {...} 对象，
    # 救回截断前已完整的条目——这是长输出被截时最常见的失败，能显著降低整批丢失率。
    objs, depth, start, in_str, esc = [], 0, -1, False, False
    for k, ch in enumerate(text):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            if depth == 0:
                start = k
            depth += 1
        elif ch == "}":
            if depth > 0:
                depth -= 1
                if depth == 0 and start != -1:
                    try:
                        o = json.loads(text[start:k + 1])
                        if isinstance(o, dict):
                            objs.append(o)
                    except json.JSONDecodeError:
                        pass
                    start = -1
    return objs or None


def _call_claude(prompt: str):
    txt = llm.complete(prompt, C.CLAUDE_TIMEOUT_SEC)
    if txt == llm.TIMEOUT:
        return "TIMEOUT"          # 哨兵：不再二分（分裂救不了卡顿端点）
    if txt is None:
        return None
    return _extract_json_array(txt)


def _summarize_batch(batch: list, depth: int = 0) -> dict:
    """返回 id -> 富化 dict。解析失败时二分一次(depth<=1)；超时则整批放弃(留待下次)。"""
    arr = _call_claude(_build_prompt(batch))
    if isinstance(arr, list):
        return {str(e.get("id")): e for e in arr if isinstance(e, dict) and e.get("id")}
    if arr == "TIMEOUT":
        return {}                 # 超时：不分裂，整批留待下次，避免指数级爆炸
    if len(batch) > 1 and depth < 1:
        mid = len(batch) // 2
        out = {}
        out.update(_summarize_batch(batch[:mid], depth + 1))
        out.update(_summarize_batch(batch[mid:], depth + 1))
        return out
    return {}


def _load_existing_posts() -> dict:
    posts = {}
    try:
        with open(C.POSTS_JSONL, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rec = json.loads(line)
                        posts[rec["id"]] = rec
                    except (json.JSONDecodeError, KeyError):
                        pass
    except FileNotFoundError:
        pass
    return posts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date.today().isoformat())
    args = ap.parse_args()
    day = args.date

    C.ensure_dirs()
    raw = _load_raw(day)
    if not raw:
        print("[summarize] 当日无候选帖，跳过。")
        return 0

    deadline = time.monotonic() + getattr(C, "SUMMARY_BUDGET_SEC", 1800)
    enrich: dict = {}
    for start in range(0, len(raw), C.SUMMARY_BATCH):
        if time.monotonic() > deadline:
            print(f"[summarize] 已达时间预算，剩余 {len(raw)-start} 帖留待下次。", file=sys.stderr)
            break
        batch = raw[start:start + C.SUMMARY_BATCH]
        n = start // C.SUMMARY_BATCH + 1
        print(f"[summarize] 批 {n}: {len(batch)} 帖 -> claude -p ...")
        enrich.update(_summarize_batch(batch))

    posts = _load_existing_posts()
    seen = PC.load_seen()
    ok = fail = 0
    for p in raw:
        e = enrich.get(p["id"])
        rec = dict(p)
        if e:
            rec["module"] = e.get("module") or p.get("query_modules", [])
            rec["summary"] = e.get("summary")
            rec["keywords"] = e.get("keywords", [])
            rec["tags"] = e.get("tags", [])
            rec["summarized"] = bool(e.get("summary"))
        else:
            rec["module"] = p.get("query_modules", [])
            rec["summary"] = None
            rec["keywords"] = []
            rec["tags"] = []
            rec["summarized"] = False
        rec["digest_date"] = day
        rec.setdefault("source", "hn")
        posts[p["id"]] = rec
        if rec["summarized"]:
            ok += 1
            seen.add(PC.seen_key(rec["source"], p["id"]))
        else:
            fail += 1

    ordered = sorted(posts.values(), key=lambda x: x.get("heat", 0), reverse=True)
    with open(C.POSTS_JSONL, "w", encoding="utf-8") as f:
        for rec in ordered:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with open(C.SEEN_IDS_JSON, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, ensure_ascii=False)

    print(f"[summarize] 成功 {ok} / 失败 {fail} | posts.jsonl 累计 {len(posts)} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

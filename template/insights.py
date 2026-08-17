# -*- coding: utf-8 -*-
"""
insights.py —— 对当日帖子做**跨帖合成**分析，产出「每日洞察」。

内容：总体概述 / 聚类分析(共性主题与原因，挂关联帖) / 核心痛点 / 趋势 / 落地启示。
"落地启示"的视角由 config.INSIGHT_FOCUS 决定（例："对我们产品路线的启示"）。
引擎：`claude -p --output-format json`。输出 data/insights/insight_<date>.json（供看板顶部洞察卡）。

分析范围：当日新增(digest_date==date)；不足 INSIGHTS_MIN_TODAY 条则并入全库，保证淡日也有料。
"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import date

import config as C

SUMMARY_TRIM = 160


def _prompt_header() -> str:
    return (
        f"你是{C.SUMMARY_DOMAIN}研究分析师。下面是今日抓取的一批精华帖"
        "（含分类、标签、关键词、热度与摘要要点）。\n\n"
        "请对**整批帖子做跨帖合成分析**（不是逐条复述），输出一份\"每日洞察\"。\n\n"
        "【输出要求】严格只输出一个 JSON 对象，不要任何解释文字，不要 markdown 代码围栏。字段：\n"
        '- "overview": 字符串，2-4 句，today 这批内容的总体概述与最值得注意的信号\n'
        '- "clusters": 数组(3-5 个)，每个 {"theme":"聚类主题", "summary":"该簇共性内容与原因(1-3句)", '
        '"post_indices":该主题涉及的帖子序号数组(对应下面每帖开头编号，尽量准确)}\n'
        '- "pain_points": 字符串数组(3-6 条)，暴露出的核心问题/痛点\n'
        '- "trends": 字符串数组(2-5 条)，正在显现的趋势/热点\n'
        f'- "focus_insights": 数组(3-6 个)，每个 {{"point":"{C.INSIGHT_FOCUS}(一句话)", '
        '"why":"依据/理由(结合上面痛点与趋势，1-2句)"}\n\n'
        "要求：中文；聚类要有洞察而非罗列；focus_insights 要具体可落地。\n\n"
        "【今日帖子】\n"
    )


def _load_posts() -> list:
    posts = []
    try:
        with open(C.POSTS_JSONL, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        posts.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    except FileNotFoundError:
        pass
    return posts


def _select(posts: list, day: str):
    today = [p for p in posts if p.get("digest_date") == day]
    subset = today if len(today) >= C.INSIGHTS_MIN_TODAY else posts
    scope = "today" if len(today) >= C.INSIGHTS_MIN_TODAY else "corpus"
    cap = getattr(C, "INSIGHTS_MAX_POSTS", 40)
    if len(subset) > cap:
        subset = sorted(subset, key=lambda x: x.get("heat", 0), reverse=True)[:cap]
    return subset, scope


def _compact(posts: list) -> str:
    lines = []
    for i, p in enumerate(posts, 1):
        summ = (p.get("summary") or "").replace("\n", " ")[:SUMMARY_TRIM]
        ch = p.get("channel") or p.get("source", "")
        lines.append(
            f"{i}. [{'/'.join(p.get('module') or [])}] {p.get('title', '')} "
            f"({ch}, 热度{p.get('heat', 0)})\n"
            f"   标签: {'、'.join(p.get('tags') or [])} | 关键词: {'、'.join(p.get('keywords') or [])}\n"
            f"   要点: {summ}"
        )
    return "\n".join(lines)


def _extract_json_object(text: str):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    i, j = text.find("{"), text.rfind("}")
    if i != -1 and j != -1 and j > i:
        try:
            obj = json.loads(text[i:j + 1])
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
    return None


def _call_claude(prompt: str):
    cmd = [C.CLAUDE_BIN, "-p", "--output-format", "json"]
    if C.CLAUDE_MODEL:
        cmd += ["--model", C.CLAUDE_MODEL]
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                           timeout=getattr(C, "INSIGHTS_TIMEOUT_SEC", C.CLAUDE_TIMEOUT_SEC))
    except subprocess.TimeoutExpired:
        print("    [warn] insights claude -p 超时", file=sys.stderr)
        return None
    if r.returncode != 0:
        print(f"    [warn] insights claude -p 退出码 {r.returncode}: {r.stderr[:200]}", file=sys.stderr)
        return None
    try:
        env = json.loads(r.stdout)
        result_text = env.get("result", "") if isinstance(env, dict) else ""
    except json.JSONDecodeError:
        result_text = r.stdout
    return _extract_json_object(result_text)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date.today().isoformat())
    args = ap.parse_args()
    day = args.date
    C.ensure_dirs()

    posts = _load_posts()
    if not posts:
        print("[insights] 无数据，跳过。")
        return 0

    subset, scope = _select(posts, day)
    module_dist = Counter()
    for p in subset:
        for m in (p.get("module") or []):
            module_dist[m] += 1

    print(f"[insights] 分析范围={scope}, 帖数={len(subset)} -> claude -p ...")
    prompt = _prompt_header() + _compact(subset)
    obj = None
    for attempt in range(C.SUMMARY_RETRY + 2):
        obj = _call_claude(prompt)
        if obj and obj.get("clusters"):
            break
        if attempt < C.SUMMARY_RETRY + 1:
            print(f"    [insights] 第{attempt+1}次未获有效结果，重试...", file=sys.stderr)

    if obj is None or not obj.get("clusters"):
        path = f"{C.INSIGHTS_DIR}/insight_{day}.json"
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    old = json.load(f)
                if old.get("clusters"):
                    print("[insights] 合成失败，保留当日已有洞察，不覆盖。", file=sys.stderr)
                    return 0
            except (json.JSONDecodeError, OSError):
                pass
        print("[insights] 合成失败，写占位（渲染时回退到最近一份有内容洞察）。", file=sys.stderr)
        obj = {"overview": "（本次洞察生成失败，稍后重试）", "clusters": [],
               "pain_points": [], "trends": [], "focus_insights": []}

    # 把聚类里的帖子序号(1-based)解析成关联帖链接
    for cl in obj.get("clusters", []):
        refs = []
        for idx in cl.get("post_indices", []) or []:
            try:
                p = subset[int(idx) - 1]
            except (ValueError, TypeError, IndexError):
                continue
            refs.append({"id": p.get("id"), "title": p.get("title"), "url": p.get("url"),
                         "channel": p.get("channel") or p.get("source", ""), "heat": p.get("heat", 0)})
        seen, uniq = set(), []
        for r in sorted(refs, key=lambda x: x["heat"], reverse=True):
            if r["id"] and r["id"] not in seen:
                seen.add(r["id"]); uniq.append(r)
        cl["posts"] = uniq
        cl["count"] = len(uniq) or cl.get("count", 0)
        cl.pop("post_indices", None)

    obj["date"] = day
    obj["scope"] = scope
    obj["analyzed_count"] = len(subset)
    obj["module_dist"] = dict(module_dist)

    path = f"{C.INSIGHTS_DIR}/insight_{day}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    print(f"[insights] 聚类 {len(obj.get('clusters', []))} · 痛点 {len(obj.get('pain_points', []))} · "
          f"启示 {len(obj.get('focus_insights', []))} -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

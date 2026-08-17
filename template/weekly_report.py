# -*- coding: utf-8 -*-
"""
weekly_report.py —— 生成并推送「周报」。

汇总最近 WEEKLY_WINDOW_DAYS 天的**每日洞察**(insight_<date>.json)，用 1 次 `claude -p` 合成
周度总结，按 config.PUSH_PROVIDER 推 飞书交互卡片 / webhook 文本。**不写入看板**。

- 复用 push.py 的发送器：feishu_send_card / webhook_send / _dashboard_url。
- 合成引擎沿用 insights.py 的 `claude -p` 模式，超时 WEEKLY_TIMEOUT_SEC；失败不阻塞、不自动重试。
- 周报 JSON 存 data/insights/weekly/weekreport_<date>.json（独立子目录，避开日洞察 glob）。

用法：python3 weekly_report.py [--date YYYY-MM-DD] [--dry-run]
  --date    窗口结束日(默认今天)；窗口=[date-(N-1), date]
  --dry-run 只打印文本/卡片，不发送
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta

import config as C
import push  # 复用发送器与看板 URL


def _prompt_header() -> str:
    return (
        f"你是{C.SUMMARY_DOMAIN}研究分析师。下面是过去一周每个抓取日的「每日洞察」摘要"
        "（概述/聚类/痛点/趋势/启示）。\n\n"
        "请做**跨日的周度合成**（不是把每天罗列一遍），提炼这一周真正重要、反复出现或明显演进的信号。\n\n"
        "【输出要求】严格只输出一个 JSON 对象，不要解释文字，不要 markdown 代码围栏。字段：\n"
        '- "week_overview": 字符串，3-5 句，本周最值得注意的整体图景与主线\n'
        '- "top_themes": 数组(3-5)，每个 {"theme":"本周核心主题","summary":"一周内的共性/演进(1-3句)"}\n'
        '- "week_pain_points": 字符串数组(3-6)，本周反复出现的核心痛点\n'
        '- "week_trends": 字符串数组(2-5)，本周正在显现/强化的趋势\n'
        f'- "week_takeaways": 数组(3-6)，每个 {{"point":"{C.INSIGHT_FOCUS}(一句话)","why":"依据(结合本周痛点与趋势,1-2句)"}}\n\n'
        "要求：中文；突出\"本周\"维度的变化与共性；启示要具体可落地。\n\n"
        "【本周每日洞察】\n"
    )


def _iso(d: date) -> str:
    return d.isoformat()


def _load_week_insights(ref_date: date, window: int):
    out = []
    for i in range(window - 1, -1, -1):
        d = ref_date - timedelta(days=i)
        path = os.path.join(C.INSIGHTS_DIR, f"insight_{_iso(d)}.json")
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                obj = json.load(f)
        except (json.JSONDecodeError, OSError):
            continue
        if obj and obj.get("clusters"):
            out.append((_iso(d), obj))
    return out


def _week_stats(ref_date: date, window: int) -> dict:
    start = ref_date - timedelta(days=window - 1)
    lo, hi = _iso(start), _iso(ref_date)
    by_source, total = {}, 0
    try:
        with open(C.POSTS_JSONL, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    p = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if lo <= str(p.get("digest_date", "")) <= hi:
                    total += 1
                    s = p.get("source", "")
                    by_source[s] = by_source.get(s, 0) + 1
    except FileNotFoundError:
        pass
    return {"total": total, "by_source": by_source}


def _build_prompt(week_insights: list) -> str:
    parts = [_prompt_header()]
    for day, ins in week_insights:
        clusters = ins.get("clusters", []) or []
        cl_txt = "；".join(f"{c.get('theme','')}({c.get('summary','')[:60]})" for c in clusters[:5])
        pains = "、".join((ins.get("pain_points") or [])[:6])
        trends = "、".join((ins.get("trends") or [])[:5])
        foc = "；".join(pi.get("point", "") for pi in (ins.get("focus_insights") or ins.get("platform_insights") or [])[:6])
        parts.append(f"\n【{day}】\n概述: {ins.get('overview','')}\n聚类: {cl_txt}\n痛点: {pains}\n趋势: {trends}\n启示: {foc}\n")
    parts.append("\n【现在输出周度合成 JSON】")
    return "".join(parts)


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
                           timeout=getattr(C, "WEEKLY_TIMEOUT_SEC", 300))
    except subprocess.TimeoutExpired:
        print("    [warn] weekly claude -p 超时", file=sys.stderr)
        return None
    if r.returncode != 0:
        print(f"    [warn] weekly claude -p 退出码 {r.returncode}", file=sys.stderr)
        return None
    try:
        env = json.loads(r.stdout)
        result_text = env.get("result", "") if isinstance(env, dict) else ""
    except json.JSONDecodeError:
        result_text = r.stdout
    return _extract_json_object(result_text)


def _span(start_date, ref_date):
    return f"{start_date.strftime('%m/%d')}–{ref_date.strftime('%m/%d')}"


def build_text(start_date, ref_date, synth, stat, days_covered) -> str:
    lines = [f"📈 {C.PROJECT_TITLE} · 周报 {_span(start_date, ref_date)}", ""]
    if synth.get("week_overview"):
        lines += [synth["week_overview"], ""]
    bs = stat.get("by_source", {})
    brk = "（" + " · ".join(f"{C.SOURCE_LABELS.get(s, s)} {n}" for s, n in bs.items()) + "）" if bs else ""
    lines.append(f"本周新增 {stat.get('total',0)} 条{brk} · 汇总 {days_covered} 份日洞察")
    for label, key, bullet in [("📌 本周核心主题", "top_themes", None),
                               ("⚠️ 本周核心痛点", "week_pain_points", "•"),
                               ("📈 本周趋势", "week_trends", "•"),
                               (f"🏗️ {C.INSIGHT_FOCUS}", "week_takeaways", "▸")]:
        items = synth.get(key) or []
        if not items:
            continue
        lines += ["", label + "："]
        for it in items[:6]:
            if isinstance(it, dict):
                lines.append(f"▸ {it.get('theme') or it.get('point','')}" + (f" — {it.get('summary','')}" if it.get('summary') else ""))
            else:
                lines.append(f"{bullet} {it}")
    url = push._dashboard_url(_iso(ref_date))
    if url:
        lines += ["", f"看板：{url}"]
    return "\n".join(lines)


def build_card(start_date, ref_date, synth, stat, days_covered) -> dict:
    span = _span(start_date, ref_date)
    el = []
    if synth.get("week_overview"):
        el.append({"tag": "div", "text": {"tag": "lark_md", "content": synth["week_overview"]}})
    bs = stat.get("by_source", {})
    brk = "（" + " · ".join(f"{C.SOURCE_LABELS.get(s, s)} {n}" for s, n in bs.items()) + "）" if bs else ""
    el.append({"tag": "div", "text": {"tag": "lark_md",
        "content": f"**本周新增 {stat.get('total',0)} 条**{brk} · 汇总 {days_covered} 份日洞察"}})
    themes = (synth.get("top_themes") or [])[:5]
    if themes:
        txt = "\n".join(f"• **{t.get('theme','')}** — {t.get('summary','')}" for t in themes)
        el += [{"tag": "hr"}, {"tag": "div", "text": {"tag": "lark_md", "content": f"**📌 本周核心主题**\n{txt}"}}]
    for label, key in [("⚠️ 本周核心痛点", "week_pain_points"), ("📈 本周趋势", "week_trends")]:
        items = (synth.get(key) or [])[:6]
        if items:
            el += [{"tag": "hr"}, {"tag": "div", "text": {"tag": "lark_md",
                   "content": f"**{label}**\n" + "\n".join(f"• {x}" for x in items)}}]
    take = (synth.get("week_takeaways") or [])[:6]
    if take:
        el += [{"tag": "hr"}, {"tag": "div", "text": {"tag": "lark_md",
               "content": f"**🏗️ {C.INSIGHT_FOCUS}**\n" + "\n".join(f"▸ {p.get('point','')}" for p in take)}}]
    url = push._dashboard_url(_iso(ref_date))
    if url:
        el.append({"tag": "action", "actions": [{"tag": "button", "type": "primary",
                   "text": {"tag": "plain_text", "content": "📊 打开看板"}, "url": url}]})
    el.append({"tag": "note", "elements": [{"tag": "plain_text", "content": f"{C.PROJECT_TITLE} 周报 · {span} · 汇总 by claude"}]})
    return {"config": {"wide_screen_mode": True},
            "header": {"template": "turquoise", "title": {"tag": "plain_text", "content": f"📈 {C.PROJECT_TITLE} 周报 · {span}"}},
            "elements": el}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    C.ensure_dirs()
    ref_date = datetime.strptime(args.date, "%Y-%m-%d").date()
    window = getattr(C, "WEEKLY_WINDOW_DAYS", 7)
    start_date = ref_date - timedelta(days=window - 1)

    week_insights = _load_week_insights(ref_date, window)
    if not week_insights:
        print(f"[weekly] 窗口 {_iso(start_date)}~{_iso(ref_date)} 内无可用日洞察，跳过。")
        return 0
    print(f"[weekly] 窗口 {_iso(start_date)}~{_iso(ref_date)} | 汇总 {len(week_insights)} 份 -> claude -p ...")

    synth = _call_claude(_build_prompt(week_insights))
    if not synth or not synth.get("week_overview"):
        print(f"[weekly] 周度合成失败(超时/解析失败)。需要时手动重跑 `python3 weekly_report.py --date {args.date}`。",
              file=sys.stderr)
        return 0   # 不阻塞、不自动重试（同卡死策略）

    stat = _week_stats(ref_date, window)
    synth["_meta"] = {"window_start": _iso(start_date), "window_end": _iso(ref_date),
                      "days_covered": len(week_insights), "stat": stat}
    out_path = os.path.join(C.WEEKLY_DIR, f"weekreport_{_iso(ref_date)}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(synth, f, ensure_ascii=False, indent=2)
    print(f"[weekly] 主题 {len(synth.get('top_themes',[]))} · 痛点 {len(synth.get('week_pain_points',[]))} · "
          f"趋势 {len(synth.get('week_trends',[]))} · 启示 {len(synth.get('week_takeaways',[]))} -> {out_path}")

    provider = __import__("envcfg").get("PUSH_PROVIDER") or C.PUSH_PROVIDER
    if args.dry_run:
        print(build_text(start_date, ref_date, synth, stat, len(week_insights)))
        return 0
    if provider == "feishu":
        push.feishu_send_card(build_card(start_date, ref_date, synth, stat, len(week_insights)))
    elif provider == "webhook":
        push.webhook_send(build_text(start_date, ref_date, synth, stat, len(week_insights)))
    else:
        print(f"[weekly] PUSH_PROVIDER={provider}，不推送（周报已存 {out_path}）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

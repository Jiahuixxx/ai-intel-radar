# -*- coding: utf-8 -*-
"""
push.py —— 把当日摘要推送到 IM。provider 由 config.PUSH_PROVIDER 决定：
  none     —— 不推送（默认）
  webhook  —— POST 一段纯文本摘要到 WEBHOOK_URL（兼容 Slack / Discord / 企业微信 / 自建）
  feishu   —— 发飞书交互卡片（需 FEISHU_APP_ID/SECRET + FEISHU_CHAT_ID）

默认「仅当当日有新增(new>0)」才推送；--force 强制、--dry-run 只打印。凭证从本地 .env 读。
失败不抛异常、不阻塞流水线（同"卡死防护"策略）。
"""
import argparse
import json
import sys
from datetime import date

import requests

import config as C
import envcfg

TOP_POSTS = 5
TOP_CLUSTERS = 4
TOP_FOCUS = 4


# --- 数据读取 ---------------------------------------------------------------
def _latest_run_stat(day: str):
    last = None
    try:
        with open(C.RUN_STATS_JSONL, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        r = json.loads(line)
                        if r.get("date") == day:
                            last = r
                    except json.JSONDecodeError:
                        pass
    except FileNotFoundError:
        pass
    return last


def _load_insight(day: str):
    try:
        with open(f"{C.INSIGHTS_DIR}/insight_{day}.json", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _today_top(day: str, per_source: int):
    posts = []
    try:
        with open(C.POSTS_JSONL, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        p = json.loads(line)
                        if p.get("digest_date") == day:
                            posts.append(p)
                    except json.JSONDecodeError:
                        pass
    except FileNotFoundError:
        pass
    groups = {}
    for p in posts:
        groups.setdefault(p.get("source", ""), []).append(p)
    out = []
    for src, ps in groups.items():
        ps.sort(key=lambda x: x.get("heat", 0), reverse=True)
        out.extend(ps[:per_source])
    return out


def _dashboard_url(day: str) -> str:
    url = envcfg.get("DASHBOARD_URL", "")
    if not url:
        return ""
    sep = "&" if "?" in url else "?"
    return f"{url.rstrip('/')}{sep}v={day}"


# --- 文本摘要（webhook 用）--------------------------------------------------
def build_text(day: str, stat: dict, insight: dict, posts: list) -> str:
    new_n = (stat or {}).get("new", len(posts))
    lib = (stat or {}).get("lib_after", 0)
    lines = [f"📊 {C.PROJECT_TITLE} · {day}", ""]
    ov = (insight or {}).get("overview")
    if ov:
        lines += [ov, ""]
    by_src = (stat or {}).get("new_by_source", {})
    brk = "（" + " · ".join(f"{C.SOURCE_LABELS.get(s, s)} {n}" for s, n in by_src.items()) + "）" if by_src else ""
    lines.append(f"今日新增 {new_n} 条{brk} · 库存 {lib}")
    clusters = (insight or {}).get("clusters", [])[:TOP_CLUSTERS]
    if clusters:
        lines += ["", "📊 今日聚类："] + [f"• {c.get('theme','')} (~{c.get('count',0)}帖)" for c in clusters]
    if posts:
        lines += ["", "🔥 热帖："]
        for p in posts[:TOP_POSTS]:
            lines.append(f"• {(p.get('title') or '')[:60]} — {p.get('url')}")
    focus = (insight or {}).get("focus_insights", (insight or {}).get("platform_insights", []))[:TOP_FOCUS]
    if focus:
        lines += ["", f"🏗️ {C.INSIGHT_FOCUS}："] + [f"▸ {p.get('point','')}" for p in focus]
    url = _dashboard_url(day)
    if url:
        lines += ["", f"完整看板：{url}"]
    return "\n".join(lines)


# --- 可复用发送器（push.py 与 weekly_report.py 共用）------------------------
def webhook_send(text: str) -> bool:
    """POST 纯文本到 WEBHOOK_URL；同时带 text(Slack/企业微信) 与 content(Discord) 键。"""
    url = envcfg.get("WEBHOOK_URL")
    if not url:
        print("[push] 未配置 WEBHOOK_URL，跳过。", file=sys.stderr); return False
    try:
        r = requests.post(url, json={"text": text, "content": text}, timeout=20)
    except requests.RequestException as e:
        print(f"[push] webhook 异常: {e}", file=sys.stderr); return False
    print(f"[push] webhook 已发送（HTTP {r.status_code}）。")
    return True


def feishu_send_card(card: dict) -> bool:
    """换 tenant_access_token → 发飞书 interactive 卡片。凭证从 .env 读；未配置返回 False。"""
    app_id = envcfg.get("FEISHU_APP_ID")
    app_secret = envcfg.get("FEISHU_APP_SECRET")
    domain = (envcfg.get("FEISHU_DOMAIN", "https://open.feishu.cn")).rstrip("/")
    chat_id = envcfg.get("FEISHU_CHAT_ID")
    if not app_id or not app_secret or not chat_id:
        print("[push] 未配置 FEISHU_APP_ID/SECRET/CHAT_ID，跳过。", file=sys.stderr); return False
    try:
        tr = requests.post(f"{domain}/open-apis/auth/v3/tenant_access_token/internal",
                           json={"app_id": app_id, "app_secret": app_secret}, timeout=20).json()
        if tr.get("code") != 0:
            print(f"[push] 取飞书 token 失败: {tr}", file=sys.stderr); return False
        token = tr["tenant_access_token"]
        r = requests.post(f"{domain}/open-apis/im/v1/messages", params={"receive_id_type": "chat_id"},
                          headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                          json={"receive_id": chat_id, "msg_type": "interactive",
                                "content": json.dumps(card, ensure_ascii=False)}, timeout=20).json()
    except Exception as e:  # noqa: BLE001
        print(f"[push] 飞书发送异常: {e}", file=sys.stderr); return False
    ok = r.get("code") == 0
    print(f"[push] 已推送到飞书 {chat_id}" if ok else f"[push] 飞书错误: {r}")
    return ok


def _push_webhook(text: str) -> int:
    webhook_send(text)
    return 0


# --- 飞书交互卡片 -----------------------------------------------------------
def _feishu_card(day, stat, insight, posts, url):
    new_n = (stat or {}).get("new", len(posts))
    lib = (stat or {}).get("lib_after", 0)
    el = []
    ov = (insight or {}).get("overview")
    if ov:
        el.append({"tag": "div", "text": {"tag": "lark_md", "content": ov}})
    by_src = (stat or {}).get("new_by_source", {})
    brk = "（" + " · ".join(f"{C.SOURCE_LABELS.get(s, s)} {n}" for s, n in by_src.items()) + "）" if by_src else ""
    el.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**今日新增 {new_n} 条**{brk} · 库存 {lib}"}})
    clusters = (insight or {}).get("clusters", [])[:TOP_CLUSTERS]
    if clusters:
        txt = "\n".join(f"• **{c.get('theme','')}** (~{c.get('count',0)}帖)" for c in clusters)
        el += [{"tag": "hr"}, {"tag": "div", "text": {"tag": "lark_md", "content": f"**📊 今日聚类**\n{txt}"}}]
    if posts:
        rows = "\n".join(f"{i}. [{(p.get('title') or '')[:56]}]({p.get('url')})　🔥{p.get('heat',0)}"
                         for i, p in enumerate(posts[:TOP_POSTS], 1))
        el += [{"tag": "hr"}, {"tag": "div", "text": {"tag": "lark_md", "content": f"**🔥 热帖**\n{rows}"}}]
    focus = (insight or {}).get("focus_insights", (insight or {}).get("platform_insights", []))[:TOP_FOCUS]
    if focus:
        lines = "\n".join(f"▸ {p.get('point','')}" for p in focus)
        el += [{"tag": "hr"}, {"tag": "div", "text": {"tag": "lark_md", "content": f"**🏗️ {C.INSIGHT_FOCUS}**\n{lines}"}}]
    if url:
        el.append({"tag": "action", "actions": [{"tag": "button", "type": "primary",
                   "text": {"tag": "plain_text", "content": "📊 打开完整看板"}, "url": url}]})
    return {"config": {"wide_screen_mode": True},
            "header": {"template": "blue", "title": {"tag": "plain_text", "content": f"📊 {C.PROJECT_TITLE} · {day}"}},
            "elements": el}


def _push_feishu(day, stat, insight, posts) -> int:
    feishu_send_card(_feishu_card(day, stat, insight, posts, _dashboard_url(day)))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--force", action="store_true", help="即使无新增也推送")
    ap.add_argument("--dry-run", action="store_true", help="只打印文本，不发送")
    args = ap.parse_args()
    day = args.date

    provider = envcfg.get("PUSH_PROVIDER") or C.PUSH_PROVIDER
    if provider == "none" and not args.dry_run:
        return 0

    stat = _latest_run_stat(day)
    new_n = (stat or {}).get("new", 0)
    if not args.force and not args.dry_run and new_n <= 0:
        print(f"[push] 当日新增 {new_n} 条，按“仅当有新增”策略跳过。")
        return 0

    insight = _load_insight(day)
    posts = _today_top(day, TOP_POSTS)

    if args.dry_run:
        print(build_text(day, stat, insight, posts))
        return 0
    if provider == "webhook":
        return _push_webhook(build_text(day, stat, insight, posts))
    if provider == "feishu":
        return _push_feishu(day, stat, insight, posts)
    print(f"[push] 未知 PUSH_PROVIDER={provider}，跳过。", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

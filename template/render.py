# -*- coding: utf-8 -*-
"""
render.py —— 读取 posts.jsonl，产出：
  1. out/digest_<date>.md  —— 当日新增帖的表格（标题|来源|模块|摘要|关键词|标签|发布|链接|互动）
  2. out/dashboard.html    —— 自包含可交互看板（内嵌数据 + 原生 JS + 内联 CSS，离线可开）
     顶部每日洞察卡 · 统计 · 运行趋势 · 来源/模块/标签/关键词筛选 · 搜索 · 排序 · 浅深色

所有人可见文案（标题、来源名、洞察"落地启示"标题）均来自 config，换主题无需改本文件。
"""
import argparse
import glob
import json
import os
from collections import Counter, defaultdict
from datetime import date, datetime, timezone

import config as C
import postid_time


def load_latest_insight(day: str):
    """优先当日洞察；当日为空(占位)/缺失则回退到最近一份"有内容"的洞察。"""
    def _read(p):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

    today_path = os.path.join(C.INSIGHTS_DIR, f"insight_{day}.json")
    d = _read(today_path) if os.path.exists(today_path) else None
    if d and d.get("clusters"):
        return d
    for p in sorted(glob.glob(os.path.join(C.INSIGHTS_DIR, "insight_*.json")), reverse=True):
        cand = _read(p)
        if cand and cand.get("clusters"):
            return cand
    return d


def load_posts() -> list:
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
    _add_time_fields(posts)
    return posts


def load_run_stats(limit: int = 20) -> list:
    """读趋势日志，按日期去重(每日留最新 ts)后返回最近 limit 天（时间升序），保证一天一柱。"""
    rows = []
    try:
        with open(C.RUN_STATS_JSONL, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    except FileNotFoundError:
        pass
    by_date = {}
    for r in rows:
        d = r.get("date")
        if not d:
            continue
        if d not in by_date or r.get("ts", "") >= by_date[d].get("ts", ""):
            by_date[d] = r
    deduped = sorted(by_date.values(), key=lambda x: (x.get("date", ""), x.get("ts", "")))
    return deduped[-limit:]


def _add_time_fields(posts: list) -> None:
    """补 created_est(≈发布日期) 与 age_days(帖龄)。reddit 用帖 ID 估算；其它源用已有真实日期。"""
    now = datetime.now(tz=timezone.utc).timestamp()
    today = date.today()
    for p in posts:
        src = p.get("source", "")
        if not p.get("created_est") and src == "reddit":
            p["created_est"] = postid_time.estimate_date(p.get("id", ""))
        ce = p.get("created_est")
        if src != "reddit" and ce:
            try:
                d = datetime.strptime(ce, "%Y-%m-%d").date()
                p["age_days"] = max(0, (today - d).days)
            except ValueError:
                p["age_days"] = None
        elif src == "reddit":
            p["age_days"] = postid_time.age_days(p.get("id", ""), now)
        else:
            p["age_days"] = None
    _add_heat_norm(posts)


def _add_heat_norm(posts: list) -> None:
    """按 source 计算归一化热度分(该源内百分位 0-100)，供跨源公平排序。"""
    by_src = defaultdict(list)
    for p in posts:
        by_src[p.get("source", "")].append(p)
    for src, group in by_src.items():
        ordered = sorted(group, key=lambda x: x.get("heat", 0))
        n = len(ordered)
        for rank, p in enumerate(ordered):
            p["heat_norm"] = round(100 * rank / (n - 1)) if n > 1 else 100


# --- Markdown digest --------------------------------------------------------
def _md_cell(s: str) -> str:
    return (s or "").replace("|", "\\|").replace("\n", "<br>").strip()


def _md_engage(p: dict) -> str:
    src = p.get("source", "")
    eng = p.get("engagement", {}) or {}
    if src == "hn":
        e = f"▲{eng.get('points',0)} 💬{eng.get('num_comments',0)}"
    elif src == "github":
        e = f"⭐{eng.get('stars',0)} 🍴{eng.get('forks',0)} · {eng.get('language') or '?'}"
    elif src == "reddit":
        e = f"👍{p.get('score', 0)} 💬{p.get('comments', 0)}"
    elif src in C.NO_HEAT_SOURCES:
        e = "（无互动数据）"
    else:
        e = f"👍{p.get('score', 0)} 💬{p.get('comments', 0)}"
    return e + f" · 热度{p.get('heat', 0)}"


def render_markdown(posts: list, day: str) -> str:
    todays = [p for p in posts if p.get("digest_date") == day]
    todays.sort(key=lambda x: x.get("heat", 0), reverse=True)
    lines = [
        f"# {C.PROJECT_TITLE} · 每日摘要 {day}",
        "",
        f"当日新增 **{len(todays)}** 条（累计库 {len(posts)} 条）。按热度降序。",
        "",
        "| 标题 | 来源 | 模块 | 内容总结（原帖+讨论） | 关键词 | 趋势/亮点/问题 | 发布(约) | 链接 | 互动 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for p in todays:
        src = p.get("source", "")
        module = "、".join(p.get("module") or [])
        kw = "、".join(p.get("keywords") or [])
        tags = "、".join(p.get("tags") or [])
        summary = _md_cell(p.get("summary") or "（摘要待生成）")
        title = _md_cell(p.get("title"))
        ch = p.get("channel") or ""
        link = f"[原帖]({p.get('url')})" + (f" · {ch}" if ch else "")
        posted = p.get("created_est") or "?"
        age = p.get("age_days")
        posted_cell = f"≈{posted}" + (f"<br>({age}天前)" if age is not None else "")
        lines.append(
            f"| {title} | {C.SOURCE_LABELS.get(src, src)} | {module} | {summary} | {_md_cell(kw)} | "
            f"{_md_cell(tags)} | {posted_cell} | {link} | {_md_engage(p)} |"
        )
    return "\n".join(lines) + "\n"


# --- HTML dashboard ---------------------------------------------------------
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate">
<title>{title}</title>
<style>
  :root {{ --bg:#0f1115; --card:#1a1d24; --line:#2a2f3a; --fg:#e6e8ec; --fg2:#cdd3dc; --mut:#9aa4b2; --acc:#4f9cff; --hot:#ff6b4f; --soft:#232833; }}
  :root[data-theme="light"] {{ --bg:#f4f6f9; --card:#ffffff; --line:#e2e6ec; --fg:#1a1d24; --fg2:#3a414d; --mut:#6b7480; --acc:#2563eb; --hot:#e0492f; --soft:#eef1f6; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--fg); font:14px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"PingFang SC","Microsoft YaHei",sans-serif; }}
  header {{ padding:20px 24px; border-bottom:1px solid var(--line); position:sticky; top:0; background:var(--bg); z-index:10; }}
  h1 {{ margin:0 0 4px; font-size:20px; }}
  .sub {{ color:var(--mut); font-size:13px; }}
  .wrap {{ padding:20px 24px; max-width:1200px; margin:0 auto; }}
  .stats {{ display:flex; gap:12px; flex-wrap:wrap; margin-bottom:16px; }}
  .stat {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px 16px; min-width:110px; }}
  .stat .n {{ font-size:22px; font-weight:700; }}
  .stat .l {{ color:var(--mut); font-size:12px; }}
  .section-title {{ font-size:13px; color:var(--mut); margin:18px 0 8px; text-transform:uppercase; letter-spacing:.5px; }}
  .chips {{ display:flex; gap:8px; flex-wrap:wrap; }}
  .chip {{ background:var(--card); border:1px solid var(--line); border-radius:999px; padding:5px 12px; cursor:pointer; font-size:12px; color:var(--fg); user-select:none; }}
  .chip:hover {{ border-color:var(--acc); }}
  .chip.on {{ background:var(--acc); border-color:var(--acc); color:#fff; }}
  .chip .c {{ color:var(--mut); margin-left:5px; }}
  .chip.on .c {{ color:#dbe9ff; }}
  .kw .chip {{ font-size:12px; }}
  .toolbar {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin:16px 0; }}
  input[type=search], select {{ background:var(--card); border:1px solid var(--line); color:var(--fg); border-radius:8px; padding:8px 10px; font-size:13px; }}
  input[type=search] {{ flex:1; min-width:200px; }}
  .count {{ color:var(--mut); font-size:13px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px; margin-bottom:10px; }}
  .card .top {{ display:flex; justify-content:space-between; gap:12px; align-items:baseline; }}
  .card .title {{ font-size:15px; font-weight:600; }}
  .card .title a {{ color:var(--fg); text-decoration:none; }}
  .card .title a:hover {{ color:var(--acc); }}
  .meta {{ color:var(--mut); font-size:12px; margin:4px 0 8px; }}
  .heat {{ color:var(--hot); font-weight:700; white-space:nowrap; }}
  .badges {{ display:flex; gap:6px; flex-wrap:wrap; margin:6px 0; }}
  .b {{ font-size:11px; padding:2px 8px; border-radius:6px; background:var(--soft); color:var(--mut); border:1px solid var(--line); }}
  .b.mod {{ color:var(--acc); border-color:var(--acc); }}
  .b.tag {{ color:var(--hot); border-color:var(--hot); }}
  .summary {{ margin-top:8px; font-size:13.5px; overflow:hidden; }}
  .summary.clip {{ max-height:52px; }}
  .seg {{ display:flex; gap:8px; padding:5px 0; border-top:1px dashed var(--line); }}
  .seg:first-child {{ border-top:none; }}
  .seg-label {{ flex:0 0 96px; color:var(--acc); font-weight:600; font-size:12px; padding-top:1px; line-height:1.5; }}
  .seg-body {{ flex:1; color:var(--fg2); white-space:pre-wrap; }}
  .summary.plain {{ color:var(--fg2); white-space:pre-wrap; }}
  .toggle {{ color:var(--acc); cursor:pointer; font-size:12px; margin-top:6px; display:inline-block; }}
  .btn {{ background:var(--card); border:1px solid var(--line); color:var(--fg); border-radius:8px; padding:8px 12px; font-size:13px; cursor:pointer; }}
  .btn:hover {{ border-color:var(--acc); }}
  #themeBtn {{ position:absolute; top:20px; right:24px; }}
  .insight {{ background:linear-gradient(135deg, var(--card), var(--bg)); border:1px solid var(--acc); border-radius:14px; padding:18px 20px; margin-bottom:18px; }}
  .insight .ihead {{ display:flex; align-items:center; justify-content:space-between; cursor:pointer; }}
  .insight .ihead h2 {{ margin:0; font-size:17px; }}
  .insight .imeta {{ color:var(--mut); font-size:12px; margin:4px 0 10px; }}
  .insight .overview {{ color:var(--fg2); font-size:14px; margin-bottom:14px; }}
  .insight .ibody {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
  .insight .block {{ background:var(--bg); border:1px solid var(--line); border-radius:10px; padding:12px 14px; }}
  .insight .block.wide {{ grid-column:1 / -1; }}
  .insight .btitle {{ font-size:13px; font-weight:700; color:var(--acc); margin-bottom:8px; letter-spacing:.3px; }}
  .insight .cluster {{ margin-bottom:9px; }}
  .insight .cluster .ct {{ font-weight:600; color:var(--fg); }}
  .insight .cluster .cn {{ color:var(--mut); font-size:12px; margin-left:6px; }}
  .insight .cluster .cs {{ color:var(--fg2); font-size:13px; }}
  .insight .cposts {{ margin:6px 0 4px; padding-left:18px; }}
  .insight .cposts li {{ margin-bottom:4px; font-size:12.5px; }}
  .insight .cposts a {{ color:var(--acc); text-decoration:none; }}
  .insight .cposts a:hover {{ text-decoration:underline; }}
  .insight .cl-toggle {{ margin-top:4px; }}
  .insight ul {{ margin:0; padding-left:18px; }}
  .insight li {{ color:var(--fg2); margin-bottom:5px; font-size:13px; }}
  .insight .pi {{ margin-bottom:10px; }}
  .insight .pi .pp {{ color:var(--fg); font-weight:600; font-size:13.5px; }}
  .insight .pi .pw {{ color:var(--mut); font-size:12.5px; margin-top:2px; }}
  .insight.collapsed .ibody, .insight.collapsed .overview {{ display:none; }}
  @media (max-width:760px) {{ .insight .ibody {{ grid-template-columns:1fr; }} }}
  .trend {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 16px; margin-bottom:16px; }}
  .trend .thead {{ font-size:13px; color:var(--mut); margin-bottom:10px; }}
  .trend .thead b {{ color:var(--fg); }}
  .trend .bars {{ display:flex; align-items:flex-end; gap:4px; height:64px; }}
  .trend .bar {{ flex:1; min-width:6px; background:var(--acc); border-radius:3px 3px 0 0; position:relative; opacity:.85; }}
  .trend .bar:hover {{ opacity:1; }}
  .trend .bar .v {{ position:absolute; top:-15px; left:0; right:0; text-align:center; font-size:10px; color:var(--mut); }}
  .trend .axis {{ display:flex; gap:4px; margin-top:4px; }}
  .trend .axis span {{ flex:1; min-width:6px; text-align:center; font-size:9px; color:var(--mut); overflow:hidden; white-space:nowrap; }}
  footer {{ color:var(--mut); font-size:12px; text-align:center; padding:24px; }}
</style>
</head>
<body>
<header>
  <button class="btn" id="themeBtn">🌙 深色</button>
  <h1>📊 {title}</h1>
  <div class="sub">生成于 {generated} · 来源：{subtitle} · 摘要 &amp; 洞察 by claude</div>
</header>
<div class="wrap">
  <section class="insight" id="insight"></section>
  <div class="stats" id="stats"></div>
  <section class="trend" id="trend"></section>

  <div class="section-title">来源（点击筛选）</div>
  <div class="chips" id="srcChips"></div>

  <div class="section-title">模块（点击筛选）</div>
  <div class="chips" id="modChips"></div>

  <div class="section-title">热门标签（点击筛选）</div>
  <div class="chips" id="tagChips"></div>

  <div class="section-title">高频关键词</div>
  <div class="chips kw" id="kwChips"></div>

  <div class="toolbar">
    <input type="search" id="q" placeholder="搜索标题 / 摘要 / 关键词 …">
    <select id="ch"></select>
    <select id="time">
      <option value="0">全部时间</option>
      <option value="7">近 7 天</option>
      <option value="30">近 30 天</option>
      <option value="90">近 90 天</option>
      <option value="365">近 1 年</option>
    </select>
    <select id="sort">
      <option value="heat_norm">按综合热度(跨源)</option>
      <option value="heat">按平台热度</option>
      <option value="posted">按发布时间(约)</option>
      <option value="date">按抓取日期</option>
      <option value="comments">按评论/回复数</option>
    </select>
    <button class="btn" id="resetBtn">↺ 重置</button>
    <span class="count" id="count"></span>
  </div>

  <div id="list"></div>
</div>
<footer>共 {total} 条 · 点击卡片标题跳原帖</footer>

<script>
const POSTS = {data_json};
const MODULES = {modules_json};
const INSIGHT = {insight_json};
const RUNS = {runs_json};
const SOURCE_LABELS = {source_labels_json};
const INSIGHT_FOCUS = {insight_focus_json};

const state = {{ srcs:new Set(), mods:new Set(), tags:new Set(), kw:new Set(), ch:"", q:"", sort:"heat_norm", maxAge:0 }};

function counter(items) {{
  const m = {{}};
  items.forEach(x => {{ if (x) m[x] = (m[x]||0)+1; }});
  return Object.entries(m).sort((a,b)=>b[1]-a[1]);
}}

function buildChips() {{
  const srcBox = document.getElementById('srcChips');
  counter(POSTS.map(p => p.source)).forEach(([s, n]) =>
    srcBox.appendChild(chip(SOURCE_LABELS[s] || s, n, () => toggle(state.srcs, s))));
  const modBox = document.getElementById('modChips');
  MODULES.forEach(mod => {{
    const n = POSTS.filter(p => (p.module||[]).includes(mod)).length;
    if (n) modBox.appendChild(chip(mod, n, () => toggle(state.mods, mod)));
  }});
  const allTags = [];
  POSTS.forEach(p => (p.tags||[]).forEach(t => allTags.push(t)));
  const tagBox = document.getElementById('tagChips');
  counter(allTags).slice(0, 24).forEach(([t,n]) =>
    tagBox.appendChild(chip(t, n, () => toggle(state.tags, t))));
  const allKw = [];
  POSTS.forEach(p => (p.keywords||[]).forEach(k => allKw.push(k)));
  const kwBox = document.getElementById('kwChips');
  counter(allKw).slice(0, {kw_top}).forEach(([k,n]) =>
    kwBox.appendChild(chip(k, n, () => toggle(state.kw, k))));
  const chSel = document.getElementById('ch');
  chSel.innerHTML = '<option value="">全部频道</option>';
  counter(POSTS.map(p => p.channel)).forEach(([s,n]) => {{
    const o = document.createElement('option'); o.value=s; o.textContent=`${{s}} (${{n}})`; chSel.appendChild(o);
  }});
}}

function chip(label, n, onclick) {{
  const el = document.createElement('span');
  el.className = 'chip';
  el.innerHTML = `${{label}}<span class="c">${{n}}</span>`;
  el.onclick = () => {{ onclick(); el.classList.toggle('on'); render(); }};
  return el;
}}

function toggle(set, v) {{ set.has(v) ? set.delete(v) : set.add(v); }}

function statBox(n, label) {{
  const d = document.createElement('div'); d.className='stat';
  d.innerHTML = `<div class="n">${{n}}</div><div class="l">${{label}}</div>`;
  return d;
}}

function buildStats() {{
  const box = document.getElementById('stats');
  box.appendChild(statBox(POSTS.length, '总帖数'));
  counter(POSTS.map(p => p.source)).forEach(([s, n]) =>
    box.appendChild(statBox(n, SOURCE_LABELS[s] || s)));
  const recent7 = POSTS.filter(p => p.age_days != null && p.age_days <= 7).length;
  box.appendChild(statBox(recent7, '近7天(约)'));
}}

function filtered() {{
  let r = POSTS.slice();
  if (state.srcs.size) r = r.filter(p => state.srcs.has(p.source));
  if (state.mods.size) r = r.filter(p => (p.module||[]).some(m => state.mods.has(m)));
  if (state.tags.size) r = r.filter(p => (p.tags||[]).some(t => state.tags.has(t)));
  if (state.kw.size)   r = r.filter(p => (p.keywords||[]).some(k => state.kw.has(k)));
  if (state.ch)        r = r.filter(p => p.channel === state.ch);
  if (state.maxAge)    r = r.filter(p => p.age_days != null && p.age_days <= state.maxAge);
  if (state.q) {{
    const q = state.q.toLowerCase();
    r = r.filter(p => ((p.title||'')+' '+(p.summary||'')+' '+(p.keywords||[]).join(' ')).toLowerCase().includes(q));
  }}
  const s = state.sort;
  r.sort((a,b) => s==='date' ? (b.digest_date||'').localeCompare(a.digest_date||'')
                 : s==='posted' ? (b.created_est||'').localeCompare(a.created_est||'')
                 : s==='comments' ? (b.comments||0)-(a.comments||0)
                 : s==='heat' ? (b.heat||0)-(a.heat||0)
                 : (b.heat_norm||0)-(a.heat_norm||0));
  return r;
}}

function esc(s) {{ return (s||'').replace(/[&<>]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;'}}[c])); }}

function renderInsight() {{
  const box = document.getElementById('insight');
  const d = INSIGHT || {{}};
  if (!d.overview && !(d.clusters||[]).length) {{ box.style.display = 'none'; return; }}
  const clusters = (d.clusters||[]).map((c, ci) => {{
    const posts = c.posts || [];
    const links = posts.map(p =>
      `<li><a href="${{esc(p.url)}}" target="_blank">${{esc(p.title)}}</a>` +
      `<span class="cn">${{esc(p.channel||'')}} · 🔥${{p.heat||0}}</span></li>`).join('');
    const rel = posts.length
      ? `<span class="toggle cl-toggle" data-ci="${{ci}}">关联帖子 (${{posts.length}}) ▾</span>` +
        `<ul class="cposts" id="cposts-${{ci}}" style="display:none">${{links}}</ul>`
      : '';
    return `<div class="cluster"><span class="ct">${{esc(c.theme)}}</span>` +
           `<span class="cn">~${{c.count||0}}帖</span><div class="cs">${{esc(c.summary)}}</div>${{rel}}</div>`;
  }}).join('');
  const pains = (d.pain_points||[]).map(x => `<li>${{esc(x)}}</li>`).join('');
  const trends = (d.trends||[]).map(x => `<li>${{esc(x)}}</li>`).join('');
  const focus = (d.focus_insights || d.platform_insights || []).map(p =>
    `<div class="pi"><div class="pp">▸ ${{esc(p.point)}}</div><div class="pw">${{esc(p.why)}}</div></div>`).join('');
  const scope = d.scope === 'today' ? '当日新增' : '全库';
  box.innerHTML = `
    <div class="ihead"><h2>🧭 每日洞察</h2><span class="toggle" id="insToggle">收起 ▴</span></div>
    <div class="imeta">${{esc(d.date||'')}} · 分析范围：${{scope}} ${{d.analyzed_count||0}} 帖 · 由 claude 合成</div>
    <div class="overview">${{esc(d.overview||'')}}</div>
    <div class="ibody">
      <div class="block wide"><div class="btitle">📊 聚类分析（共性主题与原因）</div>${{clusters}}</div>
      <div class="block"><div class="btitle">⚠️ 核心痛点</div><ul>${{pains}}</ul></div>
      <div class="block"><div class="btitle">📈 趋势 / 热点</div><ul>${{trends}}</ul></div>
      <div class="block wide"><div class="btitle">🏗️ ${{esc(INSIGHT_FOCUS)}}</div>${{focus}}</div>
    </div>`;
  const tg = document.getElementById('insToggle');
  tg.onclick = () => {{ box.classList.toggle('collapsed');
    tg.textContent = box.classList.contains('collapsed') ? '展开 ▾' : '收起 ▴'; }};
  box.querySelectorAll('.cl-toggle').forEach(t => {{
    t.onclick = () => {{
      const ul = document.getElementById('cposts-' + t.dataset.ci);
      const open = ul.style.display === 'none';
      ul.style.display = open ? 'block' : 'none';
      t.textContent = t.textContent.replace(open ? '▾' : '▴', open ? '▴' : '▾');
    }};
  }});
}}

function renderSummary(text) {{
  if (!text) return '<div class="summary plain">（摘要待生成）</div>';
  const parts = text.split(/(?=[①②③④⑤⑥])/).map(s => s.trim()).filter(Boolean);
  if (parts.length <= 1) return '<div class="summary clip plain">' + esc(text) + '</div>';
  let segs = '';
  parts.forEach(part => {{
    const body = part.replace(/^[①②③④⑤⑥]\\s*/, '');
    const m = body.match(/^([^：:]{{2,14}})[：:]([\\s\\S]*)$/);
    if (m) {{
      segs += '<div class="seg"><span class="seg-label">' + esc(m[1]) +
              '</span><div class="seg-body">' + esc(m[2].trim()) + '</div></div>';
    }} else {{
      segs += '<div class="seg"><div class="seg-body">' + esc(body) + '</div></div>';
    }}
  }});
  return '<div class="summary clip">' + segs + '</div>';
}}

function renderTrend() {{
  const box = document.getElementById('trend');
  const runs = RUNS || [];
  if (!runs.length) {{ box.style.display = 'none'; return; }}
  const maxNew = Math.max(1, ...runs.map(r => r.new || 0));
  const totalNew = runs.reduce((s, r) => s + (r.new || 0), 0);
  const lib = runs[runs.length - 1].lib_after || 0;
  const bars = runs.map(r => {{
    const h = Math.round((r.new || 0) / maxNew * 100);
    const t = `${{r.ts || r.date}}｜新增 ${{r.new||0}}｜原始 ${{r.raw||0}}｜库存 ${{r.lib_after||0}}`;
    return `<div class="bar" style="height:${{Math.max(h,3)}}%" title="${{esc(t)}}"><span class="v">${{r.new||0}}</span></div>`;
  }}).join('');
  const axis = runs.map(r => `<span>${{esc((r.date||'').slice(5))}}</span>`).join('');
  box.innerHTML =
    `<div class="thead">📉 运行趋势 · 最近 <b>${{runs.length}}</b> 次 · 累计新增 <b>${{totalNew}}</b> · 当前库存 <b>${{lib}}</b></div>` +
    `<div class="bars">${{bars}}</div><div class="axis">${{axis}}</div>`;
}}

function render() {{
  const list = document.getElementById('list');
  const rows = filtered();
  document.getElementById('count').textContent = `${{rows.length}} / ${{POSTS.length}} 条`;
  list.innerHTML = '';
  rows.forEach(p => {{
    const card = document.createElement('div'); card.className='card';
    const mods = (p.module||[]).map(m => `<span class="b mod">${{esc(m)}}</span>`).join('');
    const tags = (p.tags||[]).map(t => `<span class="b tag">${{esc(t)}}</span>`).join('');
    const kws  = (p.keywords||[]).map(k => `<span class="b">${{esc(k)}}</span>`).join('');
    const src = p.source;
    const eng = p.engagement || {{}};
    const srcLabel = SOURCE_LABELS[src] || src;
    let metaLine;
    if (src === 'hn') {{
      metaLine = `<b>${{srcLabel}}</b> · ${{esc(p.author||'')}} · ▲${{eng.points||0}} 💬${{eng.num_comments||0}}`;
    }} else if (src === 'github') {{
      metaLine = `<b>${{srcLabel}}</b> · ${{esc(p.author)}} · ⭐${{eng.stars||0}} 🍴${{eng.forks||0}} · ${{esc(eng.language||'')}}`;
    }} else if (src === 'reddit') {{
      metaLine = `<b>${{srcLabel}}</b> · ${{esc(p.channel)}} · u/${{esc(p.author)}} · 👍${{p.score||0}} 💬${{p.comments||0}}`;
    }} else if (src === 'x') {{
      metaLine = `<b>${{srcLabel}}</b> · @${{esc((p.author||'').replace('@',''))}} · 👍${{eng.likes||0}} 🔁${{eng.retweets||0}} 💬${{eng.replies||0}} 👁${{eng.views||0}}`;
    }} else if (src === 'arxiv') {{
      metaLine = `<b>${{srcLabel}}</b> · ${{esc(p.author||'')}} · ${{esc(p.channel||'')}}`;
    }} else {{
      metaLine = `<b>${{srcLabel}}</b>` + (p.channel ? ` · ${{esc(p.channel)}}` : '');
    }}
    metaLine += ` · 发布≈${{esc(p.created_est||'?')}}${{p.age_days!=null?` (${{p.age_days}}天前)`:''}}`;
    card.innerHTML = `
      <div class="top">
        <div class="title"><a href="${{esc(p.url)}}" target="_blank">${{esc(p.title)}}</a></div>
        <div class="heat">🔥 ${{p.heat_norm!=null?p.heat_norm:(p.heat||0)}}</div>
      </div>
      <div class="meta">${{metaLine}}</div>
      <div class="badges">${{mods}}${{tags}}</div>
      ${{renderSummary(p.summary)}}
      <span class="toggle">展开 ▾</span>
      <div class="badges" style="margin-top:8px">${{kws}}</div>`;
    const sm = card.querySelector('.summary'), tg = card.querySelector('.toggle');
    tg.onclick = () => {{ sm.classList.toggle('clip'); tg.textContent = sm.classList.contains('clip') ? '展开 ▾' : '收起 ▴'; }};
    list.appendChild(card);
  }});
}}

document.getElementById('q').addEventListener('input', e => {{ state.q = e.target.value; render(); }});
document.getElementById('ch').addEventListener('change', e => {{ state.ch = e.target.value; render(); }});
document.getElementById('time').addEventListener('change', e => {{ state.maxAge = parseInt(e.target.value, 10); render(); }});
document.getElementById('sort').addEventListener('change', e => {{ state.sort = e.target.value; render(); }});

document.getElementById('resetBtn').onclick = () => {{
  state.srcs.clear(); state.mods.clear(); state.tags.clear(); state.kw.clear();
  state.ch = ''; state.q = ''; state.sort = 'heat_norm'; state.maxAge = 0;
  document.querySelectorAll('.chip.on').forEach(c => c.classList.remove('on'));
  document.getElementById('q').value = '';
  document.getElementById('ch').value = '';
  document.getElementById('time').value = '0';
  document.getElementById('sort').value = 'heat_norm';
  render();
}};

function applyTheme(t) {{
  document.documentElement.dataset.theme = t;
  document.getElementById('themeBtn').textContent = t === 'light' ? '☀️ 浅色' : '🌙 深色';
}}
let theme = localStorage.getItem('chc-theme') || 'dark';
applyTheme(theme);
document.getElementById('themeBtn').onclick = () => {{
  theme = theme === 'light' ? 'dark' : 'light';
  localStorage.setItem('chc-theme', theme);
  applyTheme(theme);
}};

renderInsight(); renderTrend(); buildStats(); buildChips(); render();
</script>
</body>
</html>
"""


def render_html(posts: list, insight: dict = None, runs: list = None) -> str:
    slim = [{
        "id": p.get("id"), "source": p.get("source", ""),
        "title": p.get("title"), "url": p.get("url"),
        "channel": p.get("channel", ""), "author": p.get("author"),
        "score": p.get("score", 0), "comments": p.get("comments", 0),
        "heat": p.get("heat", 0), "heat_norm": p.get("heat_norm", 0),
        "engagement": p.get("engagement", {}),
        "module": p.get("module") or [],
        "summary": p.get("summary"), "keywords": p.get("keywords") or [],
        "tags": p.get("tags") or [], "digest_date": p.get("digest_date"),
        "created_est": p.get("created_est"), "age_days": p.get("age_days"),
    } for p in posts]
    sources = " / ".join(C.SOURCE_LABELS.get(s, s) for s in C.ENABLED_SOURCES)
    return HTML_TEMPLATE.format(
        title=C.PROJECT_TITLE,
        subtitle=sources,
        generated=date.today().isoformat(),
        total=len(posts),
        kw_top=C.KEYWORD_TOP_N,
        data_json=json.dumps(slim, ensure_ascii=False),
        modules_json=json.dumps(C.MODULES, ensure_ascii=False),
        source_labels_json=json.dumps(C.SOURCE_LABELS, ensure_ascii=False),
        insight_focus_json=json.dumps(C.INSIGHT_FOCUS, ensure_ascii=False),
        insight_json=json.dumps(insight or {}, ensure_ascii=False),
        runs_json=json.dumps(runs or [], ensure_ascii=False),
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date.today().isoformat())
    args = ap.parse_args()
    C.ensure_dirs()

    posts = load_posts()
    insight = load_latest_insight(args.date)
    runs = load_run_stats()
    md = render_markdown(posts, args.date)
    md_path = f"{C.OUT_DIR}/digest_{args.date}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md)

    html = render_html(posts, insight, runs)
    html_path = f"{C.OUT_DIR}/dashboard.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"[render] {len(posts)} 条 -> {md_path} | {html_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

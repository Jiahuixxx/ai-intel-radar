# -*- coding: utf-8 -*-
"""
fetch.py —— 多源抓取编排器。

按 config.ENABLED_SOURCES 依次跑各平台适配器（fetch_hn / fetch_rss / …），
每个适配器写自己的 data/raw/raw_<source>_<date>.json；本编排器汇总为**一条**
趋势日志（data/run_stats.jsonl，含 new_by_source），保证趋势图一天一柱。

接新平台 = 写一个 fetch_<source>.py（暴露 run(day, seen) -> (kept, stats)）
          注册进下面的 ADAPTERS + 加进 config.ENABLED_SOURCES。见 references/adapters.md。
"""
import functools
from datetime import date

import config as C
import pipeline_common as PC

# 各源适配器：run(day, seen) -> (kept_list, stats)
ADAPTERS = {}


def _register():
    """按需导入，避免可选源（缺依赖）拖垮默认路径。"""
    import fetch_hn
    ADAPTERS["hn"] = fetch_hn.run
    import fetch_rss
    ADAPTERS["rss"] = fetch_rss.run
    if "arxiv" in C.ENABLED_SOURCES:
        import fetch_arxiv
        ADAPTERS["arxiv"] = fetch_arxiv.run
    if "github" in C.ENABLED_SOURCES:
        import fetch_github
        ADAPTERS["github"] = fetch_github.run
    if "reddit" in C.ENABLED_SOURCES:
        import fetch_reddit
        ADAPTERS["reddit"] = fetch_reddit.run
    if "x" in C.ENABLED_SOURCES:
        import fetch_x
        ADAPTERS["x"] = fetch_x.run
    if "discord" in C.ENABLED_SOURCES:
        import fetch_discord
        ADAPTERS["discord"] = fetch_discord.run
    if any(s == "web" or s in getattr(C, "WEB_CFG", {}) for s in C.ENABLED_SOURCES):
        import fetch_web_search
        for _src in getattr(C, "WEB_CFG", {}):
            ADAPTERS[_src] = functools.partial(fetch_web_search.run, site=_src)
        ADAPTERS.setdefault("web", fetch_web_search.run)


def main() -> int:
    C.ensure_dirs()
    _register()
    day = date.today().isoformat()
    seen = PC.load_seen()   # 命名空间 "source:id"

    per_source = {}
    for src in C.ENABLED_SOURCES:
        run_fn = ADAPTERS.get(src)
        if not run_fn:
            print(f"[fetch] 未知/未启用源 {src}，跳过。")
            continue
        try:
            kept, stats = run_fn(day, seen)
        except Exception as e:  # noqa: BLE001 —— 单源失败不拖垮整体
            print(f"[fetch] 源 {src} 抓取异常：{e}")
            continue
        per_source[src] = {"kept": kept, "stats": stats}

    PC.log_run_stats(day, per_source)
    total = sum(len(v["kept"]) for v in per_source.values())
    brk = " / ".join(f"{s}:{len(v['kept'])}" for s, v in per_source.items()) or "无"
    print(f"[fetch] 本次新增合计 {total}（{brk}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# -*- coding: utf-8 -*-
"""
prune.py —— 库存清理：淘汰旧帖，防止 data/posts.jsonl 无限膨胀。

删除规则（有热度的源；帖龄按发布时间）：
  (帖龄≥半年 且 heat<PRUNE_HEAT_LOW) 或 (帖龄≥1年) 或 (heat<PRUNE_HEAT_MIN)
无热度源（config.NO_HEAT_SOURCES，如 rss）无热度信号 → 只按 发布日/入库日 ≥ PRUNE_NOHEAT_AGE_DAYS 清。

帖龄来源：reddit 用 postid_time 估算；其它源用 created_est；都没有 → 时间类规则跳过。
写回按 heat 降序；**不动 seen_ids.json**——被删旧帖仍留在去重台账，避免下次又被捞回。

用法：python3 prune.py [--date YYYY-MM-DD] [--dry-run]
"""
import argparse
import json
import shutil
from collections import Counter
from datetime import date, datetime, time, timezone

import config as C
import postid_time

NO_HEAT_SOURCES = set(C.NO_HEAT_SOURCES)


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


def _age_days(post: dict, ref_date: date, ref_epoch: float):
    src = post.get("source", "")
    if src == "reddit":
        return postid_time.age_days(post.get("id", ""), ref_epoch)
    ce = post.get("created_est")
    if ce:
        try:
            d = datetime.strptime(ce, "%Y-%m-%d").date()
            return max(0, (ref_date - d).days)
        except ValueError:
            return None
    return None


def _lib_age_days(post: dict, ref_date: date):
    dd = post.get("digest_date")
    if dd:
        try:
            d = datetime.strptime(str(dd), "%Y-%m-%d").date()
            return max(0, (ref_date - d).days)
        except ValueError:
            return None
    return None


def prune_reason(post: dict, ref_date: date, ref_epoch: float):
    src = post.get("source", "")
    heat = post.get("heat", 0) or 0
    if src in NO_HEAT_SOURCES:
        age = _age_days(post, ref_date, ref_epoch)
        if age is None:
            age = _lib_age_days(post, ref_date)
        if age is not None and age >= C.PRUNE_NOHEAT_AGE_DAYS:
            return "无热度源(发布/入库)≥%d天" % C.PRUNE_NOHEAT_AGE_DAYS
        return None
    age = _age_days(post, ref_date, ref_epoch)
    if age is not None and age >= C.PRUNE_AGE_YEAR_DAYS:
        return "帖龄≥1年"
    if age is not None and age >= C.PRUNE_AGE_HALF_DAYS and heat < C.PRUNE_HEAT_LOW:
        return "半年+低热(heat<%d)" % C.PRUNE_HEAT_LOW
    if heat < C.PRUNE_HEAT_MIN:
        return "heat<%d" % C.PRUNE_HEAT_MIN
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=date.today().isoformat(), help="判定帖龄的参照日，默认今天")
    ap.add_argument("--dry-run", action="store_true", help="只统计不删除")
    args = ap.parse_args()

    ref_date = datetime.strptime(args.date, "%Y-%m-%d").date()
    ref_epoch = datetime.combine(ref_date, time.min, tzinfo=timezone.utc).timestamp()

    posts = _load_posts()
    if not posts:
        print("[prune] posts.jsonl 为空，跳过。")
        return 0

    kept, pruned = [], []
    by_source, by_reason = Counter(), Counter()
    for p in posts:
        reason = prune_reason(p, ref_date, ref_epoch)
        if reason:
            pruned.append(p)
            by_source[p.get("source", "?")] += 1
            by_reason[reason] += 1
        else:
            kept.append(p)

    tag = "[prune][dry-run]" if args.dry_run else "[prune]"
    print(f"{tag} 参照日={args.date} | 总 {len(posts)} → 保留 {len(kept)} / 删除 {len(pruned)}")
    if pruned:
        print(f"{tag} 按源: " + " · ".join(f"{s} {n}" for s, n in by_source.most_common()))
        print(f"{tag} 按原因: " + " · ".join(f"{r} {n}" for r, n in by_reason.most_common()))

    if args.dry_run or not pruned:
        return 0

    shutil.copy(C.POSTS_JSONL, C.POSTS_JSONL + ".bak_prune")
    kept.sort(key=lambda x: x.get("heat", 0), reverse=True)
    with open(C.POSTS_JSONL, "w", encoding="utf-8") as f:
        for rec in kept:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"{tag} 已重写 posts.jsonl（备份 .bak_prune）；seen_ids 未改动。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

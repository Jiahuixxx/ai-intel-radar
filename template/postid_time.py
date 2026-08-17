# -*- coding: utf-8 -*-
"""
postid_time.py —— 由 Reddit 帖 ID(base36 全局单调递增) 估算发帖时间。

仅 reddit 源用到。原理：Reddit 帖 id36 是全局自增计数器，转成整数后与创建时间单调对应。
用一组「id36 ↔ 已知日期」锚点做分段线性插值 / 端点外推。

精度：近端(锚点密集处)误差约 ±1 天；远端(锚点稀疏处)可能 ±1~2 周。返回值一律视为估算，展示标 "≈"。
提升精度：往 ANCHORS 里加更多「id36 ↔ 已知日期」锚点即可（保持 int(id36) 单调递增）。
获取锚点：随手翻几个已知发帖日期的 Reddit 帖，记下其 id36 与日期。
"""
from datetime import datetime, timezone

# (id36, "YYYY-MM-DD")；按时间升序，务必保持 int(id36) 单调递增
ANCHORS = [
    ("10uotih", "2023-02-05"),
    ("1fjo8on", "2024-09-18"),
    ("1hi4foh", "2024-12-19"),
    ("1iizkv0", "2025-02-06"),
    ("1ixv8rx", "2025-02-25"),
    ("1ozkmws", "2025-11-17"),
    ("1t70xws", "2026-05-08"),
    ("1ul1x63", "2026-07-02"),
    ("1v0xtg4", "2026-07-20"),
    ("1v56b7h", "2026-07-24"),
    ("1v7l9bc", "2026-07-27"),
]


def _to_int(id36: str) -> int:
    return int(str(id36).lower(), 36)


def _epoch(d: str) -> float:
    return datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()


_PTS = sorted(((_to_int(i), _epoch(d)) for i, d in ANCHORS), key=lambda x: x[0])


def estimate_epoch(id36: str):
    try:
        x = _to_int(id36)
    except (ValueError, TypeError):
        return None
    pts = _PTS
    if x <= pts[0][0]:
        (x0, t0), (x1, t1) = pts[0], pts[1]
    elif x >= pts[-1][0]:
        (x0, t0), (x1, t1) = pts[-2], pts[-1]
    else:
        for k in range(1, len(pts)):
            if x <= pts[k][0]:
                (x0, t0), (x1, t1) = pts[k - 1], pts[k]
                break
    if x1 == x0:
        return t0
    return t0 + (t1 - t0) * (x - x0) / (x1 - x0)


def estimate_date(id36: str):
    e = estimate_epoch(id36)
    return datetime.fromtimestamp(e, tz=timezone.utc).strftime("%Y-%m-%d") if e else None


def age_days(id36: str, ref_epoch: float = None):
    e = estimate_epoch(id36)
    if e is None:
        return None
    if ref_epoch is None:
        ref_epoch = datetime.now(tz=timezone.utc).timestamp()
    return max(0, int((ref_epoch - e) / 86400))


if __name__ == "__main__":
    for i in ("1v7l9bc", "1ul1x63", "1ixv8rx", "10uotih"):
        print(i, "->", estimate_date(i), f"(≈{age_days(i)}d ago)")

# -*- coding: utf-8 -*-
"""
fetch_discord.py —— Discord 适配器（**进阶，默认停用**）。

⚠️ Discord 公开服务器无法匿名爬取：读取频道消息需要一个 **bot**，且该 bot 必须已被拉进目标服务器、
授予 Read Messages / Read Message History 权限。因此本适配器默认是一个**预留接口的 stub**：
未配置 `DISCORD_BOT_TOKEN`（放 .env）时直接跳过；配置了也只提示尚未实现频道抓取，返回空。

要启用：
  1. 在 Discord Developer Portal 建一个 bot，拿到 token，填进 .env 的 DISCORD_BOT_TOKEN；
  2. 把 bot 邀请进目标服务器；把要抓的频道 id 列进 config（自行加 DISCORD_CHANNELS）；
  3. 用 `requests` 调 `GET https://discord.com/api/v10/channels/{id}/messages`
     （header: Authorization: Bot <token>），把每条消息映射成统一记录结构（见 references/adapters.md）。
     互动数据可用 reactions 计数当 heat；无则把 "discord" 留在 config.NO_HEAT_SOURCES。

run(day, seen) -> (kept, stats)；约定同其它适配器。
"""
import sys

import config as C          # noqa: F401  (供启用后读取 DISCORD_* 配置)
import pipeline_common as PC
import envcfg


def run(day: str, seen: set):
    stats = {"raw": 0, "irrelevant": 0, "dead": 0, "dup": 0}
    token = envcfg.get("DISCORD_BOT_TOKEN")
    if not token:
        print("    [discord] 未配置 DISCORD_BOT_TOKEN，跳过（见 fetch_discord.py 顶部说明）。", file=sys.stderr)
        PC.write_raw("discord", [], day)
        return [], stats
    print("    [discord] 已检测到 token，但频道抓取尚未实现——这是预留接口。"
          "请按 fetch_discord.py 顶部说明补全 messages 抓取。", file=sys.stderr)
    PC.write_raw("discord", [], day)
    return [], stats

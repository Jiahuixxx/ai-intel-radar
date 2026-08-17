# 运维规则（踩过的坑，别重犯）

这些规则来自一套长期在线运行的同类流水线，很多是**非显然的、用故障换来的**。改动前先读懂"为什么"。

## 规则速查

| # | 规则 | 一句话 |
|---|---|---|
| 1 | `claude -p` 三道安全阀 | 超时→哨兵不二分；解析失败最多二分一层；全局预算兜底 |
| 2 | 运行锁 + 陈旧锁自动清 | 防并发；防某次卡死永久阻塞后续定时 |
| 3 | 去重命名空间 `source:id` | 跨源 id 不撞车；仅摘要成功者入 seen |
| 4 | prune 不动 seen_ids | 否则被删旧帖下次又被捞回 |
| 5 | 跨源热度归一化 | 按源内百分位排序，避免某源霸榜 |
| 6 | 无热度源豁免 | RSS 等 heat=0 的源不按热度误删，按发布日清 |
| 7 | 相关性三层把关 | 负面词 > 白/黑名单 > 反垃圾 > 强信号词；歧义靠负面词收敛 |
| 8 | 当日残缺 → 会话内 backfill | 端点降级致大批失败时的应急补跑法 |
| 8b | 批量解析失败率高 | 长输出被截 → 降 SUMMARY_BATCH / 缩 body；已内置截断打捞 |
| 9 | 引擎一键切换 | `config.ENGINE = claude_cli`(免key) / `anthropic_api`(填key) |
| 10 | 定时错过不自动补 | 关机时段错过的需手动补跑 |

---

## 1. `claude -p` 摘要的三道安全阀（最重要）

摘要/洞察用 headless `claude -p`。它的端点在被密集重跑时会**超时或降级**，历史上引发过"永久阻塞"事故。三道阀缺一不可：

- **超时 → 哨兵，不二分**：`summarize._call_claude` 超时返回字符串 `"TIMEOUT"`，`_summarize_batch` 见到它**整批放弃、留待下次**，绝不把批二分重试。
  - 为什么：早期实现里超时会触发二分重试（8→4→2→1），每层都超时 → 指数级爆炸，累计几十小时占着运行锁，导致后续定时任务全被跳过。分裂救不了"卡顿的端点"，只会雪上加霜。
- **解析失败 → 最多二分一层**：只有当返回的是坏 JSON（`None`）时才二分，且 `depth < 1` 限一层。防止跑飞。
- **全局时间预算**：`SUMMARY_BUDGET_SEC`（默认 1800s）。超预算则剩余帖留待下次，保证单次运行有上界，永不永久阻塞流水线。

`insights.py` 的大 prompt 更易间歇性挂起，故它有**独立**的 `INSIGHTS_TIMEOUT_SEC`（默认 300s，不被 summarize 的短超时连累），且失败时**不覆盖**已有的好洞察、渲染时回退到最近一份非空洞察。

> **教训：别在短时间内密集重跑全量**（会压垮 `claude -p` 端点）。日常靠增量即可。

---

## 2. 运行锁 + 陈旧锁自动清除

`run.sh` 用 `mkdir data/.run.lock`（原子操作）保证同一时刻只跑一个（定时 vs 手动不并发）。
**陈旧锁（>3h，判定为卡死的运行）自动清除**——否则某次卡死会让之后所有定时任务永久 `exit 0` 跳过。

排查：`ls data/.run.lock`（残留？）、`ps aux | grep summarize`、看 `run_stats.jsonl` 是否停更。手动清：`rmdir data/.run.lock`。

---

## 3. 去重命名空间：`source:id`

`pipeline_common.seen_key(source, id)` 用 `"source:id"` 命名空间，避免跨平台 id 撞车（HN 的数字 id 可能与别的源相同）。
**只有摘要成功的帖才入 `seen_ids.json`**；摘要失败者不入账，下次会被重新抓取重试。`posts.jsonl` 按 id 覆盖更新（新盖旧）。

---

## 4. prune 不动 seen_ids

`prune.py` 删旧帖后，**故意不动 `seen_ids.json`**——被删的旧帖仍留在去重台账里，否则下次抓取又把它们捞回来，白删。删前自动备份 `posts.jsonl.bak_prune`。

---

## 5. 跨源热度归一化

不同源的热度尺度天差地别（GitHub star 上千 vs HN points 几百 vs RSS 恒 0）。直接按 `heat` 排序会让某一源霸榜。
`render._add_heat_norm` 按**每个源内的百分位(0-100)** 计算 `heat_norm`，看板默认按它排序，跨源才公平。

---

## 6. 无热度源（NO_HEAT_SOURCES）

RSS / 纯站点搜索这类源**没有互动数据**，heat 恒为 0——这**不是"冷门"信号**，不能按热度过滤/清理，否则会被误删光。

- `pipeline_common.is_dead` 对 `NO_HEAT_SOURCES` 内的源直接返回 `False`（只靠相关性把关）。
- `prune.py` 对它们跳过热度规则，改按**发布日/入库日 ≥ `PRUNE_NOHEAT_AGE_DAYS`** 清。
- ⚠️ 无热度源在看板"按综合热度"视图会排到最后——查看时**按来源筛选它，或改按发布时间排序**。

---

## 7. 相关性三层把关（词表歧义是大坑）

`is_relevant` 顺序：负面词（最高优先级）→ 频道白/黑名单（仅 `ALLOWLIST_SOURCES`）→ 反垃圾（仅 `SPAM_SOURCES`）→ 强信号词。

- **强信号词表留空 = 不过滤**（默认，方便先跑起来）。聚焦某主题时务必填几个强信号词提信噪比。
- **同形歧义**要用 `NEGATIVE_TERMS` 收敛。例如追踪 "quant"（量化交易）时会误收「模型量化 quantization / KV cache / QNT 代币」——靠负面词剔除；"agent"（AI agent）会误收「保险经纪 / 房产中介 free agent」。你的主题若有歧义词，同理处理。
- **别把词表放得太宽**：裸类别词（如 "options"、"trading"）会放进大量跑题帖。只放"强信号"短语。

---

## 8. 当日大面积超时 → 会话内 backfill（应急）

哨兵防住了"永久阻塞"，但没防住"某天 `claude -p` 端点降级导致当天大批摘要失败→当天残缺"。缺自动补跑时的应急法（已验证）：

1. 导出当天 `posts.jsonl` 中 `digest_date==当天 且 summarized==False` 的帖（body 截 ~1500、讨论截 ~2500）为一个 pending 文件；
2. 让**交互态的 Claude**（不是 headless）直接按 summarize 的 ①②③ 结构生成 module/summary/keywords/tags；
3. 按 id 合并回 `posts.jsonl`（置 `summarized=True`、入 seen、按 heat 重排）；
4. 重跑 `render.py` / `publish.py` / `push.py --force`。

> 根因是该时段 `claude -p` 端点超时/降级、与交互会话冲突——非代码 bug。

### 8b. 批量摘要「解析失败率高」（如 8 批挂 7 批、58 抓→18 成功）

这是**长输出被截断**导致 JSON 不完整，最常见于批太大 / body 太长。已内置三重缓解，按需再调：

1. **调小 `config.SUMMARY_BATCH`**（默认已从 8 降到 **5**）——每次输出更短，最不易被截。仍高就再降到 3。
2. **缩短喂入长度**：`summarize.py` 顶部 `BODY_MAX`（默认 1200）/ `COMMENTS_MAX`（默认 1800）调小。
3. **截断打捞（已内置）**：`_extract_json_array` 在整数组解析失败时，会用花括号配对**逐个提取截断前已完整的 `{...}` 对象**，把"整批全丢"降为"只丢被截的最后一两条"。
4. 若用 `anthropic_api` 引擎，调大 `config.ANTHROPIC_MAX_TOKENS`（默认 4096）也能减少截断。

排查：把某批 prompt 存下来手动 `claude -p` 看输出是否被截 / 是否夹带 markdown 说明文字（`_extract_json_array` 会剥 ```​` 围栏，但夹在中间的散文会干扰）。

---

## 9. 摘要引擎：`claude_cli` ↔ `anthropic_api` 一键切换

摘要/洞察/周报共用 `llm.py`，引擎由 `config.ENGINE` 决定：

- **`claude_cli`（默认）**：headless `claude -p`，复用本机 Claude 登录态，**无需 API key**。需机器上装了 `claude` CLI。
- **`anthropic_api`**：走 Anthropic Messages API。没装 `claude` CLI（或用别的 agent）时用它——`config.ENGINE = "anthropic_api"`，`.env` 填 `ANTHROPIC_API_KEY`，模型取 `CLAUDE_MODEL` 或 `ANTHROPIC_MODEL`（默认 `claude-sonnet-4-6`），可调 `ANTHROPIC_MAX_TOKENS`。

两种引擎都保留同一套安全阀（超时哨兵 / 预算 / 截断打捞），切换只改 `config.ENGINE` 一行。要接其它 LLM（OpenAI 兼容端点等）：在 `llm.py` 加一个 `_your_engine(prompt, timeout)` 分支即可，其余管道不用动。

---

## 10. 定时任务错过不自动补

macOS launchd / Linux cron 的用户级任务在**登录/开机**状态才按时触发；关机时段错过的**不自动补跑**。需要时手动 `bash run.sh`。详见 `scheduling.md`（systemd timer 的 `Persistent=true` 可补跑一次）。

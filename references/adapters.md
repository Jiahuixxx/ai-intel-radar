# 数据源适配器：契约与如何新增

流水线是「**编排器 + 适配器**」架构：`fetch.py` 按 `config.ENABLED_SOURCES` 跑各源适配器，每个适配器只管「抓取 + 解析成统一结构」；其后 summarize / prune / insights / render / push **完全源无关**，靠记录里的 `source` 字段贯通。**接新平台 = 只写一个 `fetch_<source>.py`。**

---

## 统一记录结构（适配器必须产出）

```python
{
  "id": str,               # 源内唯一 id（去重键，配 seen_key(source, id) 命名空间）
  "source": str,           # 源名，对应 config.SOURCE_LABELS 的 key
  "title": str,
  "url": str,
  "channel": str,          # 频道/分区/来源细分（HN="Hacker News"、reddit=版块、RSS=feed名、github=语言）；无则空串
  "author": str,
  "score": int,            # 赞/点数（无则 0）
  "comments": int,         # 评论/回复数（无则 0）
  "heat": int,             # 热度分；无互动数据的源填 0（并把 source 加进 config.NO_HEAT_SOURCES）
  "created_est": str|None,  # 发布日期 "YYYY-MM-DD"（拿得到就填真实值，利于时间筛选/清理）
  "body": str,             # 正文/摘要（喂给 LLM）
  "comments_text": str,    # 讨论区文本（无则空串）
  "engagement": dict,      # 原始平台指标（自由字段，摘要 meta 行与看板会用到）
  "query_modules": [str],  # 命中的分类（来自查询配置的 module）
  "query_keywords": [str], # 命中的查询词
}
```

入口签名：`run(day: str, seen: set) -> (kept_list, stats)`，其中 `stats = {"raw":N, "irrelevant":N, "dead":N, "dup":N}`；末尾调用 `pipeline_common.write_raw(source, kept, day)`。

---

## 内置适配器

| 源 | 文件 | 依赖 | 说明 |
|---|---|---|---|
| `hn` | `fetch_hn.py` | 无（stdlib） | Hacker News Algolia API，免 key。**默认源** |
| `rss` | `fetch_rss.py` | 无（stdlib） | 通用 RSS/Atom，无互动数据 → heat=0（NO_HEAT）。**默认源** |
| `github` | `fetch_github.py` | `requests` | REST search，高星仓库当精华帖；token 放 `.env` 的 `GITHUB_TOKEN`（可选） |
| `reddit` | `fetch_reddit.py` | AnySearch CLI | 绕过 reddit 403；含 `postid_time` 反推发帖时间。**可选** |
| `web` | `fetch_web_search.py` | AnySearch CLI | `site:<域>` 通用站点搜索，无互动数据。**可选** |

> **AnySearch 依赖**：`reddit` / `web` 源依赖本机 AnySearch CLI（`config.ANYSEARCH_CLI` 指向其 `anysearch_cli.py`）。未安装时这两个适配器打印警告并返回空，**不影响默认源**。密集查询会耗尽匿名额度，可在 AnySearch 侧配 key 提额。

---

## 新增一个源（3 步）

**1. 写 `fetch_<yoursource>.py`**，实现 `run(day, seen)`，产出上面的统一结构，末尾 `PC.write_raw("<yoursource>", kept, day)`。
- 有互动数据：`heat = C.heat_score(score, comments)`。
- 无互动数据：`heat = 0`，并把 `"<yoursource>"` 加进 `config.NO_HEAT_SOURCES`。
- 逐条按 `PC.is_relevant / PC.is_dead / seen` 过滤（照抄 `fetch_hn.py` 的循环即可）。

**2. 在 `fetch.py` 的 `_register()` 里注册**：`ADAPTERS["<yoursource>"] = fetch_<yoursource>.run`（可选源建议按 `ENABLED_SOURCES` 条件导入，避免缺依赖拖垮默认路径）。

**3. 在 `config.py`** 加 `"<yoursource>"` 到 `ENABLED_SOURCES`、加 `SOURCE_LABELS` 展示名、以及该源的查询配置。

> `summarize` 会自动读取当天所有 `raw_*_<date>.json`；`render` 的卡片 meta 行对未知源有通用兜底分支（`<Label> · <channel>`），无需改渲染即可显示。要为新源定制 meta 展示，在 `summarize._meta_line` 与 `render.py` 的 metaLine 分支各加一条即可。

---

## 照着抄哪一个

| 你的源类型 | 参考实现 |
|---|---|
| 有互动数据（分数/评论） | `fetch_hn.py` |
| 无互动数据（只有标题/正文/时间） | `fetch_rss.py` |
| REST API + token | `fetch_github.py` |
| 外部 CLI / 代理 | `fetch_reddit.py` |

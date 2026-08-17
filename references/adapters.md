# 数据源适配器：契约与如何新增

流水线是「**编排器 + 适配器**」架构：`fetch.py` 按当前 `config.TRACK` 预设的 `sources`（摊到 `config.ENABLED_SOURCES`）跑各源适配器，每个适配器只管「抓取 + 解析成统一结构」；其后 summarize / prune / insights / render / push **完全源无关**，靠记录里的 `source` 字段贯通。**接新平台 = 只写一个 `fetch_<source>.py`。**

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
| `hn` | `fetch_hn.py` | 无（stdlib） | Hacker News Algolia API，免 key。**免密核心** |
| `arxiv` | `fetch_arxiv.py` | `requests` | arXiv 官方 API，免 key；论文当精华帖，heat=0（NO_HEAT）。**免密核心** |
| `github` | `fetch_github.py` | `requests` | REST search，高星仓库当精华帖；token 放 `.env` 的 `GITHUB_TOKEN`（可选）。**免密核心** |
| `rss` | `fetch_rss.py` | 无（stdlib） | 通用 RSS/Atom，无互动数据 → heat=0（NO_HEAT） |
| `reddit` | `fetch_reddit.py` | AnySearch CLI | 绕过 reddit 403；含 `postid_time` 反推发帖时间 |
| `x` | `fetch_x.py` | AnySearch CLI | X/Twitter x_top，带 likes/RT/replies/views；反垃圾见 `SPAM_TERMS` |
| `tradingview`·`quantconnect`·`xiaohongshu`·`csdn` | `fetch_web_search.py` | AnySearch CLI | `site:<域>` 站点搜索（配置在 `WEB_CFG`），无互动数据（NO_HEAT） |
| `discord` | `fetch_discord.py` | bot token | **进阶 stub**：需自建 bot 并拉进服务器，默认跳过；预留接口见文件顶部 |

> **AnySearch 依赖**：`reddit` / `x` / 各 `WEB_CFG` 站点源依赖本机 AnySearch CLI（`config.ANYSEARCH_CLI`）。未安装时这些适配器打印警告并返回空，**不影响免密核心源（hn/arxiv/github）**。密集查询会耗尽匿名额度，可在 AnySearch 侧配 key 提额。
> **Discord**：公开服务器无法匿名爬，需 bot；`fetch_discord.py` 是预留接口 stub，按其顶部说明补全。

---

## 新增一个源（3 步）

**1. 写 `fetch_<yoursource>.py`**，实现 `run(day, seen)`，产出上面的统一结构，末尾 `PC.write_raw("<yoursource>", kept, day)`。
- 有互动数据：`heat = C.heat_score(score, comments)`。
- 无互动数据：`heat = 0`，并把 `"<yoursource>"` 加进 `config.NO_HEAT_SOURCES`。
- 逐条按 `PC.is_relevant / PC.is_dead / seen` 过滤（照抄 `fetch_hn.py` 的循环即可）。

**2. 在 `fetch.py` 的 `_register()` 里注册**：`ADAPTERS["<yoursource>"] = fetch_<yoursource>.run`（可选源建议按 `ENABLED_SOURCES` 条件导入，避免缺依赖拖垮免密核心路径）。

**3. 在 `config.py`** 把 `"<yoursource>"` 加进目标 TRACK 预设的 `sources`、在 `SOURCE_LABELS` 加展示名、在预设里加该源的查询配置（`<yoursource>_queries` 或 `web_cfg`）。无互动数据的源记得进 `NO_HEAT_SOURCES`。

> `summarize` 会自动读取当天所有 `raw_*_<date>.json`；`render` 的卡片 meta 行对未知源有通用兜底分支（`<Label> · <channel>`），无需改渲染即可显示。要为新源定制 meta 展示，在 `summarize._meta_line` 与 `render.py` 的 metaLine 分支各加一条即可。

---

## 照着抄哪一个

| 你的源类型 | 参考实现 |
|---|---|
| 有互动数据（分数/评论） | `fetch_hn.py` |
| 无互动数据（只有标题/正文/时间） | `fetch_rss.py` |
| REST API + token | `fetch_github.py` |
| 外部 CLI / 代理 | `fetch_reddit.py` |

---

## 接入 AnySearch CLI（reddit / x / tradingview / quantconnect / xiaohongshu / csdn）

这些源都经 **AnySearch CLI** 抓取（reddit/x 走垂搜，站点源走 general `site:`）。**没接好 = 这几源恒为 0**（适配器会打印 `未找到 AnySearch CLI …，跳过` 并返回空，不影响免密核心 hn/arxiv/github）。

**接入 3 步**：
1. 安装 AnySearch CLI（一个独立的搜索工具/skill），得到它的 `anysearch_cli.py`。
2. 把 `config.ANYSEARCH_CLI` 指向该脚本的**绝对路径**（默认 `~/.claude/skills/anysearch/scripts/anysearch_cli.py`）。
3. 自检：
   ```bash
   python3 <ANYSEARCH_CLI> search "AI trading" -m 3          # general 应返回若干 "### N. 标题"
   python3 template/fetch_reddit.py 2>&1 | tail -3           # 看是否真的抓到（需先 ensure dirs 或经 fetch.py）
   ```

**为何 reddit/x/tv/qc = 0？逐条排查**：
- **路径不对/没装** → `ls <ANYSEARCH_CLI>` 不存在。装好并修正 `config.ANYSEARCH_CLI`。
- **额度耗尽** → 匿名日额度会被多源密集查询跑爆。给 AnySearch 配 key 提额（通常在其自己的 `.env`，如 `~/.claude/skills/anysearch/.env` 的 `ANYSEARCH_API_KEY`）。
- **query 太窄/相关性过严** → 原始抓到但被 `is_relevant` 全滤掉（看日志 `原始 N | 无关 N`）。放宽预设 `*_queries` 或 `lexicon`；reddit 可往 `reddit_allowlist` 加版块。
- **垂搜 vs general 传参不同**：reddit/x 传 `-d/-s/--sdp`（见 `fetch_reddit.py`/`fetch_x.py`），站点源**不传** `-d/-s`（见 `fetch_web_search.py`）。自定义时别搞混。

> 不想依赖 AnySearch？把这些源从 TRACK 的 `sources` 里去掉，只留免密的 `hn/arxiv/github`（+可选 `rss`）也能跑出有料的看板。

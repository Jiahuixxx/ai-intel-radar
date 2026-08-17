# 我的社区精华帖流水线（实例）

这是从 `community-highlights-crawler` 模板复制出来的一份**可运行实例**。改 `config.py` 即为你的社区服务。

## 快速上手

```bash
# 1. （可选）装依赖：默认 hn+rss 源纯标准库无需装；用 github/发布/推送才需要
pip3 install -r requirements.txt

# 2. （可选）配置凭证：只在要发布/推送时才需要
cp .env.example .env    # 然后按需填写

# 3. 跑起来（默认抓 Hacker News + RSS，用本机 claude -p 做摘要）
bash run.sh
```

产物：
- `out/dashboard.html` —— 可交互看板（统计 / 洞察卡 / 筛选 / 排序 / 搜索 / 浅深色）
- `out/digest_<日期>.md` —— 当日新增帖表格
- `data/posts.jsonl` —— 累积数据源（按 id 去重的唯一真源）

## 改成你的社区（改 `config.py`）

最少改这几处：
1. `PROJECT_TITLE` / `SUMMARY_DOMAIN` / `INSIGHT_FOCUS` —— 主题措辞（喂 LLM + 看板标题）
2. `MODULES` —— 你的内容分类维度
3. `ENABLED_SOURCES` + 各源查询（`HN_QUERIES` / `RSS_FEEDS` / `GITHUB_QUERIES` / `THEME_QUERIES`）
4. `RELEVANCE_LEXICON` —— 相关性把关词（留空=不过滤，先跑起来）

## 单步调试

```bash
python3 fetch.py                 # 只抓取，看 data/raw/
python3 summarize.py --date $(date +%F)
python3 render.py --date $(date +%F)
python3 push.py --dry-run        # 预览推送文本，不发送
python3 prune.py --dry-run       # 预览清库，不删除
```

## 更多

- 接新数据源、适配器契约 → `../references/adapters.md`
- 运维规则（超时/锁/去重/热度归一/backfill）→ `../references/operations.md`
- 定时（launchd / cron）→ `../references/scheduling.md`
- 发布(GitHub/GitLab Pages) 与推送(webhook/飞书) → `../references/publishing.md`

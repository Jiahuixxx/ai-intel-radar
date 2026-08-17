# 我的 AI 情报雷达（实例）

从 `ai-intel-radar` 模板复制出来的一份**可运行实例**。改 `config.py` 即换方向/源；免密源（HN + arXiv + GitHub）用本机 `claude -p` 做摘要，零凭证即可跑通。

---

## 快速上手

```bash
# 1. （可选）装依赖：免密源纯标准库/仅 requests；发布/推送才要
pip3 install -r requirements.txt

# 2. 选方向：编辑 config.py 顶部 TRACK = "ai-trading" | "ai-consumer"

# 3. （可选）配置凭证：仅在要 AnySearch 源 / 发布 / 推送时
cp .env.example .env

# 4. 跑（主流水线）
bash run.sh
# 周报（汇总一周洞察 → 推送）
bash run_weekly.sh
```

产物：

| 文件 | 内容 |
|---|---|
| `out/dashboard.html` | 可交互看板（洞察卡 / 统计 / 筛选 / 排序 / 搜索 / 浅深色），自包含离线可开 |
| `out/digest_<日期>.md` | 当日新增表格 |
| `data/posts.jsonl` | 去重累积的唯一真源 |
| `data/insights/weekly/` | 周报 JSON |

---

## 改成你的方向（改 `config.py`）

| 配置项 | 作用 |
|---|---|
| `TRACK` | 选 `ai-trading` / `ai-consumer`（或自定义第三个，见文件末尾说明） |
| 预设内 `sources` | 需要哪些源（免密 `hn/arxiv/github` + AnySearch `reddit/x/tradingview/…`） |
| 预设内 `*_queries` | 追哪个方向的 AI 能力（各源查询词） |
| 预设内 `lexicon` / `negative` | 相关性把关 / 消同形歧义 |

---

## 单步调试

```bash
python3 fetch_arxiv.py                  # 免密单跑一个源，看 data/raw/
python3 fetch.py                        # 全部启用源
python3 summarize.py --date $(date +%F)
python3 render.py --date $(date +%F)
python3 push.py --dry-run               # 预览推送文本
python3 weekly_report.py --dry-run      # 预览周报文本
python3 prune.py --dry-run              # 预览联合清理
```

---

## 更多

| 想做的事 | 看这里 |
|---|---|
| 接新数据源 / 适配器契约 | `../references/adapters.md` |
| 运维规则（超时 / 锁 / 去重沉淀 / 联合清理） | `../references/operations.md` |
| 定时（主流水线 + 周报） | `../references/scheduling.md` |
| 发布(Pages) 与推送(webhook/飞书) | `../references/publishing.md` |

# community-highlights-crawler

> A source-agnostic **Claude Code skill** that scaffolds a community "highlights → daily digest → interactive dashboard" pipeline. Crawl any community / forum / Hacker News / RSS / GitHub, filter dead & off-topic posts, write deep LLM summaries, and render a self-contained HTML dashboard — driven by one `config.py`. Ships dependency-free defaults (HN + RSS) so it runs out of the box.

一个**源无关、配置驱动**的社区精华帖流水线脚手架，做成 Claude Code skill。改一个 `config.py`，就能为任意社区/信息源生成**每日日报 + 可交互看板**：多源抓取 → 过滤/去重 → LLM 深度摘要打标 → 清库 → 跨帖洞察 → 看板 → 发布/推送 → 定时。默认源（Hacker News + RSS）零凭证、零外部依赖即可跑通。

## 安装为 Claude Code skill

```bash
git clone <repo-url> ~/.claude/skills/community-highlights-crawler
```

之后在 Claude Code 里说「给 X 社区搭个精华帖看板/日报」，Claude 会读 `SKILL.md` 并按流程为你实例化。

## 直接手动用

```bash
# 1. 脚手架一个实例（可选套用 examples/ 里的主题）
bash ~/.claude/skills/community-highlights-crawler/scripts/new_pipeline.sh ~/my-digest
#   或： ... new_pipeline.sh ~/ai-agents-digest ai-agents

# 2. （可选）配置：默认 hn+rss 无需任何 key；用 github/发布/推送才要
cd ~/my-digest
pip3 install -r requirements.txt        # 仅在用到 requests 的功能时需要
$EDITOR config.py                       # 改主题 / 源 / 相关性词表
cp .env.example .env && $EDITOR .env    # 仅在要发布/推送时填

# 3. 跑
bash run.sh                             # 抓取→摘要(claude -p)→清理→洞察→渲染→发布→推送
```

产物：`out/dashboard.html`（可交互看板）、`out/digest_<日期>.md`（当日表格）、`data/posts.jsonl`（累积源）。

## 摘要引擎

默认用 headless **`claude -p`**（复用本机 Claude 登录态，**无需 API key**）。也可换 Anthropic API，见 `references/operations.md`。

## 目录

```
SKILL.md            触发描述 + 架构 + 实例化 6 步 + 关键规则（Claude 读这个）
template/           可运行流水线模板（复制它得到你的实例）
references/         adapters(适配器契约) / operations(运维规则) / scheduling(定时) / publishing(发布推送)
examples/ai-agents/ 一份填好词表的主题实例配置
scripts/new_pipeline.sh  脚手架：从 template 复制出新实例
```

## 数据源

内置 `hn`（Hacker News，免 key）、`rss`（通用 RSS/Atom）、`github`（REST search）、`reddit`/`web`（可选，需 AnySearch CLI）。
接新源只写一个 `fetch_<source>.py`，见 `references/adapters.md`。

## License

MIT，见 [LICENSE](LICENSE)。

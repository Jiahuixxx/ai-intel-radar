# 发布看板 + 推送 IM

两者都**默认关闭**（`config.PUBLISH_TARGET="none"` / `PUSH_PROVIDER="none"`），凭证从项目本地 `.env` 读（见 `.env.example`）。未配置就优雅跳过，不影响本地看板产出。

| | 选项 | 需要的 `.env` 键 |
|---|---|---|
| **发布** `PUBLISH_TARGET` | `none` / `github_pages` / `gitlab_pages` | `GH_*` 或 `GITLAB_*` |
| **推送** `PUSH_PROVIDER` | `none` / `webhook` / `feishu` | `WEBHOOK_URL` 或 `FEISHU_*` |

---

## 发布：在线看板

`out/dashboard.html` 是**自包含**的（内联 CSS/JS + 内嵌数据，离线可开）。发布 = 把它推到静态托管。

### GitHub Pages（`PUBLISH_TARGET="github_pages"`）

`.env` 填 `GH_TOKEN`(fine-grained PAT，仅需目标仓库 Contents:RW) + `GH_REPO`(owner/repo)。
`publish.py` 用 Contents API PUT 到 `GH_PATH`(默认 index.html)。首次需在仓库 **Settings → Pages** 选 “Deploy from a branch → main → /(root)”。
地址：`https://<owner>.github.io/<repo>/`。

### GitLab Pages（`PUBLISH_TARGET="gitlab_pages"`）

`.env` 填 `GITLAB_TOKEN`(Project Access Token，scope `api` 或 `write_repository`) + `GITLAB_PROJECT`(数字 id 或 `namespace/project`) + `GITLAB_HOST`(自建实例改这里)。
`publish.py` 用 Repository files API 把 html 提交到 `GITLAB_PATH`(默认 `public/index.html`)。

GitLab Pages **靠 CI 发布 `public/` 目录**，所以仓库根还需一份 `.gitlab-ci.yml`：
```yaml
pages:
  stage: deploy
  script:
    - echo "publishing pre-built public/"
  artifacts:
    paths: [ public ]
  rules:
    - if: '$CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH'
```
地址：`https://<namespace>.gitlab.io/<project>/`（自建实例见项目 Settings → Pages）。

### 只要本地 / 自己托管

保持 `none`，直接把 `out/dashboard.html` 拷去任意静态服务器 / 对象存储 / `python3 -m http.server`。

---

## 推送：IM 卡片 / 消息

### webhook（`PUSH_PROVIDER="webhook"`）

`.env` 填 `WEBHOOK_URL`。`push.py` POST `{"text":..., "content":...}`（同时带两键，兼容 Slack `text` / Discord `content` / 企业微信 / 自建）。**最通用、零依赖账号**。

### 飞书交互卡片（`PUSH_PROVIDER="feishu"`）

`.env` 填 `FEISHU_APP_ID` / `FEISHU_APP_SECRET` / `FEISHU_CHAT_ID`（自建应用；把机器人拉进群后取该群 chat_id）。
`push.py` 换 tenant_access_token → 发 interactive 卡片（概述 + 今日新增/库存 + Top 聚类 + 热帖 + 落地启示 + "打开看板"按钮）。

### 通用策略

- 默认**仅当当日有新增(`new>0`)** 才推（避免 0 新增噪声）；`--force` 强制、`--dry-run` 只打印文本。
- 卡片/消息里的"打开看板"链接取 `.env` 的 `DASHBOARD_URL`（带 `?v=日期` 规避 CDN 缓存）。
- 推送失败**不抛异常、不阻塞**流水线（同 `operations.md` 的卡死防护策略）。

---

## 运维提醒

- **PAT/Token 会过期**：过期后 `publish.py` 静默跳过（本地看板 + 推送不受影响，只是线上停更）。续期后换掉 `.env` 里对应值即可。
- **线上看板显示旧数据**：多为浏览器/CDN 缓存。卡片按钮已带 `?v=日期`；直接开页面按 `Cmd/Ctrl+Shift+R` 强刷。
- **关掉某一步**：把 `PUBLISH_TARGET` / `PUSH_PROVIDER` 改回 `none`（或清空对应 `.env` 键）即停。

# -*- coding: utf-8 -*-
"""
publish.py —— 把 out/dashboard.html 发布到静态托管，生成手机可开的在线看板。

目标由 config.PUBLISH_TARGET 决定：
  none          —— 不发布（默认）
  github_pages  —— PUT 到 GitHub 仓库（Contents API），经 GitHub Pages 提供
  gitlab_pages  —— 提交到 GitLab 仓库（Repository files API），经 GitLab Pages 提供

凭证从项目本地 .env 读（见 .env.example）。未配置或缺凭证时优雅跳过，不阻塞流水线。
GitLab Pages 需仓库带一份 .gitlab-ci.yml，见 references/publishing.md。
"""
import base64
import sys
import urllib.parse

import requests

import config as C
import envcfg

DASHBOARD = f"{C.OUT_DIR}/dashboard.html"


def _read_html():
    try:
        with open(DASHBOARD, "rb") as f:
            return f.read()
    except FileNotFoundError:
        print("[publish] 找不到 dashboard.html，跳过。", file=sys.stderr)
        return None


def _github_pages(html: bytes) -> int:
    token = envcfg.get("GH_TOKEN")
    repo = envcfg.get("GH_REPO")           # owner/repo
    branch = envcfg.get("GH_BRANCH", "main")
    path = envcfg.get("GH_PATH", "index.html")
    if not token or not repo:
        print("[publish] 未配置 GH_TOKEN / GH_REPO，跳过。", file=sys.stderr)
        return 0
    api = f"https://api.github.com/repos/{repo}/contents/{path}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    sha = None
    try:
        r = requests.get(api, headers=headers, params={"ref": branch}, timeout=20)
        if r.status_code == 200:
            sha = r.json().get("sha")
    except requests.RequestException:
        pass
    payload = {"message": "chore: dashboard update",
               "content": base64.b64encode(html).decode(), "branch": branch}
    if sha:
        payload["sha"] = sha
    try:
        r = requests.put(api, headers=headers, json=payload, timeout=30)
    except requests.RequestException as e:
        print(f"[publish] GitHub 发布异常: {e}", file=sys.stderr); return 0
    if r.status_code in (200, 201):
        owner, name = repo.split("/", 1)
        print(f"[publish] 已发布 -> https://{owner}.github.io/{name}/")
    else:
        print(f"[publish] GitHub 返回 {r.status_code}: {r.text[:200]}", file=sys.stderr)
    return 0


def _gitlab_pages(html: bytes) -> int:
    token = envcfg.get("GITLAB_TOKEN")
    project = envcfg.get("GITLAB_PROJECT")   # 数字 id 或 "namespace/project"
    host = envcfg.get("GITLAB_HOST", "https://gitlab.com").rstrip("/")
    branch = envcfg.get("GITLAB_BRANCH", "main")
    path = envcfg.get("GITLAB_PATH", "public/index.html")
    if not token or not project:
        print("[publish] 未配置 GITLAB_TOKEN / GITLAB_PROJECT，跳过。", file=sys.stderr)
        return 0
    proj_enc = urllib.parse.quote_plus(project)
    file_enc = urllib.parse.quote(path, safe="")
    api = f"{host}/api/v4/projects/{proj_enc}/repository/files/{file_enc}"
    headers = {"PRIVATE-TOKEN": token}
    body = {"branch": branch, "content": html.decode("utf-8"),
            "commit_message": "chore: dashboard update", "encoding": "text"}
    try:
        r = requests.put(api, headers=headers, json=body, timeout=30)   # 先尝试更新
        if r.status_code in (400, 404):
            r = requests.post(api, headers=headers, json=body, timeout=30)  # 不存在则创建
    except requests.RequestException as e:
        print(f"[publish] GitLab 发布异常: {e}", file=sys.stderr); return 0
    if r.status_code in (200, 201):
        print(f"[publish] 已提交到 GitLab（{project}:{path}）。Pages 地址见项目 Settings → Pages。")
    else:
        print(f"[publish] GitLab 返回 {r.status_code}: {r.text[:200]}", file=sys.stderr)
    return 0


def main() -> int:
    target = envcfg.get("PUBLISH_TARGET") or C.PUBLISH_TARGET
    if target == "none":
        return 0
    html = _read_html()
    if html is None:
        return 0
    if target == "github_pages":
        return _github_pages(html)
    if target == "gitlab_pages":
        return _gitlab_pages(html)
    print(f"[publish] 未知 PUBLISH_TARGET={target}，跳过。", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

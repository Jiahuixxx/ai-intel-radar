# -*- coding: utf-8 -*-
"""
llm.py —— 摘要/洞察/周报共用的 LLM 调用层，支持两种引擎（config.ENGINE 切换）：

  claude_cli    —— headless `claude -p --output-format json`（复用本机 Claude 登录态，**无需 API key**，默认）
  anthropic_api —— Anthropic Messages API（填 .env 的 ANTHROPIC_API_KEY；适合没装 claude CLI 的机器/其它 agent）

`complete(prompt, timeout)` 返回**原始模型文本**；调用方各自用 _extract_json_* 解析。
超时统一返回哨兵字符串 "TIMEOUT"（调用方据此"整批留待下次、绝不二分"，见 operations.md）；
其它错误返回 None。
"""
import json
import subprocess
import sys

import requests

import config as C
import envcfg

TIMEOUT = "TIMEOUT"   # 哨兵


def _claude_cli(prompt: str, timeout: int):
    cmd = [C.CLAUDE_BIN, "-p", "--output-format", "json"]
    if C.CLAUDE_MODEL:
        cmd += ["--model", C.CLAUDE_MODEL]
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        print("    [warn] claude -p 超时", file=sys.stderr)
        return TIMEOUT
    if r.returncode != 0:
        print(f"    [warn] claude -p 退出码 {r.returncode}: {r.stderr[:200]}", file=sys.stderr)
        return None
    try:
        env = json.loads(r.stdout)
        return env.get("result", "") if isinstance(env, dict) else r.stdout
    except json.JSONDecodeError:
        return r.stdout   # 少数情况直接是文本


def _anthropic_api(prompt: str, timeout: int):
    key = envcfg.get("ANTHROPIC_API_KEY")
    if not key:
        print("    [warn] ENGINE=anthropic_api 但未配置 ANTHROPIC_API_KEY（.env），跳过。", file=sys.stderr)
        return None
    model = C.CLAUDE_MODEL or C.ANTHROPIC_MODEL
    try:
        r = requests.post(
            C.ANTHROPIC_API_URL,
            headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json={"model": model, "max_tokens": C.ANTHROPIC_MAX_TOKENS,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=timeout,
        )
    except requests.Timeout:
        print("    [warn] Anthropic API 超时", file=sys.stderr)
        return TIMEOUT
    except requests.RequestException as e:
        print(f"    [warn] Anthropic API 异常: {e}", file=sys.stderr)
        return None
    if r.status_code != 200:
        print(f"    [warn] Anthropic API {r.status_code}: {r.text[:200]}", file=sys.stderr)
        return None
    try:
        blocks = r.json().get("content", [])
        return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    except (json.JSONDecodeError, AttributeError):
        return None


def complete(prompt: str, timeout: int):
    """返回原始模型文本 / "TIMEOUT" 哨兵 / None。引擎由 config.ENGINE 决定。"""
    engine = getattr(C, "ENGINE", "claude_cli")
    if engine == "anthropic_api":
        return _anthropic_api(prompt, timeout)
    return _claude_cli(prompt, timeout)

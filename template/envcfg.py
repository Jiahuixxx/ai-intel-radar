# -*- coding: utf-8 -*-
"""
envcfg.py —— 读取项目本地 .env（凭证/目标）。优先环境变量，其次同目录 .env 文件。

刻意**不依赖任何外部路径**——每个流水线实例自带一份 .env（见 .env.example），
方便别人 clone 到自己机器即用，也便于把不同实例的凭证隔离开。
"""
import os

import config as C

_ENV_PATH = os.path.join(C.BASE_DIR, ".env")
_cache = None


def _load_file() -> dict:
    global _cache
    if _cache is not None:
        return _cache
    out = {}
    try:
        with open(_ENV_PATH, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    out[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    _cache = out
    return out


def get(key: str, default: str = "") -> str:
    return os.environ.get(key) or _load_file().get(key, default)

# -*- coding: utf-8 -*-
"""paths.py — 工作区统一路径常量。

所有脚本都从这里取路径，因此**在任意工作目录下都能运行**，例如：

    python src/build_step1.py            # 在仓库根目录运行
    cd src && python build_step1.py      # 在 src/ 里运行

目录约定
--------
    data/raw/        原始下载数据（只读，不要修改）
    data/processed/  由 raw 加工出的数据（可重新生成）
    data/vendor/     第三方库（tshet-uinh，官方推导器同源）
    model/           拟合出的模型与评测指标
    web/             对外交付产物（网页推导器 + 官方推导器方案 .js）
    docs/            说明文档
    src/verify/      一致性校验脚本
"""
import os

SRC = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SRC)

DATA = os.path.join(ROOT, "data")
RAW = os.path.join(DATA, "raw")
PROC = os.path.join(DATA, "processed")
VENDOR = os.path.join(DATA, "vendor")

MODEL = os.path.join(ROOT, "model")
WEB = os.path.join(ROOT, "web")
DOCS = os.path.join(ROOT, "docs")
VERIFY = os.path.join(SRC, "verify")


def raw(*a):
    return os.path.join(RAW, *a)


def proc(*a):
    return os.path.join(PROC, *a)


def model(*a):
    return os.path.join(MODEL, *a)


def web(*a):
    return os.path.join(WEB, *a)

#!/usr/bin/env python3
"""检查 realesrgan-ncnn-py 是否有新版本（模型权重随 wheel 分发，版本变 = 模型可能变）。
用法: <toolkit 的 python> scripts/check_updates.py
退出码: 0 = 已是最新或无网络; 1 = 发现新版（默认约定：先询问用户是否更新）
"""
import json
import sys
import urllib.request
from importlib.metadata import version, PackageNotFoundError

PACKAGES = ["realesrgan-ncnn-py"]
PYPI = "https://pypi.org/pypi/{}/json"


def get_latest(pkg):
    req = urllib.request.Request(PYPI.format(pkg), headers={"User-Agent": "codex-video-upscale-check"})
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.load(r)
    v = d["info"]["version"]
    rel = d.get("releases", {}).get(v) or []
    when = rel[0].get("upload_time", "")[:10] if rel else ""
    return v, when


def main():
    newer = []
    for pkg in PACKAGES:
        try:
            cur = version(pkg)
        except PackageNotFoundError:
            cur = "(未安装)"
        try:
            lat, when = get_latest(pkg)
        except Exception as e:
            print(f"[查询失败] {pkg}: 当前 {cur}，无法联网查询最新版（{e}）")
            continue
        if cur == lat:
            print(f"[已最新] {pkg}: {cur}（PyPI 最新 {lat}，{when} 发布）")
        else:
            newer.append(pkg)
            print(f"[有新版] {pkg}: 当前 {cur} -> PyPI 最新 {lat}（{when} 发布）")
    if newer:
        print("\n发现新版本：" + "、".join(newer) + "。按用户要求：先询问是否更新，再动手。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""一次性安装「视频高清化」运行环境（Windows / macOS / Linux 通用）。

用法:
    python scripts/setup_env.py                  # 默认装到 ~/VideoUpscaleToolkit
    python scripts/setup_env.py --dir D:\\tools\\VideoUpscaleToolkit
    python scripts/setup_env.py --index-url https://pypi.tuna.tsinghua.edu.cn/simple   # 国内镜像

做的事:
  1. 检查 ffmpeg / ffprobe
  2. 建 venv，装 opencv-python-headless / numpy / pillow
  3. 装 realesrgan-ncnn-py==2.0.0（wheel 里自带全部 Real-ESRGAN 模型，--no-deps 安装避免拉 opencv-python）
  4. 把包内 models/ 拷到 <toolkit>/models/realesrgan，并生成 SHA256 清单
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

PKG_REALESRGAN = "realesrgan-ncnn-py==2.0.0"


def log(msg):
    print(msg, flush=True)


def venv_python(toolkit: Path) -> Path:
    if os.name == "nt":
        return toolkit / "venv" / "Scripts" / "python.exe"
    return toolkit / "venv" / "bin" / "python"


def run(cmd, **kw):
    log("  $ " + " ".join(str(c) for c in cmd))
    subprocess.check_call([str(c) for c in cmd], **kw)


def pip_install(py: Path, pkgs, index_url=None, no_deps=False):
    cmd = [str(py), "-m", "pip", "install"]
    if no_deps:
        cmd.append("--no-deps")
    if index_url:
        cmd += ["-i", index_url]
    cmd += pkgs
    run(cmd)


def find_pkg_models(py: Path, module: str):
    """执行 <venv python> -c ... 找出 site-packages 里包的 models 目录。"""
    code = (
        "import importlib, pathlib; "
        f"m = importlib.import_module('{module}'); "
        "p = pathlib.Path(m.__file__).parent / 'models'; "
        "print(p if p.is_dir() else '')"
    )
    out = subprocess.check_output([str(py), "-c", code], text=True, stderr=subprocess.DEVNULL).strip()
    return Path(out) if out else None


def copy_models(src: Path, dst: Path):
    dst.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(src.rglob("*")):
        if f.is_file() and f.suffix in (".bin", ".param"):
            rel = f.relative_to(src)
            (dst / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst / rel)
            n += 1
    return n


def write_sha256(root: Path, out_file: Path):
    lines = []
    for f in sorted(root.rglob("*")):
        if f.is_file() and f.suffix in (".bin", ".param"):
            h = hashlib.sha256(f.read_bytes()).hexdigest()
            lines.append(f"{h}  {f.relative_to(root).as_posix()}")
    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=None, help="toolkit 目录（默认 $VIDEO_UPSCALE_TOOLKIT 或 ~/VideoUpscaleToolkit）")
    ap.add_argument("--index-url", default=None, help="pip 镜像，例如 https://pypi.tuna.tsinghua.edu.cn/simple")
    a = ap.parse_args()

    if not (3, 8) <= sys.version_info[:2] <= (3, 12):
        raise SystemExit(
            f"当前 Python {sys.version.split()[0]}；realesrgan-ncnn-py 2.0.0 只提供 CPython 3.8–3.12 的 wheel。\n"
            "请改用 Python 3.10–3.12（例如 Windows: 安装 python.org 的 3.12 后用 py -3.12 运行本脚本）。"
        )

    toolkit = Path(a.dir or os.environ.get("VIDEO_UPSCALE_TOOLKIT") or (Path.home() / "VideoUpscaleToolkit")).expanduser()
    toolkit.mkdir(parents=True, exist_ok=True)
    log(f"[1/5] toolkit 目录: {toolkit}")

    for exe in ("ffmpeg", "ffprobe"):
        if shutil.which(exe) is None:
            log(f"  ⚠ 没找到 {exe}。请先安装 ffmpeg：")
            log("    Windows: winget install Gyan.FFmpeg   (或 scoop install ffmpeg)，装完重开终端")
            log("    macOS:   brew install ffmpeg")
            log("    Linux:   sudo apt install ffmpeg")
            break
    else:
        log("  ffmpeg / ffprobe OK")

    vdir = toolkit / "venv"
    py = venv_python(toolkit)
    if not py.exists():
        log(f"[2/5] 创建 venv: {vdir}")
        venv.EnvBuilder(with_pip=True).create(vdir)
    else:
        log(f"[2/5] 复用已有 venv: {vdir}")
    if not py.exists():
        raise SystemExit(f"venv 创建失败，找不到 {py}")

    log("[3/5] 安装 Python 依赖（opencv-python-headless / numpy / pillow）")
    pip_install(py, ["--upgrade", "pip"], index_url=a.index_url)
    pip_install(py, ["opencv-python-headless", "numpy", "pillow"], index_url=a.index_url)

    log("[4/5] 安装 realesrgan-ncnn-py（wheel 自带模型）")
    pip_install(py, [PKG_REALESRGAN], index_url=a.index_url, no_deps=True)

    log("[5/5] 把模型拷到 models/realesrgan/ 并生成 SHA256")
    src = find_pkg_models(py, "realesrgan_ncnn_py")
    if not src:
        raise SystemExit("找不到 realesrgan_ncnn_py 的 models 目录，pip 安装可能失败。")
    n = copy_models(src, toolkit / "models" / "realesrgan")
    m = write_sha256(toolkit / "models" / "realesrgan", toolkit / "models" / "realesrgan_SHA256SUMS.txt")
    log(f"  - 拷贝 {n} 个文件 -> models/realesrgan/ ，SHA256 {m} 条")

    log("")
    log("== 完成 ==")
    log(f"toolkit: {toolkit}")
    log("若不在默认目录，请设置环境变量 VIDEO_UPSCALE_TOOLKIT 指向它：")
    if os.name == "nt":
        log(f'  PowerShell:  $env:VIDEO_UPSCALE_TOOLKIT = "{toolkit}"')
    else:
        log(f'  bash/zsh:    export VIDEO_UPSCALE_TOOLKIT="{toolkit}"')
    log("下一步：")
    log(f'  "{py}" scripts/check_updates.py')
    log(f'  "{py}" scripts/ai_video.py 输入.mp4 输出_4K_AI超分版.mp4')
    log("（若 GPU 初始化失败，给 ai_video.py 加 --cpu 走 CPU，会慢很多）")
    if n == 0:
        raise SystemExit("警告: 没有拷贝到任何模型文件，请检查 pip 安装是否成功。")


if __name__ == "__main__":
    main()

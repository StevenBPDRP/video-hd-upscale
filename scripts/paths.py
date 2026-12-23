"""定位高清化运行环境（venv + models），Windows / macOS / Linux 通用。

优先顺序：
  1. 环境变量 VIDEO_UPSCALE_TOOLKIT
  2. <skill>/runtime（如果将来把 runtime 打进 skill）
  3. <skill>/../..（skill 位于 toolkit 内部时）
  4. ~/VideoUpscaleToolkit（setup_env.py 的默认安装位置）
"""
import os
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent


def _venv_python(toolkit: Path) -> Path:
    if os.name == "nt":
        return toolkit / "venv" / "Scripts" / "python.exe"
    return toolkit / "venv" / "bin" / "python"


def _has_runtime(p: Path) -> bool:
    try:
        return _venv_python(p).exists() and (p / "models" / "realesrgan").exists()
    except OSError:
        return False


def toolkit_root() -> Path:
    cands = []
    env = os.environ.get("VIDEO_UPSCALE_TOOLKIT")
    if env:
        cands.append(Path(env).expanduser())
    cands += [
        SKILL_DIR / "runtime",
        SKILL_DIR.parent.parent,
        Path.home() / "VideoUpscaleToolkit",
    ]
    for c in cands:
        if _has_runtime(c):
            return c
    raise SystemExit(
        "找不到高清化运行环境（venv + models）。\n"
        "请先在本 skill 目录运行:  python scripts/setup_env.py\n"
        "或设置环境变量 VIDEO_UPSCALE_TOOLKIT 指向 toolkit 目录。"
    )


def venv_python() -> Path:
    return _venv_python(toolkit_root())


def models_dir() -> Path:
    return toolkit_root() / "models"

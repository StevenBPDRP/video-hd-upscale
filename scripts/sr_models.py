"""从 toolkit 的 models/ 目录加载超分模型（不依赖 site-packages 里的模型副本）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paths import models_dir

REALESRGAN_SCALE = {
    "realesr-animevideov3-x2": 2,
    "realesr-animevideov3-x3": 3,
    "realesr-animevideov3-x4": 4,
    "realesrgan-x4plus-anime": 4,
    "realesrgan-x4plus": 4,
}


def load_realesrgan(name="realesr-animevideov3-x2", gpuid=0, tilesize=0, tta_mode=False):
    """name: REALESRGAN_SCALE 中的模型名；gpuid=0 走 Metal/Vulkan，-1 走 CPU。"""
    from realesrgan_ncnn_py import Realesrgan

    if name not in REALESRGAN_SCALE:
        raise SystemExit(f"未知模型: {name}；可选: {', '.join(REALESRGAN_SCALE)}")
    d = models_dir() / "realesrgan"
    param, model = d / f"{name}.param", d / f"{name}.bin"
    if not param.exists() or not model.exists():
        raise SystemExit(f"模型文件缺失: {param} / {model}")
    up = Realesrgan(gpuid=gpuid, tta_mode=tta_mode, tilesize=tilesize, model=-1)
    up._load(param_path=param, model_path=model, scale=REALESRGAN_SCALE[name])
    return up

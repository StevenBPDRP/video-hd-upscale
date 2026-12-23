"""单张图片超分（测试/对比用，跨平台）
用法: python scripts/upscale_frame.py <in.png> <out.png> [模型名] [--cpu]
默认模型 realesr-animevideov3-x2（2x）。
"""
import sys
import time
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sr_models import load_realesrgan

argv = sys.argv[1:]
cpu = "--cpu" in argv
argv = [a for a in argv if a != "--cpu"]
if len(argv) < 2:
    raise SystemExit("用法: python upscale_frame.py <in.png> <out.png> [模型名] [--cpu]")
inp, out = argv[0], argv[1]
name = argv[2] if len(argv) > 2 else "realesr-animevideov3-x2"
img = cv2.imread(inp)
t0 = time.time(); up = load_realesrgan(name, gpuid=(-1 if cpu else 0)); t1 = time.time()
res = up.process_cv2(img); t2 = time.time()
cv2.imwrite(out, res)
print(f"{name} init={t1-t0:.2f}s infer={t2-t1:.2f}s shape={res.shape}")

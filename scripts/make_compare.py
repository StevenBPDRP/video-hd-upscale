#!/usr/bin/env python3
"""生成 4K 高清化对比图（3 列：原片 1080p 放大2× / 4K高清版 / 4K AI超分版）。
用法:
  venv/bin/python scripts/make_compare.py --out 对比.png \
      --orig f_8.png --hd final_8.png --ai ai_8.png \
      --box 0,300,1600,1200 --title "功能演示界面 · 8.0 秒"
--box 为 4K 坐标 (x0,y0,x1,y1)，缺省为 hd 整幅画面；--ai 可省略 → 只出两列。
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    # macOS
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/STHeiti Light.ttc",
    # Windows
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
    # Linux
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def font(size, bold=False):
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            try:
                return ImageFont.truetype(f, size, index=1 if (bold and f.endswith(".ttc") and ("Hiragino" in f or "STHeiti" in f)) else 0)
            except Exception:
                try:
                    return ImageFont.truetype(f, size)
                except Exception:
                    pass
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--orig", required=True, help="原片（1080p）抽帧 png")
    ap.add_argument("--hd", required=True, help="4K 高清版抽帧 png")
    ap.add_argument("--ai", default=None, help="4K AI 超分版抽帧 png（可省略）")
    ap.add_argument("--box", default=None, help="4K 坐标 x0,y0,x1,y1；缺省=整幅")
    ap.add_argument("--title", default="4K 高清化对比（同一区域 100% 截图）")
    a = ap.parse_args()

    orig = Image.open(a.orig).convert("RGB")
    hd = Image.open(a.hd).convert("RGB")
    ai = Image.open(a.ai).convert("RGB") if a.ai else None

    if a.box:
        x0, y0, x1, y1 = [int(v) for v in a.box.split(",")]
    else:
        x0, y0, x1, y1 = 0, 0, hd.width, hd.height
    W, H = x1 - x0, y1 - y0

    # 原片取 1/2 坐标，再放大 2×（相当于普通播放器放大）
    o = orig.crop((x0 // 2, y0 // 2, x1 // 2, y1 // 2)).resize((W, H), Image.LANCZOS)
    panels = [("原片 1080p（普通放大 2×）", o), ("4K 高清版（Lanczos + CAS 锐化）", hd.crop((x0, y0, x1, y1)))]
    if ai is not None:
        panels.append(("4K AI 超分版（Real-ESRGAN）", ai.crop((x0, y0, x1, y1))))

    cols = len(panels)
    GAP, PAD, HEAD, COLHEAD, FOOT = 22, 26, 100, 46, 70
    CW = cols * W + (cols + 1) * GAP
    CH = HEAD + COLHEAD + H + FOOT
    canvas = Image.new("RGB", (CW, CH), (18, 18, 18))
    d = ImageDraw.Draw(canvas)

    d.text((GAP + PAD, 30), a.title, font=font(42, True), fill=(255, 255, 255))
    for i, (lab, p) in enumerate(panels):
        x = GAP + i * (W + GAP)
        d.text((x + 4, HEAD + 6), lab, font=font(27, False), fill=(205, 205, 205))
        canvas.paste(p, (x, HEAD + COLHEAD))
    note = "说明：所有面板为同一画面区域、相同像素尺寸；左列为原片 1080p 用高质量缩放放大 2 倍的效果，右侧为 4K 成片对应区域。"
    d.text((GAP + PAD, CH - FOOT + 14), note, font=font(21, False), fill=(165, 165, 165))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(a.out)
    print("saved", a.out, canvas.size)


if __name__ == "__main__":
    main()

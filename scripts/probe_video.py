#!/usr/bin/env python3
"""看原片：ffprobe 概要 + 响度 + 切镜时间 + 1fps 缩略图拼图 + 抽样帧（跨平台）。

用法: python scripts/probe_video.py <输入视频> [输出目录=/tmp/vid_probe]
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"


def main():
    if len(sys.argv) < 2:
        raise SystemExit("用法: python probe_video.py <输入视频> [输出目录]")
    inp = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/vid_probe")
    out.mkdir(parents=True, exist_ok=True)

    info = json.loads(subprocess.check_output(
        [FFPROBE, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(inp)], text=True))
    fmt = info.get("format", {})
    v = next((s for s in info["streams"] if s.get("codec_type") == "video"), {})
    a = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)

    dur = float(fmt.get("duration") or v.get("duration") or 0)
    print("== 文件 ==");  print(f"{inp}  ({int(fmt.get('size', 0))/1048576:.2f} MB)")
    print("== 概要 ==")
    print(f"duration: {dur:.2f}s | overall bitrate: {int(fmt.get('bit_rate', 0))/1000:.1f} kbps")
    print(f"video: {v.get('codec_name')} {v.get('width')}x{v.get('height')} fps={v.get('avg_frame_rate')} "
          f"bitrate={int(v.get('bit_rate', 0))/1000:.1f} kbps pix_fmt={v.get('pix_fmt')} color_space={v.get('color_space')}")
    if a:
        print(f"audio: {a.get('codec_name')} {a.get('sample_rate')}Hz ch={a.get('channels')} "
              f"bitrate={int(a.get('bit_rate', 0))/1000:.1f} kbps")
    else:
        print("audio: (无音轨)")

    # 响度
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(inp), "-af", "loudnorm=print_format=json",
                        "-vn", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    if m:
        try:
            j = json.loads(m.group(0))
            print("== 响度 ==  input_i=%s LUFS  input_tp=%s dBTP  input_lra=%s LU" % (
                j.get("input_i"), j.get("input_tp"), j.get("input_lra")))
        except Exception:
            pass

    # 切镜
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", str(inp), "-vf", "select='gt(scene,0.2)',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    cuts = []
    for t in re.findall(r"pts_time:([0-9.]+)", r.stderr):
        if t not in cuts:
            cuts.append(t)
    print("== 切镜 (scene>0.2) ==", ", ".join(cuts[:20]) if cuts else "(无)")

    # 拼图 + 抽样帧
    subprocess.check_call([FFMPEG, "-v", "error", "-y", "-i", str(inp),
                           "-vf", "fps=1,scale=480:-1,tile=6x4", "-frames:v", "1", str(out / "sheet_1fps.png")])
    for t in (0.5, round(dur / 2, 2), round(max(dur - 0.5, 0), 2)):
        subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", str(t), "-i", str(inp),
                        "-frames:v", "1", str(out / f"frame_{t}.png")], check=False)
    print("== 输出 ==");  print("\n".join(str(p) for p in sorted(out.iterdir())))


if __name__ == "__main__":
    main()

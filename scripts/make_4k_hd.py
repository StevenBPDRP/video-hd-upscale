#!/usr/bin/env python3
"""4K 高清版（不走 AI 模型，文字最忠实）：Lanczos 放大 + CAS 锐化 + 高码率 H.264 + 音频响度标准化。

用法: python scripts/make_4k_hd.py <输入视频> <输出.mp4>
依赖: ffmpeg / ffprobe（PATH 里能找到；Windows 装 Gyan.FFmpeg 或 scoop/choco 均可）。
说明: 1920x1080 输入 → 3840x2160@原fps；保持原帧率不插帧；有音轨时标准化到 -16 LUFS 立体声，无音轨自动 -an。
"""
import shutil
import subprocess
import sys


def has_audio(path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path],
            text=True,
        ).strip()
        return bool(out)
    except Exception:
        return True


def main():
    if len(sys.argv) < 3:
        raise SystemExit("用法: python make_4k_hd.py <输入视频> <输出.mp4>")
    inp, outp = sys.argv[1], sys.argv[2]
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    cmd = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-stats", "-y", "-i", inp,
        "-vf", "scale=3840:2160:flags=lanczos+accurate_rnd+full_chroma_int,cas=0.5,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-profile:v", "high", "-level", "5.1",
        "-g", "48", "-bf", "2", "-refs", "4",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    ]
    if has_audio(inp):
        cmd += ["-af", "pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-1.5:LRA=11",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    else:
        cmd += ["-an"]
    cmd += ["-movflags", "+faststart", outp]
    subprocess.check_call(cmd)


if __name__ == "__main__":
    main()

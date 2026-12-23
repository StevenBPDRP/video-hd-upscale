"""整段视频 AI 超分（Real-ESRGAN ncnn，Windows / macOS / Linux 通用）

用法: python scripts/ai_video.py <输入.mp4> <输出.mp4> [模型名] [--cpu]
默认模型 realesr-animevideov3-x2：1920x1080 -> 3840x2160，24fps；
有音轨时音频标准化为 -16 LUFS 立体声（AAC 192k / 48k）。
--cpu: 不走 GPU（Vulkan/Metal 初始化失败时用，慢很多，约 20-40x）。

注意:
  - 在 Codex 沙箱内 GPU (Vulkan/Metal) 初始化会失败 → 需要沙箱外权限运行；
    Windows 上直接跑即可（需显卡驱动带 Vulkan；没有就加 --cpu）。
  - 默认按 1920x1080@24fps → 3840x2160 写死，别的源请改 W/H/OW/OH/FPS。
"""
import subprocess as sp
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sr_models import load_realesrgan

argv = sys.argv[1:]
cpu = "--cpu" in argv
argv = [a for a in argv if a != "--cpu"]
if len(argv) < 2:
    raise SystemExit("用法: python ai_video.py <输入.mp4> <输出.mp4> [模型名] [--cpu]")
src, dst = argv[0], argv[1]
model_name = argv[2] if len(argv) > 2 else "realesr-animevideov3-x2"
W, H = 1920, 1080
OW, OH = 3840, 2160
FPS = 24


def has_audio(path):
    try:
        out = sp.check_output(["ffprobe", "-v", "error", "-select_streams", "a",
                               "-show_entries", "stream=index", "-of", "csv=p=0", path], text=True).strip()
        return bool(out)
    except Exception:
        return True


audio = has_audio(src)
up = load_realesrgan(model_name, gpuid=(-1 if cpu else 0))

dec = sp.Popen(['ffmpeg', '-v', 'error', '-i', src,
  '-vf', 'scale=in_color_matrix=bt709:in_range=limited:out_color_matrix=bt709:out_range=full:flags=accurate_rnd+full_chroma_int,format=rgb24',
  '-f', 'rawvideo', '-'], stdout=sp.PIPE, bufsize=10**8)

enc_args = ['ffmpeg', '-v', 'error', '-y',
  '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
  '-i', src, '-map', '0:v:0']
if audio:
    enc_args += ['-map', '1:a:0']
enc_args += [
  '-vf', 'scale=in_color_matrix=bt709:in_range=full:out_color_matrix=bt709:out_range=limited:flags=accurate_rnd+full_chroma_int,format=yuv420p',
  '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-profile:v', 'high', '-level', '5.1', '-g', '48', '-bf', '2', '-refs', '4',
  '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
]
if audio:
    enc_args += ['-af', 'pan=stereo|c0=c0|c1=c0,loudnorm=I=-16:TP=-1.5:LRA=11',
                 '-c:a', 'aac', '-b:a', '192k', '-ar', '48000']
else:
    enc_args += ['-an']
enc_args += ['-movflags', '+faststart', dst]
enc = sp.Popen(enc_args, stdin=sp.PIPE, bufsize=10**8)

n = 0
t0 = time.time()
while True:
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    out = up.process_bytes(buf, W, H, 3)
    enc.stdin.write(out)
    n += 1
    if n % 24 == 0:
        el = time.time() - t0
        print(f"{n} frames, {el:.0f}s, {el/n:.2f}s/frame", flush=True)
enc.stdin.close(); enc.wait(); dec.wait()
print("done", n, f"{time.time()-t0:.0f}s", flush=True)

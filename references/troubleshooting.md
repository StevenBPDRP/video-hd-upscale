# 踩过的坑 / 故障排查（含 Windows）

## 1. 沙箱里 GPU 初始化失败（macOS Codex 沙箱）

```
[mvk-error] VK_ERROR_INCOMPATIBLE_DRIVER: Vulkan is not supported on this device.
MoltenVK requires Metal, which is not available on this device.
vkCreateInstance failed -9
```

→ `ai_video.py` / `upscale_frame.py` 的 GPU 推理必须在沙箱外跑
（`sandbox_permissions: "require_escalated"`）。ffmpeg 的 4K 编码在沙箱内可以跑。
症状：exit code 139（segfault）。纯 CPU 模式（`--cpu`）在沙箱内可跑。

## 1b. Windows 上 GPU 跑不起来

- ncnn 用 Vulkan：需要显卡驱动自带 Vulkan（NVIDIA/AMD/Intel 现代驱动一般都有）。缺 `vulkan-1.dll` 时：
  装显卡官方驱动 → 再试；或直接用 `--cpu`（可用但更慢，约数倍；M4 实测 1080p 单帧约 2–4 秒）。
- NVIDIA 用户若 Vulkan 报错，可试更新驱动；没有独显的虚拟机/远程桌面多半只能 `--cpu`。
- Windows 路径带空格要加引号；PowerShell 里 venv python 是 `$TOOLKIT\venv\Scripts\python.exe`。
- 权限/执行策略：PowerShell 里用 `& $PY script.py ...` 或 `py script.py ...`。

## 2. loudnorm 后响度不是 −16，而是 −13.3

因为 `loudnorm` 在单声道上测 → 之后 `pan` 复制成双声道 → 计权后 +3 dB。
**顺序：先 `pan=stereo|c0=c0|c1=c0`，再 `loudnorm=I=-16:TP=-1.5:LRA=11`**（成片测得 −16.3 LUFS）。

## 3. AI 管线偏色 / 矩阵

ncnn wrapper 的 `process_bytes` 要 RGB 字节序。链路：yuv420p → RGB（解码）→ 超分 → yuv420p（编码）。
两步都显式写 `scale=in_color_matrix=bt709:in_range=limited|full:out_color_matrix=bt709:out_range=...:flags=accurate_rnd+full_chroma_int`，
否则 ffmpeg 可能按 bt601 转、再被播放器当 bt709 显示 → 偏色。

## 4. 颜色标签

原片 `color_space/transfer/primaries` 是 unknown。成片统一打 bt709：
- ffmpeg 编码时 `-colorspace bt709 -color_primaries bt709 -color_trc bt709`；
- 已编好的流可用 `-c copy -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1` 补标签。

## 5. ffmpeg 缺滤镜 / 版本问题

需要带 `cas`、`loudnorm` 的 ffmpeg（主流完整包都有；Windows 推荐 `winget install Gyan.FFmpeg`）。
实测 `cas=0.5` 比 `unsharp=5:5:0.4` 更干净；`hqdn3d` 没必要（会抹细节）。
Windows 上若提示 `Unknown filter 'cas'` → 换 Gyan 完整版或更新 ffmpeg。

## 6. pip / venv 相关

- Python 3.9（macOS 系统）：`opencv-python` 无可装 wheel → 用 `opencv-python-headless`；
  `realesrgan-ncnn-py` 要 `--no-deps` 避免它拉 `opencv-python`。
- venv 重建（若损坏）：`python -m venv venv` → POSIX `venv/bin/pip install --no-index --find-links wheels realesrgan-ncnn-py`
  → 再补 `opencv-python-headless numpy pillow`（离线时从别的 venv 拷 site-packages）。
- 只装 `realesrgan-ncnn-py` 就够。

## 7. 杂项

- 原片音频 23.1s、视频 23.58s（源本来就短一点）→ 正常。
- `ai_video.py` 的尺寸/帧率写死在顶部（1920×1080/24 → 3840×2160/24）；其他源先改再跑。
- 模型文件 `realesr-animevideov3-x2/x3/x4` 的 .bin SHA256 相同（共享权重），不是拷错。
- 对比图 `--box` 用 4K 坐标，别用 1080p 坐标；原片面板自动取 1/2 坐标放大 2×。
- `make_compare.py` 找不到中文字体时：Ubuntu `sudo apt install fonts-noto-cjk`；Windows 自带微软雅黑。
- 桌面/输出目录写入若被沙箱限制：用 `require_escalated` 复制。

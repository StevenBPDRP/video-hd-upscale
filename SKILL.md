---
name: video-hd-upscale
description: 视频高清化（4K 超分 / 锐化 / 画质修复）：为低码率或低分辨率视频产出文字忠实的「4K 高清版」（ffmpeg Lanczos + CAS + 高码率 + 音频响度标准化），以及可选的「4K AI 超分版」（Real-ESRGAN realesr-animevideov3-x2），并生成画质对比图。当用户要求把视频“高清化 / 超分 / 变清晰 / 提升画质 / 做成 4K”时使用；纯转码、剪辑、压缩、下载视频不需要本 skill。Windows / macOS / Linux 通用。
---

# 视频高清化（video-hd-upscale）

## 环境（Windows / macOS / Linux 通用）

- **toolkit**（venv + 模型，长期目录，不是缓存）找法：环境变量 `VIDEO_UPSCALE_TOOLKIT` → `<skill>/runtime` → skill 的上级目录 → `~/VideoUpscaleToolkit`。脚本 `scripts/paths.py` 自动按此顺序找。
- **`$PY`** = toolkit 里的 Python：macOS/Linux `$TOOLKIT/venv/bin/python`，Windows `%TOOLKIT%\venv\Scripts\python.exe`。下文 `$PY` 即此。
- **`$SKILL`** = 本 skill 目录。
- 依赖：Python 3.8–3.12（推荐 3.10–3.12）、ffmpeg/ffprobe（带 `cas`、`loudnorm` 的完整版即可）。

### 首次使用 / 换机器（含 Windows WorkBuddy 场景）

```bash
python scripts/setup_env.py                # 默认装到 ~/VideoUpscaleToolkit（Windows: C:\Users\<你>\VideoUpscaleToolkit）
python scripts/setup_env.py --index-url https://pypi.tuna.tsinghua.edu.cn/simple   # 国内镜像
```

脚本会：检查 ffmpeg → 建 venv → 装 `opencv-python-headless numpy pillow` → 装 `realesrgan-ncnn-py==2.0.0`
（**wheel 里自带全部 Real-ESRGAN 模型**）→ 把模型拷到 `$TOOLKIT/models/realesrgan/` → 生成 SHA256。
前置没装的话：
Windows `winget install Gyan.FFmpeg`（或 `scoop install ffmpeg`，装完重开终端）、没有 Python 时 `winget install Python.Python.3.12`；
macOS `brew install ffmpeg`（Python 用 `brew install python@3.12`）；Linux `sudo apt install ffmpeg`。
手动下载模型/离线安装见 `references/models.md`。

## 0. 每次任务开始：先查模型有没有新版

```bash
"$PY" "$SKILL/scripts/check_updates.py"
```

- **退出码 1 = 有新版：先询问用户是否更新模型，用户同意后才更新，不要自动更新。**
- 退出码 0 = 已最新（或联网失败，看输出文字）。更新步骤见 `references/models.md`。

## 1. 看原片

```bash
"$PY" "$SKILL/scripts/probe_video.py" "输入.mp4" /tmp/vid_probe
```

生成 `sheet_1fps.png`（1fps 缩略图拼图）、`frame_*.png` 抽样帧，并打印分辨率 / 帧率 / 码率 / 响度 / 切镜时间。
用 view_image 看拼图 + 1 张原帧，确认：

- 内容类型：屏幕录制 / PPT / UI（文字多），还是实拍 / 动画；
- 分辨率、帧率、时长、视频码率、音轨（是否有旁白）。

典型对象：1920×1080@24fps、视频码率只有 ~300kbps 的演示视频（标题页 + 小字界面）。
这种源是“低码率糊”而非“低分辨率”，重点是去糊 + 提高码率，不要盲目放大。

## 2. 选版本

| 版本 | 做法 | 适合 | 耗时（23.6s / 566 帧） |
|---|---|---|---|
| **4K高清版**（默认首选） | ffmpeg `scale=3840:2160:flags=lanczos+accurate_rnd+full_chroma_int,cas=0.5` + libx264 CRF14 preset slow + 音频标准化 | 有中小号文字（UI / 录屏 / PPT），要求文字 100% 忠实 | Apple M4 约 15–25 秒 |
| **4K AI 超分版**（可选） | Real-ESRGAN `realesr-animevideov3-x2`（2×，ncnn；GPU 或 `--cpu`）逐帧 | 用户想要更锐的 AI 超分观感；接受 10px 级小灰字笔画轻微变形 | M4 GPU 约 15 分钟（1.3–1.6 秒/帧）；`--cpu` 可用但更慢（视 CPU，约数倍） |

- **不要用**：`realesrgan-x4plus` / `x4plus-anime`（慢 5–10 倍且同样改字形）；二次元向的 Real-CUGAN 之类会把小字糊成噪点。
- 用户没指定时：先出「4K高清版」。若用户想看 AI 超分效果，两版都出 + 对比图，并在汇报里说明 AI 版的小字风险。
- 实测数据与模型清单见 `references/models.md`。

## 3. 出片

```bash
# 4K高清版
"$PY" "$SKILL/scripts/make_4k_hd.py" "输入.mp4" "/tmp/vid_out/<名>_4K高清版.mp4"

# 4K AI 超分版
"$PY" "$SKILL/scripts/ai_video.py" "输入.mp4" "/tmp/vid_out/<名>_4K_AI超分版.mp4" realesr-animevideov3-x2
# GPU 初始化失败时（Codex 沙箱内必失败；Windows 需显卡驱动带 Vulkan）：加 --cpu
```

- `ai_video.py` 默认按 1920×1080@24fps → 3840×2160 写死（`W/H/OW/OH/FPS` 在脚本顶部）；其他分辨率自行改。
- **保持原帧率，不插帧**：录屏插帧在文字移动时容易果冻。
- 音频：先 `pan=stereo|c0=c0|c1=c0` 再 `loudnorm=I=-16:TP=-1.5:LRA=11`（顺序反了会得到 −13.3 LUFS，实测）。AAC 192k / 48kHz / 立体声；无音轨自动 `-an`。
- 视频：H.264 High@5.1、yuv420p、bt709 标签、`+faststart`、CRF 14。
- AI 版 RGB 往返必须显式指定 bt709 矩阵（脚本已处理），否则偏色。
- 在 Codex 沙箱里跑 GPU 推理要 `require_escalated`（沙箱内 Metal/Vulkan 初始化失败）；Windows 上无需此步。
- 写桌面/输出目录若被权限限制，用提权复制。

## 4. 验证

1. `ffprobe`：3840×2160、原帧率、帧数、`color_space=bt709`、音频 stereo 48k AAC、duration 不变。
2. 响度：`ffmpeg -i out.mp4 -af loudnorm=print_format=summary -vn -f null -` → Input Integrated ≈ −16.3 LUFS，True Peak ≈ −2.7 dBTP。
3. 抽帧看：0.5s（标题页）、界面段中间、结尾前。view_image 确认文字没变形、颜色没变。
4. 对比图（三列：原片放大 2× / 4K高清版 / 4K AI超分版）：

```bash
"$PY" "$SKILL/scripts/make_compare.py" --out 对比.png \
  --orig f_0.5.png --hd final_0.5.png --ai ai_0.5.png \
  --box 150,540,1750,1440 --title "标题页 · 0.5 秒"
```

`--box` 是 4K 坐标（x0,y0,x1,y1）；原片面板自动取 1/2 坐标再 2× 放大。`--ai` 可省略（只出两列）。
抽帧：`ffmpeg -ss <t> -i x.mp4 -frames:v 1 x.png`。字体自动找 macOS/Windows/Linux 中文字体。

## 5. 交付与汇报

- 命名：`<原名>_4K高清版.mp4`、`<原名>_4K_AI超分版.mp4`、`<原名>_画质对比.png`。
- 汇报：原片参数；推荐哪版 + 原因；文件大小 / 码率；模型更新检查结果；AI 版小字风险。

## 文件

- `scripts/`：`setup_env.py`（一次性安装）、`paths.py`、`sr_models.py`、`probe_video.py`、`make_4k_hd.py`、`ai_video.py`、`check_updates.py`、`make_compare.py`、`upscale_frame.py`
- `README.md`：给人看的使用说明（GitHub 首页）
- `references/models.md`：模型清单、下载渠道、实测数据、更新步骤
- `references/troubleshooting.md`：踩过的坑（含 Windows / 沙箱）

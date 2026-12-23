# video-hd-upscale

把低码率 / 低分辨率的视频做成 4K——给 Codex / WorkBuddy 等 Agent 用的本地「视频高清化」skill（也完全可以当普通命令行工具用）。

- **4K高清版（默认，首选）**：ffmpeg Lanczos 放大 + CAS 锐化 + H.264 CRF14 高码率 + 音频响度标准化。**文字 100% 忠实**，速度快（23 秒片子约 20 秒）。
- **4K AI 超分版（可选）**：Real-ESRGAN `realesr-animevideov3-x2` 逐帧 2× 超分。笔画更锐，但 10px 级小灰字会被轻微改字形 —— skill 里会明确提示这个风险。
- **画质对比图**：原片放大 2× / 4K高清版 / 4K AI超分版，同区域 100% 三列并排。
- **跨平台**：Windows / macOS / Linux 同一套 Python 脚本；`setup_env.py` 一键把 venv 和模型装到 `~/VideoUpscaleToolkit`。
- **模型更新检查**：`scripts/check_updates.py` 查 PyPI 有没有新版；有则先询问用户是否更新，不自动更新。

## 适合 / 不适合

| 适合 | 不适合 |
|---|---|
| 屏幕录制、PPT、UI 演示、文字多的视频 | 纯转码 / 剪辑 / 压缩（直接 ffmpeg 就行） |
| 低码率（如 300 kbps）的 1080p 演示片 | 想要“真 4K 细节”（1080p 源放大不会凭空多出细节） |

## 快速开始

### 1. 安装 skill

仓库根目录就是 skill 本体（`SKILL.md` + `scripts/` + `references/`）。

```bash
# Codex（其他支持 Agent Skills 的工具同理，放进它的 skills 目录或导入 zip）
git clone https://github.com/<your-name>/video-hd-upscale ~/.codex/skills/video-hd-upscale
```

### 2. 一次性安装运行环境

前置：**Python 3.8–3.12**（推荐 3.10–3.12）、**ffmpeg / ffprobe**。

```bash
# Windows
winget install Gyan.FFmpeg
winget install Python.Python.3.12      # 没装 Python 时
# macOS
brew install ffmpeg                    # brew install python@3.12
# Linux
sudo apt install ffmpeg
```

```bash
cd ~/.codex/skills/video-hd-upscale
python scripts/setup_env.py
# 国内网络可加镜像:  python scripts/setup_env.py --index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

脚本会在 `~/VideoUpscaleToolkit`（Windows：`C:\Users\<你>\VideoUpscaleToolkit`）建 venv →
装 `opencv-python-headless / numpy / pillow` → 装 `realesrgan-ncnn-py==2.0.0`（**wheel 自带全部 Real-ESRGAN 模型**）→
把模型拷到 `models/realesrgan/` → 生成 SHA256。

### 3. 开干

`$PY` = toolkit 里的 Python：macOS/Linux `~/VideoUpscaleToolkit/venv/bin/python`，Windows `%USERPROFILE%\VideoUpscaleToolkit\venv\Scripts\python.exe`。

```bash
# 看原片：分辨率 / 帧率 / 码率 / 响度 / 切镜时间 / 1fps 缩略图 / 抽样帧
"$PY" scripts/probe_video.py "input.mp4" /tmp/vid_probe

# 4K 高清版（默认，文字最忠实）
"$PY" scripts/make_4k_hd.py "input.mp4" "output_4K高清版.mp4"

# 4K AI 超分版（GPU；23 秒 1080p@24 约 15 分钟；GPU 初始化失败可加 --cpu）
"$PY" scripts/ai_video.py "input.mp4" "output_4K_AI超分版.mp4" realesr-animevideov3-x2

# 三列画质对比图（--box 为 4K 坐标；--ai 可省略）
"$PY" scripts/make_compare.py --out compare.png \
  --orig f_0.5.png --hd final_0.5.png --ai ai_0.5.png \
  --box 150,540,1750,1440 --title "标题页 · 0.5 秒"
```

或者直接对 agent 说：**「用 $video-hd-upscale 把这个视频高清化到 4K」**，它会按 `SKILL.md` 的流程走
（先查模型更新 → 看原片 → 选版本 → 出片 → 验证 → 生成对比图）。

## 脚本一览

| 脚本 | 作用 |
|---|---|
| `setup_env.py` | 一次性安装：venv + 依赖 + realesrgan-ncnn-py（自带模型）+ 拷模型 + SHA256 |
| `probe_video.py` | 看原片：ffprobe 概要、响度、切镜、1fps 拼图、抽样帧 |
| `make_4k_hd.py` | 4K高清版：Lanczos + CAS + x264 CRF14 + 音频标准化（不依赖 AI 模型） |
| `ai_video.py` | 4K AI 超分版：Real-ESRGAN `realesr-animevideov3-x2`，`--cpu` 可兜底 |
| `make_compare.py` | 三列画质对比图（自动找 macOS / Windows / Linux 中文字体） |
| `upscale_frame.py` | 单帧超分（试模型 / 做对比） |
| `check_updates.py` | 查 PyPI 有没有新版包（模型随包分发） |
| `paths.py` / `sr_models.py` | 找 toolkit 目录 / 从 `models/` 加载模型 |

## 默认产物规格

- 分辨率 3840×2160，**保持原帧率，不插帧**（录屏插帧容易在文字移动时果冻）
- 视频：H.264 High@5.1，yuv420p，bt709，CRF 14，`+faststart`
- 音频：AAC 192k / 48 kHz / 立体声；先 `pan` 双声道再 `loudnorm` 到 −16 LUFS（顺序反了会差 3 dB）
- 命名惯例：`<原名>_4K高清版.mp4`、`<原名>_4K_AI超分版.mp4`、`<原名>_画质对比.png`

## 两个版本怎么选

- 有中小号文字（UI / 录屏 / PPT）→ **先用 4K高清版**：文字 100% 忠实、快。
- 想要更强的锐度、能接受小字个别笔画变形 → 再出 **AI 超分版**，两版一起对比给用户挑。
- 实测结论（文字类画面）：`realesr-animevideov3-x2` 对大标题更锐，但 10–12px 小灰字会变成形似字；
  `realesrgan-x4plus` / `x4plus-anime` 太慢；Real-CUGAN 会把小字糊成噪点。详见 `references/models.md`。

## 目录结构

```
video-hd-upscale/
├── SKILL.md                 # 给 agent 的流程指令
├── README.md                # 本文件
├── LICENSE                  # MIT
├── agents/openai.yaml       # 显示名 / 默认提示词等 UI 元数据
├── scripts/                 # 全部可用脚本（跨平台 Python）
└── references/
    ├── models.md            # 模型来源 / 清单 / 实测数据 / 更新步骤
    └── troubleshooting.md   # 踩过的坑（沙箱 GPU、响度顺序、颜色矩阵、Windows…）
```

> 运行时的 `venv/`、`models/`、`wheels/` 不入库（`.gitignore` 已排除），由 `setup_env.py` 安装。

## 模型与版本

- 模型：Real-ESRGAN 官方权重（随 `realesrgan-ncnn-py 2.0.0` wheel 分发，2023-12-30 发布，目前最新）。
- 官方备用下载：<https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0>
- 升级前先跑 `scripts/check_updates.py`；有新版先询问用户。

## 已知限制

- 源是 1080p 时，“4K” 是放大，不会新增真实细节；但码率从几百 kbps 提到几 Mbps，压缩糊块会明显消失。
- AI 超分版会重绘细节，小字可能变形；正式交付优先 4K高清版。
- `ai_video.py` 目前写死 1920×1080@24fps → 3840×2160@24fps（改脚本顶部 `W/H/OW/OH/FPS` 可适配其他源）。

## 第三方组件与许可

本仓库只包含脚本与文档，不包含模型权重、二进制或 FFmpeg。运行时安装的第三方组件：

| 组件 | 许可 |
|---|---|
| [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN)（模型） | BSD-3-Clause |
| [ncnn](https://github.com/Tencent/ncnn) | BSD-3-Clause |
| [realesrgan-ncnn-py](https://github.com/Final2x/realesrgan-ncnn-py) | BSD-3-Clause |
| FFmpeg（外部命令，不随仓库分发） | 取决于你安装的构建（LGPL/GPL） |

## License

[MIT](LICENSE)

# 模型来源、清单、实测数据与更新步骤

## 0. 模型从哪来 / 新机器怎么下（Windows / macOS / Linux 通用）

模型权重 **随 PyPI 包 `realesrgan-ncnn-py` 的 wheel 一起分发**，装包 = 拿到模型，无需另找权重。

1. **推荐：`python scripts/setup_env.py`**（在 skill 目录执行）
   自动建 venv、装依赖、装 `realesrgan-ncnn-py==2.0.0`（`--no-deps`）、把包内 `models/` 拷到
   `$TOOLKIT/models/realesrgan/`、生成 `SHA256SUMS`。默认 toolkit = `~/VideoUpscaleToolkit`
   （Windows：`C:\Users\<你>\VideoUpscaleToolkit`）。
   国内网络加：`--index-url https://pypi.tuna.tsinghua.edu.cn/simple`（或 aliyun 镜像）。
2. **手动 pip**：
   ```
   python -m venv venv
   venv\Scripts\pip install pillow numpy opencv-python-headless          # Windows（POSIX 换成 venv/bin/pip）
   venv\Scripts\pip install --no-deps realesrgan-ncnn-py==2.0.0          # --no-deps 避免拉 opencv-python
   ```
   wheel 支持的平台（2.0.0）：Windows **amd64** cp38–cp312；macOS cp39+ arm64 universal2（cp38 仅 x86_64）；
   Linux **x86_64** cp38–cp312。→ **不要用 Python 3.13+**，也不支持 Windows 32 位 / ARM。
3. **官网 zip（备用 / 离线）**：<https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0>
   - `realesrgan-ncnn-vulkan-20220424-windows.zip`：里面有 `realesrgan-ncnn-vulkan.exe` + `models/*.bin,*.param`。
   - 把 `models/realesr-animevideov3-x2.bin/.param` 等拷到 `$TOOLKIT/models/realesrgan/` 即可被本 skill 的
     `ai_video.py` 使用（Python 绑定仍需上面第 1/2 步的 pip 包）。
   - 同名文件与 wheel 内一致；macOS/Linux 也有对应 zip。
4. 校验：`models/realesrgan_SHA256SUMS.txt`
   （`shasum -a 256` / Windows `certutil -hashfile <file> SHA256`）。

## 1. 本地模型清单（`$TOOLKIT/models/realesrgan/`）

| 模型 | 放大 | .bin 大小 | 说明 |
|---|---|---|---|
| `realesr-animevideov3-x2` | 2× | 1.2 MB | **AI 超分版主用**：快、对扁平图形/大字友好 |
| `realesr-animevideov3-x3` | 3× | 1.2 MB | 同系列 3× |
| `realesr-animevideov3-x4` | 4× | 1.2 MB | 同系列 4× |
| `realesrgan-x4plus-anime` | 4× | 8.9 MB | 二次元向，慢 |
| `realesrgan-x4plus` | 4× | 33.4 MB | 通用拍照向，最慢 |

加载方式：`scripts/sr_models.py` 用 `Realesrgan(model=-1)` 后 `_load(param_path=..., model_path=..., scale=...)`，
直接从 toolkit 的 `models/` 读权重（不依赖 site-packages 里的副本）。

> 试过但**没有纳入**的：Real-CUGAN（`realcugan-ncnn-py`）、`realesrgan-x4plus` / `x4plus-anime`、`animevideov3-x3/x4`。
> 结论见第 3 节——它们要么把小字糊成噪点，要么太慢。

## 2. 实测基准（Apple M4 / 24GB，Vulkan=Metal via MoltenVK；Windows 独显/核显预计同量级）

单帧 1920×1080 或局部 640×360 裁片：

| 模型 | 输入 | 耗时 | 推算整段 566 帧 |
|---|---|---|---|
| realesr-animevideov3-x2 | 1920×1080 | 1.3–1.6 s/帧（整段 909 s） | **≈15 分钟** |
| realesr-animevideov3-x4 | 640×360 | 0.18 s/裁片 | 快，但字形更差 |
| realesrgan-x4plus-anime | 640×360 | 1.6 s/裁片（≈14 s/帧） | ≈2.5 小时，不可用 |
| realesrgan-x4plus | 640×360 | 5.1 s/裁片（≈45 s/帧） | ≈7 小时，不可用 |

ffmpeg 4K 高清版（scale+cas+x264 crf14 preset slow，含音频）：23.6 秒片子约 15–22 秒，文件约 11–14 MB。

## 3. 画质结论（文字类画面，1920×1080@300kbps 演示视频实测）

- **4K高清版（Lanczos + CAS 0.5）**：文字 100% 忠实，SSIM（缩回 1080p 与原片比）0.998–0.999；推荐默认。
- **realesr-animevideov3-x2**：大字/标题更锐，观感好；但 10–12px 的小灰字会被轻微改字形
  （小字号的“来源 / 机构名”之类会变成形似的字）。→ 只作为“AI 超分版”可选交付，且必须提示此风险。
- **realesrgan-x4plus / x4plus-anime**：同样改小字，且太慢。
- **Real-CUGAN**（二次元向）：小字直接糊成噪点，淘汰。
- 在普通观看距离 / 整幅画面下，高清版与 AI 版差别不大；放大到 100% 才明显。

## 4. 会更新吗 & 更新步骤

模型权重随 PyPI 包分发（包不变 = 权重不变）。

- 2026-12-23 查询：`realesrgan-ncnn-py` 最新 **2.0.0**（2023-12-30 上传），本地同为 2.0.0。
- 每次任务前跑：`"$PY" "$SKILL/scripts/check_updates.py"`；退出码 1 = 有新版。
- **有新版时：先询问用户是否更新，用户同意后再动，不要自动更新。**
- 更新流程（经用户同意后）：
  1. `"$TOOLKIT/venv/bin/pip" install -U realesrgan-ncnn-py`（Windows 把 bin 换 Scripts）
  2. 新 wheel 存进 `$TOOLKIT/wheels/`（`pip download --no-deps -d wheels realesrgan-ncnn-py`）
  3. 把新包 `site-packages/realesrgan_ncnn_py/models/` 同步到 `$TOOLKIT/models/realesrgan/`，重算 `realesrgan_SHA256SUMS.txt`
  4. 用 1 秒小片重测 `scripts/ai_video.py`
- 社区会不断出新架构（不在上述 PyPI 包里）。若用户问“有没有更强的新模型”，再单独调研，别擅自引入。

## 5. 成片参数参考（某 23.6 秒演示视频实测）

- 原片：1920×1080，24fps，23.58s，566 帧；视频 298 kbps；音频 AAC mono 48kHz 118 kbps；总 1.2 MB；响度 −21.9 LUFS。
- 4K高清版：3840×2160，24fps，566 帧，H.264 High@5.1 + AAC 192k stereo，bt709，≈11.3 MB（3.8 Mbps），−16.3 LUFS / TP −2.7 dBTP。
- 4K AI 超分版：同为 4K 24fps，≈17.7 MB（6.0 Mbps）。
- 音画无偏移（互相关 lag = 0）。

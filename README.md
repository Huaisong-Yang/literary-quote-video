# Literary Quote Video (`literary-quote-video`)

> 将文学名句与原著关键情节转化为 **B站 16:9 电影感短片** 的 Antigravity Skill & Plugin：支持 **Google Flow (`flow.google`)** 与 **Gemini API** 双工作流，自动渲染 **中央艺术日文竖排（縦書き）+ 右下角中文译文与单一出处** 的纯黑延长片尾，并同时输出 **银盐高对比黑白版**、**昭和 35mm 彩色胶片版** 及 **B站高清封面图**。

An Antigravity Skill & Plugin that turns literary quotes and their narrative motifs into cinema-grade 16:9 short videos using **Google Flow** or the **Gemini API**, complete with pure-black Japanese vertical calligraphy (`Yuji Syuku`) endcards, pure ambient soundscapes, dual **Silver-Halide B&W** & **Showa 35mm Color** editions, and ready-to-upload Bilibili covers.

---

## 效果预览 / Showcase (`三島由紀夫『潮騒』`)

| B站黑白封面 (`cover_bw.png`) | 纯黑延长片尾 (`endcard_bw.png`) |
| :---: | :---: |
| ![Cover B&W](assets/showcase_cover_bw.png) | ![Endcard B&W](assets/showcase_endcard_bw.png) |

---

## 核心特性 / Features

- **原著情节三镜头叙事（3-Shot Literary Arc）**：先核对原句前后文与核心情节，拆解为“远眺/起幅 → 试炼/记忆 → 归来/呼应”三段 16:9 镜头 Prompt，严禁 AI 画面内生成乱码文字。
- **双生成后端**：
  - **Google Flow 网页工作流（默认推荐）**：直接在 `https://flow.google` 用 Veo 生成 16:9 高清片段，导入 `clips/` 一键合成。
  - **Gemini API 自动化模式**：使用 `google-genai` SDK（`gemini-omni-1.2-flash` / `veo-*`）自动生成并下载片段。
- **艺术日文竖排 + 右下角译文与单一出处**：
  - 画面中央采用日本书法字体 **Yuji Syuku** 竖排（`縦書き`，右起列序、90° 顺时针旋转竖排引号 `「」『』`、右上角句读 `、` `。`、柔和投影）；
  - 右下角使用楷体（`STKAITI` / `Noto Serif SC`）右对齐中文译文 + 细分割线 + 单一原著出处；
  - 默认 **纯黑底（`#000000`）停留 8.5 秒**（`1s` 淡入 + `~6.5s` 静默阅读 + `1s` 淡出）。
- **纯环境音双视觉版本 + 自动封面**：
  - `final_bw.mp4`：高对比银盐黑白老电影质感（默认主推）；
  - `final_color.mp4`：昭和 1950 年代 35mm 彩色胶片质感；
  - `cover_bw.png` / `cover.png`：基于高潮帧自动生成 1920×1080 B站竖排书法封面图。

---

## 快速开始 / Quick Start

### 1. 作为 Antigravity Plugin / Skill 安装

- **方式一（Plugin 安装）**：
  ```bash
  agy plugin install https://github.com/<your-username>/literary-quote-video
  ```
- **方式二（Workspace Skill 直接复用）**：将 `skills/literary-quote-video/` 复制到任意项目的 `.agents/skills/literary-quote-video/` 目录下，Antigravity 会自动发现并按需加载。

### 2. 安装 Python 依赖与开源书法字体

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe skills/literary-quote-video/scripts/setup_fonts.py
```

> Linux / macOS 用户若系统无楷体，可追加 `--with-sc` 一并下载 `NotoSerifSC-Regular.ttf`：
> ```bash
> python skills/literary-quote-video/scripts/setup_fonts.py --with-sc
> ```

### 3. 运行示例（三岛由纪夫《潮骚》）

1. **预览纯黑书法片尾**：
   ```bash
   python skills/literary-quote-video/scripts/pipeline.py \
     --storyboard examples/mishima-shiosai/storyboard.json \
     --mode preview-endcard
   ```
2. **合成双版本成片与 B站封面**：将从 Google Flow 下载的三段视频放入 `output/mishima-shiosai/clips/shot_01.mp4`、`shot_02.mp4`、`shot_03.mp4` 后运行：
   ```bash
   python skills/literary-quote-video/scripts/pipeline.py \
     --storyboard examples/mishima-shiosai/storyboard.json \
     --mode web-import
   ```
   输出位于 `output/mishima-shiosai/`：`final_bw.mp4`、`final_color.mp4`、`cover_bw.png`、`cover.png`。

---

## 目录结构 / Repository Structure

```text
literary-quote-video/
├── plugin.json                              # Antigravity plugin manifest
├── README.md
├── LICENSE                                  # MIT License
├── requirements.txt
├── assets/                                  # Showcase cover & endcard images
├── examples/
│   └── mishima-shiosai/
│       └── storyboard.json                  # 《潮骚》三镜头完整分镜示例
└── skills/
    └── literary-quote-video/
        ├── SKILL.md                         # Antigravity Skill 主指令
        ├── references/
        │   ├── prompt_guide.md              # 文学意象转三镜头英文 Prompt 规范
        │   └── typography_guide.md          # 日文竖排书法与纯黑片尾排版规范
        └── scripts/
            ├── setup_fonts.py               # 自动下载 SIL OFL 开源书法字体
            ├── pipeline.py                  # 主流水线（预览 / Flow 导入 / API 生成）
            ├── render_endcard.py            # 纯黑竖排片尾与 B站封面渲染器
            ├── generate_video.py            # Gemini API 视频生成客户端
            └── generate_narration.py        # 可选日语朗读生成器
```

---

## 字体与许可 / License & Credits

- 本项目代码基于 **MIT License** 开源。
- 日文书法字体 **Yuji Syuku**（片岡裕司 / Kinuta Font Factory）及 **Noto Serif SC**（Google）均采用 **SIL Open Font License 1.1 (OFL)**，由 `setup_fonts.py` 按需从 Google Fonts 官方仓库下载，不随仓库打包二进制字体文件。

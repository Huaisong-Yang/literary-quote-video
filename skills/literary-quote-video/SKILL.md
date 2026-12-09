---
name: literary-quote-video
description: >-
  Use this skill when the user wants to create a cinematic literary quote video
  from a novel, poem, or essay using Google Flow (flow.google) or Gemini API
  and assemble a high-resolution Bilibili-ready 16:9 (or 9:16) MP4 with artistic
  Japanese vertical calligraphy (縦書き), Chinese translation, single Japanese
  attribution, Bilibili cover images, and dual visual editions (Showa 35mm
  color and silver-halide B&W) with pure ambient audio.
---

# Literary Quote Video Workflow

This skill turns a literary quote and its surrounding narrative context into a
3-shot cinematic short video with an authentic bilingual literary endcard,
supporting **Google Flow (`https://flow.google`)** web filmmaking (`web-import`
mode) as well as automated Gemini API generation (`api` mode).

## Directory Structure

- `scripts/setup_fonts.py` — Downloads SIL OFL calligraphy font (`YujiSyuku-Regular.ttf`) on first run
- `scripts/pipeline.py` — End-to-end orchestrator (`web-import`, `api`, `preview-endcard`)
- `scripts/generate_video.py` — Optional API generator (`gemini-omni-1.2-flash` / `veo-*`)
- `scripts/generate_narration.py` — Optional Japanese TTS helper (unused in ambient-only default)
- `scripts/render_endcard.py` — Renders 1920×1080 artistic Japanese vertical calligraphy (`YujiSyuku`) centered + Chinese KaiTi translation & single Japanese attribution at bottom-right, plus Bilibili 16:9 covers
- `references/prompt_guide.md` — Rules for translating literary scenes into 3-shot Showa/cinematic prompts
- `references/typography_guide.md` — Artistic vertical typesetting (`縦書き`) & bottom-right bilingual card specifications

## Standard Procedure

### 0. First-Time Setup (Fonts & Dependencies)
Ensure Python packages (`google-genai`, `pillow`, `imageio-ffmpeg`, `python-dotenv`) are installed and download the required calligraphy font (`YujiSyuku-Regular.ttf`):
```bash
python scripts/setup_fonts.py
```
*(Add `--with-sc` on Linux/macOS systems that lack `STKAITI.TTF`.)*

### 1. Verify Literary Text & Plot Context
Verify the exact original quote (including preceding sentence if needed), its chapter context and physical motifs (props, weather, time of day, posture), and craft a polished Chinese translation + single original attribution (`—— Author『Work』`).

### 2. Author `output/<slug>/storyboard.json`
Create `output/<slug>/storyboard.json` with:
- `slug`: Output directory name under `output/`
- `cover_title` / `cover_author`: Short vertical title/author for Bilibili 16:9 cover
- `aspect_ratio`: `"16:9"` (default for Bilibili, 1920×1080) or `"9:16"`
- `endcard_bg`: `"black"` (pure `#000000` default) or `"frame"`
- `endcard_seconds`: `8.5` (default ~6.5s clear reading hold + 1s fade-in + 1s fade-out)
- `japanese_columns`: Array of vertical Japanese strings (laid out right-to-left in center)
- `chinese_lines`: Array of horizontal Chinese translation lines (bottom-right)
- `chinese_attribution`: Single attribution line, e.g. `"—— 三島由紀夫『潮騒』"`
- `shots`: 3-shot narrative definitions (`shot_01`, `shot_02`, `shot_03`) following [prompt_guide.md](./references/prompt_guide.md)

### 3. Preview Endcard
Always preview and visually inspect the artistic endcard before final assembly:
```bash
python scripts/pipeline.py --storyboard output/<slug>/storyboard.json --mode preview-endcard
```
Inspect `output/<slug>/endcard_preview.png` to verify all CJK kanji, rotated vertical brackets, and single bottom-right attribution render cleanly.

### 4. Generate 3 Shots in Google Flow (Primary Workflow)
1. Open `https://flow.google` in the built-in browser (or resume the logged-in browser subagent).
2. Create a 16:9 landscape project and generate `shot_01`, `shot_02`, `shot_03` from `storyboard.json`.
3. Download the generated MP4 clips into `output/<slug>/clips/` as `shot_01.mp4`, `shot_02.mp4`, `shot_03.mp4`.
4. Run final assembly:
   ```bash
   python scripts/pipeline.py --storyboard output/<slug>/storyboard.json --mode web-import
   ```

### 5. Verify Bilibili Deliverables
Outputs written to `output/<slug>/` (pure ambient audio by default, pure black 8.5s endcard):
- `final_bw.mp4` — High-contrast silver-halide B&W Showa cinema edition (recommended primary release)
- `final_color.mp4` — 1950s Showa 35mm color film edition
- `cover_bw.png` & `cover.png` — Clean 1920×1080 Bilibili covers
Verify resolution (`1920x1080`), codec (`h264` + `aac`), and inspect extracted key frames.

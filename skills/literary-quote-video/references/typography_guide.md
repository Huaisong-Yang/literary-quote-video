# Artistic Japanese Vertical (縦書き) & Bottom-Right Bilingual Endcard Guide

## Canvas & Atmospheric Backdrop (Bilibili 16:9)
- Resolution: `1920 × 1080` (`yuv420p` H.264 target).
- Background: **Pure solid black (`#000000`)** by default (`"endcard_bg": "black"`), with `8.5s` endcard duration (`1.0s` crossfade-in, `~6.5s` clear reading hold, `1.0s` fade-out) for maximum legibility and literary gravitas. (Optional blurred last-frame backdrop when `"endcard_bg": "frame"`.)

## Centerpiece: Artistic Japanese Vertical Typesetting (`縦書き`)
- **Placement**: Horizontally centered around `x = 960` and vertically centered in the upper-middle/center (`start_y >= 95`), commanding the frame as the visual focal point.
- **Font**: `YujiSyuku-Regular.ttf` (handwritten brush calligraphy, SIL OFL) at `48px` with a subtle soft drop-shadow (`(0, 0, 0, 125)` at `(+2, +3)`).
- **Columns & Punctuation**:
  - Columns flow **right-to-left** (`col_spacing = 2.15 * font_size`); characters flow **top-to-bottom**.
  - Vertical brackets (`「`, `」`, `『`, `』`, `（`, `）`, `—`, `…`) are rotated **90° clockwise** on a temporary transparent tile for authentic literary brush typography.
  - `、` and `。` are offset into the **upper-right quadrant** of their character cell.

## Bottom-Right Corner: Chinese Translation & Bilingual Attribution
- **Placement**: Right-aligned at `right_x = width - 105`, anchored near `bottom_y = height - 85` so it balances the centerpiece without crowding it.
- **Font**: Calligraphic KaiTi (`STKAITI.TTF`, falling back to `NotoSerifSC-Regular.ttf`) at `28px` for translation lines and `23px` for attribution, separated by a delicate `110px` right-aligned hairline (`rgba(235, 229, 216, 0.31)`).
- Always visually inspect `endcard_preview.png` to confirm zero tofu (`□`) glyphs on rare kanji (e.g., `艱`, `難`, `騒`).

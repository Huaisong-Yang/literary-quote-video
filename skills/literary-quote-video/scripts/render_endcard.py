#!/usr/bin/env python3
"""Render 16:9 (1920x1080) literary endcards (Color and Silver-Halide B&W)
with artistic Japanese vertical calligraphy (縦書き) centered as the focal point,
and Chinese translation + single Japanese attribution in the bottom-right corner,
plus minimal Bilibili 16:9 cover images.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

SKILL_ROOT = Path(__file__).resolve().parent.parent
FONTS_DIR = SKILL_ROOT / "resources" / "fonts"

ROTATE_90_CW_CHARS = {"「", "」", "『", "』", "（", "）", "【", "】", "〈", "〉", "《", "》", "—", "ー", "…"}
UPPER_RIGHT_PUNCT = {"、", "。"}


def _pick_font(candidates: list[Path], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    raise FileNotFoundError(f"None of the font candidates exist: {candidates}")


def get_jp_font(size: int) -> ImageFont.FreeTypeFont:
    return _pick_font(
        [
            FONTS_DIR / "YujiSyuku-Regular.ttf",
            FONTS_DIR / "ShipporiMincho-Regular.ttf",
            FONTS_DIR / "NotoSerifJP-Regular.otf",
            Path(r"C:\Windows\Fonts\msgothic.ttc"),
            Path(r"C:\Windows\Fonts\simsun.ttc"),
        ],
        size=size,
    )


def get_sc_font(size: int) -> ImageFont.FreeTypeFont:
    return _pick_font(
        [
            Path(r"C:\Windows\Fonts\STKAITI.TTF"),
            FONTS_DIR / "NotoSerifSC-Regular.ttf",
            Path(r"C:\Windows\Fonts\simsun.ttc"),
            Path(r"C:\Windows\Fonts\msyh.ttc"),
        ],
        size=size,
    )


def _crop_to_aspect(base: Image.Image, width: int, height: int) -> Image.Image:
    scale = max(width / base.width, height / base.height)
    resized = base.resize(
        (int(base.width * scale), int(base.height * scale)),
        Image.Resampling.LANCZOS,
    )
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def prepare_background(
    width: int,
    height: int,
    bg_image_path: Path | None = None,
    bw: bool = False,
    solid_black: bool = False,
) -> Image.Image:
    """Create a pure black or deep atmospheric background from the video's final frame."""
    if solid_black:
        return Image.new("RGBA", (width, height), (0, 0, 0, 255))

    if bg_image_path and bg_image_path.exists():
        base = Image.open(bg_image_path).convert("RGB")
        cropped = _crop_to_aspect(base, width, height)
        if bw:
            cropped = ImageOps.grayscale(cropped).convert("RGB")
            cropped = ImageEnhance.Contrast(cropped).enhance(1.22)
        blurred = cropped.filter(ImageFilter.GaussianBlur(radius=22))
        darkened = ImageEnhance.Brightness(blurred).enhance(0.28)
        bg = darkened.convert("RGBA")
    else:
        grad = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grad)
        for y in range(height):
            t = y / height
            if bw:
                v = int(26 * (1 - t) + 12 * t)
                gd.line([(0, y), (width, y)], fill=(v, v, v, 255))
            else:
                r = int(28 * (1 - t) + 10 * t)
                g = int(34 * (1 - t) + 16 * t)
                b = int(46 * (1 - t) + 26 * t)
                gd.line([(0, y), (width, y)], fill=(r, g, b, 255))
        bg = grad

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rectangle([(0, 0), (width, height)], fill=(6, 9, 14, 90))
    return Image.alpha_composite(bg, overlay)


def measure_vertical_column_height(text: str, cell_step: int) -> int:
    """Estimate vertical pixel height of a single vertical column."""
    total = 0
    for ch in text:
        if ch in UPPER_RIGHT_PUNCT:
            total += int(cell_step * 0.52)
        elif ch in ROTATE_90_CW_CHARS:
            total += int(cell_step * 0.92)
        else:
            total += cell_step
    return total


def draw_vertical_column(
    canvas: Image.Image,
    draw: ImageDraw.ImageDraw,
    text: str,
    center_x: int,
    start_y: int,
    cell_step: int,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    shadow_fill: tuple[int, int, int, int] = (0, 0, 0, 125),
) -> int:
    """Draw one vertical Japanese column top-to-bottom with soft drop shadow and return ending y."""
    y = start_y
    font_size = font.size
    shadow_dx, shadow_dy = 2, 3

    for ch in text:
        bbox = draw.textbbox((0, 0), ch, font=font)
        gw = bbox[2] - bbox[0]
        gh = bbox[3] - bbox[1]

        if ch in UPPER_RIGHT_PUNCT:
            gx = center_x + int(font_size * 0.14)
            gy = y - int(font_size * 0.42)
            draw.text((gx + shadow_dx, gy + shadow_dy), ch, font=font, fill=shadow_fill)
            draw.text((gx, gy), ch, font=font, fill=fill)
            y += int(cell_step * 0.52)
        elif ch in ROTATE_90_CW_CHARS:
            pad = int(font_size * 1.6)
            for s_dx, s_dy, col in [(shadow_dx, shadow_dy, shadow_fill), (0, 0, fill)]:
                tile = Image.new("RGBA", (pad, pad), (0, 0, 0, 0))
                td = ImageDraw.Draw(tile)
                tx = (pad - gw) // 2 - bbox[0]
                ty = (pad - gh) // 2 - bbox[1]
                td.text((tx, ty), ch, font=font, fill=col)
                rotated = tile.rotate(-90, expand=False, resample=Image.Resampling.BICUBIC)
                px = center_x - pad // 2 + s_dx
                py = y + cell_step // 2 - pad // 2 + s_dy
                canvas.alpha_composite(rotated, dest=(px, py))
            y += int(cell_step * 0.92)
        else:
            gx = center_x - gw // 2 - bbox[0]
            gy = y + (cell_step - gh) // 2 - bbox[1]
            draw.text((gx + shadow_dx, gy + shadow_dy), ch, font=font, fill=shadow_fill)
            draw.text((gx, gy), ch, font=font, fill=fill)
            y += cell_step
    return y


def render_endcard(
    storyboard_path: Path,
    out_path: Path,
    bg_image_path: Path | None = None,
    bw: bool = False,
    solid_black: bool = False,
) -> Path:
    """Render the bilingual literary endcard PNG and return its path."""
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    aspect = storyboard.get("aspect_ratio", "16:9")
    width, height = (1920, 1080) if aspect == "16:9" else (1080, 1920)

    canvas = prepare_background(width, height, bg_image_path, bw=bw, solid_black=solid_black)
    draw = ImageDraw.Draw(canvas)

    jp_columns: list[str] = storyboard["japanese_columns"]
    cn_lines: list[str] = storyboard["chinese_lines"]
    cn_attr: str = storyboard["chinese_attribution"]

    jp_font_size = 48 if width == 1920 else 40
    cn_font_size = 28 if width == 1920 else 25
    cn_attr_size = 23 if width == 1920 else 21

    jp_font = get_jp_font(jp_font_size)
    cn_font = get_sc_font(cn_font_size)
    # Render Japanese attribution cleanly with YujiSyuku if it has Japanese brackets, else KaiTi
    has_jp_brackets = "『" in cn_attr or "』" in cn_attr
    attr_font = get_jp_font(cn_attr_size) if has_jp_brackets else get_sc_font(cn_attr_size)

    ivory = (246, 242, 234, 248)
    cn_color = (232, 227, 216, 220)
    cn_attr_color = (206, 200, 188, 200)
    rule_color = (235, 229, 216, 80)

    if width == 1920:
        cell_step = int(jp_font_size * 1.12)
        col_spacing = int(jp_font_size * 2.15)
        n_cols = len(jp_columns)
        total_span = (n_cols - 1) * col_spacing
        rightmost_x = width // 2 + total_span // 2

        max_col_h = max(measure_vertical_column_height(col, cell_step) for col in jp_columns)
        start_y = max(95, (height - max_col_h) // 2 - 20)

        for idx, col_text in enumerate(jp_columns):
            cx = rightmost_x - idx * col_spacing
            draw_vertical_column(canvas, draw, col_text, cx, start_y, cell_step, jp_font, ivory)

        right_x = width - 105
        bottom_y = height - 85
        line_h = int(cn_font_size * 1.55)

        attr_bbox = draw.textbbox((0, 0), cn_attr, font=attr_font)
        attr_w = attr_bbox[2] - attr_bbox[0]
        attr_h = attr_bbox[3] - attr_bbox[1]
        attr_y = bottom_y - attr_h
        draw.text((right_x - attr_w - attr_bbox[0], attr_y), cn_attr, font=attr_font, fill=cn_attr_color)

        rule_y = attr_y - 18
        draw.line([(right_x - 110, rule_y), (right_x, rule_y)], fill=rule_color, width=1)

        cn_block_bottom = rule_y - 18
        for i, line in enumerate(reversed(cn_lines)):
            lb = draw.textbbox((0, 0), line, font=cn_font)
            lw = lb[2] - lb[0]
            lh = lb[3] - lb[1]
            ly = cn_block_bottom - lh - i * line_h
            draw.text((right_x - lw - lb[0], ly), line, font=cn_font, fill=cn_color)
    else:
        cell_step = int(jp_font_size * 1.12)
        col_spacing = int(jp_font_size * 2.0)
        n_cols = len(jp_columns)
        rightmost_x = width // 2 + ((n_cols - 1) * col_spacing) // 2
        max_col_h = max(measure_vertical_column_height(col, cell_step) for col in jp_columns)
        start_y = max(180, (height - max_col_h) // 2 - 140)
        for idx, col_text in enumerate(jp_columns):
            cx = rightmost_x - idx * col_spacing
            draw_vertical_column(canvas, draw, col_text, cx, start_y, cell_step, jp_font, ivory)

        right_x = width - 85
        bottom_y = height - 110
        line_h = int(cn_font_size * 1.55)
        attr_bbox = draw.textbbox((0, 0), cn_attr, font=attr_font)
        attr_w = attr_bbox[2] - attr_bbox[0]
        attr_h = attr_bbox[3] - attr_bbox[1]
        attr_y = bottom_y - attr_h
        draw.text((right_x - attr_w - attr_bbox[0], attr_y), cn_attr, font=attr_font, fill=cn_attr_color)
        rule_y = attr_y - 16
        draw.line([(right_x - 95, rule_y), (right_x, rule_y)], fill=rule_color, width=1)
        cn_block_bottom = rule_y - 16
        for i, line in enumerate(reversed(cn_lines)):
            lb = draw.textbbox((0, 0), line, font=cn_font)
            lw = lb[2] - lb[0]
            lh = lb[3] - lb[1]
            ly = cn_block_bottom - lh - i * line_h
            draw.text((right_x - lw - lb[0], ly), line, font=cn_font, fill=cn_color)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, format="PNG")
    print(f"[saved] {out_path}")
    return out_path


def render_bilibili_cover(
    storyboard_path: Path,
    bg_image_path: Path,
    out_path: Path,
    bw: bool = False,
) -> Path:
    """Render a clean 1920x1080 Bilibili cover from a hero frame with vertical calligraphic title."""
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    width, height = 1920, 1080

    base = Image.open(bg_image_path).convert("RGB")
    cropped = _crop_to_aspect(base, width, height)
    if bw:
        cropped = ImageOps.grayscale(cropped).convert("RGB")
        cropped = ImageEnhance.Contrast(cropped).enhance(1.22)
    else:
        cropped = ImageEnhance.Contrast(cropped).enhance(1.06)

    canvas = cropped.convert("RGBA")
    # Subtle right-side gradient scrim so vertical title remains crisp over dusk sky/sea
    scrim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for x in range(width // 2, width):
        t = (x - width // 2) / (width // 2)
        alpha = int(145 * (t ** 1.4))
        sd.line([(x, 0), (x, height)], fill=(8, 11, 16, alpha))
    canvas = Image.alpha_composite(canvas, scrim)
    draw = ImageDraw.Draw(canvas)

    cover_title = storyboard.get("cover_title") or storyboard.get("japanese_attribution", "")
    cover_author = storyboard.get("cover_author") or ""

    title_font = get_jp_font(96)
    author_font = get_jp_font(38)

    ivory = (248, 244, 236, 250)
    ivory_muted = (224, 218, 206, 215)

    draw_vertical_column(
        canvas,
        draw,
        cover_title,
        center_x=width - 200,
        start_y=155,
        cell_step=116,
        font=title_font,
        fill=ivory,
        shadow_fill=(0, 0, 0, 165),
    )
    if cover_author:
        draw_vertical_column(
            canvas,
            draw,
            cover_author,
            center_x=width - 315,
            start_y=215,
            cell_step=48,
            font=author_font,
            fill=ivory_muted,
            shadow_fill=(0, 0, 0, 145),
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_path, format="PNG")
    print(f"[saved] {out_path}")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Render bilingual literary endcard")
    parser.add_argument("--storyboard", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--bg", type=Path, default=None)
    parser.add_argument("--bw", action="store_true", help="Render grayscale silver-halide backdrop")
    parser.add_argument("--solid-black", action="store_true", help="Use pure solid black (#000000) background")
    args = parser.parse_args()
    render_endcard(args.storyboard, args.out, args.bg, bw=args.bw, solid_black=args.solid_black)


if __name__ == "__main__":
    main()

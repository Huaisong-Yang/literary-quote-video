#!/usr/bin/env python3
"""End-to-end literary quote video pipeline for Bilibili (16:9 / 9:16).

Exports two pure-ambient editions by default:
- final_color.mp4 (1950s Showa color film look)
- final_bw.mp4 (high-contrast silver-halide B&W cinema look)
Plus 16:9 Bilibili covers (cover.png and cover_bw.png).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg

from generate_narration import generate_narration
from generate_video import generate_clips
from render_endcard import render_bilibili_cover, render_endcard

BW_CINEMA_VF = "hue=s=0,eq=contrast=1.18:brightness=-0.02,noise=alls=6:allf=t+u"


def get_ffmpeg() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def probe_media(media_path: Path) -> tuple[float, bool]:
    """Return (duration_seconds, has_audio) using ffmpeg -i stderr."""
    ffmpeg = get_ffmpeg()
    proc = subprocess.run(
        [ffmpeg, "-i", str(media_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    info = proc.stderr
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", info)
    duration = 0.0
    if m_dur:
        h, m, s = int(m_dur.group(1)), int(m_dur.group(2)), float(m_dur.group(3))
        duration = h * 3600 + m * 60 + s
    has_audio = "Audio:" in info
    return duration, has_audio


def run_ffmpeg(args: list[str]) -> None:
    ffmpeg = get_ffmpeg()
    cmd = [ffmpeg, "-y", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({proc.returncode}):\n{proc.stderr}")


def normalize_clip(src: Path, dst: Path, width: int, height: int, fps: int = 24) -> float:
    """Scale, crop/pad, and normalize clip to consistent H.264/AAC format; return duration."""
    dur, has_audio = probe_media(src)
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},fps={fps},format=yuv420p,setsar=1"
    )
    if has_audio:
        run_ffmpeg(
            [
                "-i",
                str(src),
                "-vf",
                vf,
                "-c:v",
                "libx264",
                "-crf",
                "17",
                "-preset",
                "medium",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-b:a",
                "192k",
                str(dst),
            ]
        )
    else:
        run_ffmpeg(
            [
                "-i",
                str(src),
                "-f",
                "lavfi",
                "-i",
                "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-vf",
                vf,
                "-shortest",
                "-c:v",
                "libx264",
                "-crf",
                "17",
                "-preset",
                "medium",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-b:a",
                "192k",
                str(dst),
            ]
        )
    norm_dur, _ = probe_media(dst)
    return norm_dur or dur


def concat_with_crossfade(clips: list[Path], out_path: Path, fade_sec: float = 0.6) -> float:
    """Concatenate normalized clips with video xfade and audio acrossfade."""
    if len(clips) == 1:
        run_ffmpeg(["-i", str(clips[0]), "-c", "copy", str(out_path)])
        dur, _ = probe_media(out_path)
        return dur

    durations = [probe_media(c)[0] for c in clips]
    inputs: list[str] = []
    for c in clips:
        inputs.extend(["-i", str(c)])

    filter_parts: list[str] = []
    v_prev = "[0:v]"
    a_prev = "[0:a]"
    cum_dur = durations[0]

    for i in range(1, len(clips)):
        offset = max(0.1, cum_dur - fade_sec)
        v_out = f"[v{i}]" if i < len(clips) - 1 else "[vout]"
        a_out = f"[a{i}]" if i < len(clips) - 1 else "[aout]"
        filter_parts.append(
            f"{v_prev}[{i}:v]xfade=transition=fade:duration={fade_sec}:offset={offset:.3f}{v_out}"
        )
        filter_parts.append(f"{a_prev}[{i}:a]acrossfade=d={fade_sec}{a_out}")
        v_prev = v_out
        a_prev = a_out
        cum_dur = offset + durations[i]

    run_ffmpeg(
        [
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-b:a",
            "192k",
            str(out_path),
        ]
    )
    total_dur, _ = probe_media(out_path)
    return total_dur


def _build_edition(
    storyboard_path: Path,
    joined_video: Path,
    joined_dur: float,
    last_frame: Path,
    out_video: Path,
    endcard_png: Path,
    work_dir: Path,
    endcard_dur: float,
    fps: int,
    bw: bool,
    solid_black: bool,
) -> float:
    """Render matching endcard and export final color or B&W edition; return fade_out_start."""
    render_endcard(
        storyboard_path,
        endcard_png,
        bg_image_path=None if solid_black else last_frame,
        bw=bw,
        solid_black=solid_black,
    )

    tag = "bw" if bw else "color"
    endcard_clip = work_dir / f"endcard_{tag}.mp4"
    run_ffmpeg(
        [
            "-loop",
            "1",
            "-i",
            str(endcard_png),
            "-f",
            "lavfi",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-t",
            f"{endcard_dur:.2f}",
            "-vf",
            f"fps={fps},format=yuv420p,setsar=1",
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-preset",
            "medium",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-b:a",
            "192k",
            "-shortest",
            str(endcard_clip),
        ]
    )

    xfade_sec = 1.0
    xfade_offset = max(0.5, joined_dur - xfade_sec)
    total_dur = xfade_offset + endcard_dur
    fade_out_start = max(0.5, total_dur - 1.0)

    v_prefix = f"[0:v]{BW_CINEMA_VF}[vsrc];[vsrc]" if bw else "[0:v]"
    run_ffmpeg(
        [
            "-i",
            str(joined_video),
            "-i",
            str(endcard_clip),
            "-filter_complex",
            (
                f"{v_prefix}[1:v]xfade=transition=fade:duration={xfade_sec}:offset={xfade_offset:.3f},"
                f"fade=t=out:st={fade_out_start:.3f}:d=1.0[vout];"
                f"[0:a][1:a]acrossfade=d={xfade_sec},"
                f"afade=t=out:st={fade_out_start:.3f}:d=1.0[aout]"
            ),
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-b:a",
            "192k",
            str(out_video),
        ]
    )
    print(f"[saved] {out_video}")
    return fade_out_start


def assemble_final_videos(storyboard_path: Path, with_narration: bool = False) -> tuple[Path, Path]:
    """Assemble final_color.mp4, final_bw.mp4, and Bilibili covers from clips."""
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    slug = storyboard["slug"]
    aspect = storyboard.get("aspect_ratio", "16:9")
    width, height = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    fps = 24

    out_dir = Path("output") / slug
    clips_dir = out_dir / "clips"
    work_dir = out_dir / "_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    raw_clips: list[Path] = []
    for index, shot in enumerate(storyboard.get("shots", []), start=1):
        shot_id = shot.get("id", f"shot_{index:02d}")
        candidate = clips_dir / f"{shot_id}.mp4"
        if candidate.exists():
            raw_clips.append(candidate)
    if not raw_clips:
        raw_clips = sorted(clips_dir.glob("*.mp4"))
    if not raw_clips:
        raise FileNotFoundError(
            f"No MP4 clips found in {clips_dir}. Generate via Google Flow or --mode api first."
        )

    print(f"Found {len(raw_clips)} clip(s): {[p.name for p in raw_clips]}")
    norm_clips: list[Path] = []
    norm_durations: list[float] = []
    for idx, src in enumerate(raw_clips, start=1):
        dst = work_dir / f"norm_{idx:02d}.mp4"
        dur = normalize_clip(src, dst, width, height, fps=fps)
        norm_clips.append(dst)
        norm_durations.append(dur)

    joined_path = work_dir / "joined_shots.mp4"
    joined_dur = concat_with_crossfade(norm_clips, joined_path, fade_sec=0.6)

    # Extract final frame for endcard backdrop + hero frame (~2.5s before end) for Bilibili covers
    last_frame_path = work_dir / "last_frame.png"
    run_ffmpeg(["-sseof", "-0.12", "-i", str(joined_path), "-vframes", "1", str(last_frame_path)])

    hero_frame_path = work_dir / "hero_frame.png"
    hero_ts = max(0.5, joined_dur - 2.5)
    run_ffmpeg(["-ss", f"{hero_ts:.2f}", "-i", str(joined_path), "-vframes", "1", str(hero_frame_path)])

    endcard_dur = float(storyboard.get("endcard_seconds", 8.5))
    solid_black = storyboard.get("endcard_bg", "black") == "black"

    final_color = out_dir / "final_color.mp4"
    fade_out_start = _build_edition(
        storyboard_path,
        joined_path,
        joined_dur,
        last_frame_path,
        final_color,
        out_dir / "endcard_color.png",
        work_dir,
        endcard_dur,
        fps,
        bw=False,
        solid_black=solid_black,
    )

    final_bw = out_dir / "final_bw.mp4"
    _build_edition(
        storyboard_path,
        joined_path,
        joined_dur,
        last_frame_path,
        final_bw,
        out_dir / "endcard_bw.png",
        work_dir,
        endcard_dur,
        fps,
        bw=True,
        solid_black=solid_black,
    )

    if width == 1920:
        render_bilibili_cover(storyboard_path, hero_frame_path, out_dir / "cover.png", bw=False)
        render_bilibili_cover(storyboard_path, hero_frame_path, out_dir / "cover_bw.png", bw=True)

    if with_narration:
        narration_path = generate_narration(storyboard_path)
        delay_sec = max(1.0, joined_dur - 5.0)
        delay_ms = int(delay_sec * 1000)
        final_narrated = out_dir / "final_narrated.mp4"
        run_ffmpeg(
            [
                "-i",
                str(final_color),
                "-i",
                str(narration_path),
                "-filter_complex",
                (
                    f"[0:a]volume=0.65[amb];"
                    f"[1:a]aresample=48000,adelay={delay_ms}|{delay_ms},volume=1.15[nar];"
                    f"[amb][nar]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,"
                    f"afade=t=out:st={fade_out_start:.3f}:d=1.0[aout]"
                ),
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-c:v",
                "copy",
                "-movflags",
                "+faststart",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-b:a",
                "192k",
                str(final_narrated),
            ]
        )
        print(f"[saved] {final_narrated}")

    return final_color, final_bw


def main() -> None:
    parser = argparse.ArgumentParser(description="Literary Quote Video Pipeline")
    parser.add_argument("--storyboard", type=Path, required=True, help="Path to storyboard.json")
    parser.add_argument(
        "--mode",
        choices=["api", "web-import", "preview-endcard"],
        default="web-import",
    )
    parser.add_argument("--model", type=str, default=None, help="Optional API model override")
    parser.add_argument("--with-narration", action="store_true", help="Also export optional narrated mix")
    args = parser.parse_args()

    storyboard = json.loads(args.storyboard.read_text(encoding="utf-8"))
    out_dir = Path("output") / storyboard["slug"]

    if args.mode == "preview-endcard":
        solid_black = storyboard.get("endcard_bg", "black") == "black"
        render_endcard(args.storyboard, out_dir / "endcard_preview.png", solid_black=solid_black)
        return

    if args.mode == "api":
        generate_clips(args.storyboard, model_name=args.model)

    assemble_final_videos(args.storyboard, with_narration=args.with_narration)


if __name__ == "__main__":
    main()

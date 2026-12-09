#!/usr/bin/env python3
"""Generate video clips from a storyboard using Google AI Studio / Gemini API.

Supports:
- Gemini Omni 1.2 Flash (`gemini-omni-1.2-flash`, default via Interactions API, up to 1080p)
- Veo models (`veo-*` via `generate_videos`) when explicitly requested
"""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

DEFAULT_VIDEO_MODEL = "gemini-omni-1.2-flash"


def _generate_with_omni(
    client: genai.Client,
    model_name: str,
    prompt: str,
    aspect_ratio: str,
    duration: int,
    out_path: Path,
    resolution: str = "1080p",
) -> None:
    duration = max(3, min(15, duration))
    interaction = client.interactions.create(
        model=model_name,
        input=[{"type": "text", "text": prompt}],
        response_format={
            "type": "video",
            "delivery": "uri",
            "aspect_ratio": aspect_ratio,
            "duration": duration,
            "resolution": resolution,
        },
    )
    output_video = getattr(interaction, "output_video", None)
    if not output_video or not getattr(output_video, "uri", None):
        raise RuntimeError(f"Omni returned no output_video URI: {interaction}")

    video_bytes = client.files.download(file=output_video.uri)
    out_path.write_bytes(video_bytes)


def _generate_with_veo(
    client: genai.Client,
    model_name: str,
    prompt: str,
    aspect_ratio: str,
    duration: int,
    out_path: Path,
) -> None:
    duration = max(5, min(8, duration))
    operation = client.models.generate_videos(
        model=model_name,
        prompt=prompt,
        config=types.GenerateVideosConfig(
            aspect_ratio=aspect_ratio,
            number_of_videos=1,
            duration_seconds=duration,
        ),
    )
    while not operation.done:
        print(f"  waiting for {out_path.name}...")
        time.sleep(15)
        operation = client.operations.get(operation)

    if not operation.response or not operation.response.generated_videos:
        raise RuntimeError(f"Veo returned no video for {out_path.name}: {operation}")

    video_obj = operation.response.generated_videos[0]
    video_bytes = client.files.download(file=video_obj.video)
    if isinstance(video_bytes, (bytes, bytearray)):
        out_path.write_bytes(video_bytes)
    else:
        video_obj.video.save(str(out_path))


def generate_clips(
    storyboard_path: Path,
    model_name: str | None = None,
    aspect_ratio_override: str | None = None,
    resolution: str = "1080p",
) -> list[Path]:
    """Generate MP4 clips for all shots in the storyboard."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Missing GEMINI_API_KEY (or GOOGLE_API_KEY). Put it in .env or environment variables."
        )

    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    slug = storyboard["slug"]
    aspect_ratio = aspect_ratio_override or storyboard.get("aspect_ratio", "16:9")

    clips_dir = Path("output") / slug / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    selected_model = model_name or DEFAULT_VIDEO_MODEL
    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=600 * 1000),
    )
    print(f"Using video model: {selected_model}")

    generated_paths: list[Path] = []
    for index, shot in enumerate(storyboard["shots"], start=1):
        shot_id = shot.get("id", f"shot_{index:02d}")
        out_path = clips_dir / f"{shot_id}.mp4"
        if out_path.exists() and out_path.stat().st_size > 0:
            print(f"[skip] {out_path} already exists")
            generated_paths.append(out_path)
            continue

        duration = int(shot.get("duration_seconds", 6))
        prompt = shot["prompt"]
        print(f"[generate] {shot_id} ({duration}s, {aspect_ratio}, {resolution})...")

        if "veo" in selected_model.lower():
            _generate_with_veo(client, selected_model, prompt, aspect_ratio, duration, out_path)
        else:
            _generate_with_omni(
                client, selected_model, prompt, aspect_ratio, duration, out_path, resolution=resolution
            )

        print(f"[saved] {out_path}")
        generated_paths.append(out_path)

    return generated_paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate storyboard clips via Gemini API")
    parser.add_argument("--storyboard", type=Path, required=True, help="Path to storyboard.json")
    parser.add_argument("--model", type=str, default=None, help="Model ID (default: gemini-omni-1.2-flash)")
    parser.add_argument("--aspect-ratio", type=str, default=None, help="Override aspect ratio (16:9 or 9:16)")
    parser.add_argument("--resolution", type=str, default="1080p", help="Output resolution (360p, 720p, 1080p, 4k)")
    args = parser.parse_args()
    generate_clips(args.storyboard, args.model, args.aspect_ratio, args.resolution)


if __name__ == "__main__":
    main()

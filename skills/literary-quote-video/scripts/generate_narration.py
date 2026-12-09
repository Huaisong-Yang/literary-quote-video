#!/usr/bin/env python3
"""Generate calm literary Japanese narration audio for a storyboard."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import wave
from pathlib import Path

from dotenv import load_dotenv


async def _generate_edge_tts(text: str, out_path: Path, voice: str, rate: str) -> None:
    import edge_tts

    proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy") or os.getenv("HTTP_PROXY") or os.getenv("http_proxy")
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, proxy=proxy)
    await communicate.save(str(out_path))


def _generate_gemini_tts(text: str, out_path: Path, voice_name: str = "Charon") -> None:
    from google import genai
    from google.genai import types

    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY for Gemini TTS")

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=f"Read this Japanese literary monologue calmly, deeply, and reflectively:\n{text}",
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                )
            ),
        ),
    )

    pcm_bytes = response.candidates[0].content.parts[0].inline_data.data
    wav_path = out_path.with_suffix(".wav")
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm_bytes)


def generate_narration(
    storyboard_path: Path,
    engine: str = "auto",
    voice: str = "ja-JP-KeitaNeural",
    rate: str = "-10%",
) -> Path:
    """Generate narration audio file and return its path."""
    load_dotenv()
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    slug = storyboard["slug"]
    text = storyboard.get("narration_text") or "".join(storyboard["japanese_columns"])
    out_dir = Path("output") / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    resolved_engine = engine
    if engine == "auto":
        has_key = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
        resolved_engine = "gemini" if has_key else "edge"

    if resolved_engine == "gemini":
        out_path = out_dir / "narration.wav"
        _generate_gemini_tts(text, out_path)
        print(f"[saved] {out_path} (Gemini TTS)")
        return out_path

    out_path = out_dir / "narration.mp3"
    asyncio.run(_generate_edge_tts(text, out_path, voice=voice, rate=rate))
    print(f"[saved] {out_path} (edge-tts: {voice}, rate={rate})")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate literary narration audio")
    parser.add_argument("--storyboard", type=Path, required=True, help="Path to storyboard.json")
    parser.add_argument("--engine", choices=["auto", "edge", "gemini"], default="auto")
    parser.add_argument("--voice", default="ja-JP-KeitaNeural")
    parser.add_argument("--rate", default="-10%")
    args = parser.parse_args()
    generate_narration(args.storyboard, engine=args.engine, voice=args.voice, rate=args.rate)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Create a Hindi male narration MP3 from a story Markdown file using Edge TTS."""
from __future__ import annotations
import argparse, asyncio, re
from pathlib import Path
import edge_tts

VOICE = "hi-IN-MadhurNeural"

def extract_narration(markdown: str) -> str:
    match = re.search(r"^## Narration\s*\n(.*?)(?=^## |\Z)", markdown, re.M | re.S)
    if not match:
        raise ValueError("Could not find a ## Narration section in the story.")
    text = re.sub(r"\s+", " ", match.group(1)).strip()
    if len(text) < 40:
        raise ValueError("Narration is too short.")
    return text

async def main_async(args):
    story = Path(args.story).read_text(encoding="utf-8")
    narration = extract_narration(story)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(narration, VOICE, rate="-5%", pitch="-2Hz")
    await communicate.save(str(output))
    print(f"Saved Hindi male narration: {output} ({len(narration)} characters)")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--story", required=True)
    parser.add_argument("--output", default="audio/narration.mp3")
    args = parser.parse_args()
    asyncio.run(main_async(args))

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate vertical scene images from a Markdown horror story.

Uses Pollinations' classic free image endpoint. The documented public endpoint
is limited to one image per 45 seconds per IP, so requests are spaced out.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

import requests

IMAGE_URL = "https://image.pollinations.ai/prompt/"
WAIT_SECONDS = 46
STYLE = (
    "Vertical 9:16 cinematic horror still, photorealistic, atmospheric fog, "
    "dramatic practical lighting, teal-and-muted-orange color grade, "
    "high detail, coherent film still, no words, no captions, no logos. "
)
CHARACTERS = (
    "Keep character continuity: Rahul is a young Indian man in his early 20s "
    "with short black hair and a dark casual jacket. Shyam is a pale, "
    "expressionless Indian male driver in a simple light-colored shirt. "
)


def extract_scenes(markdown: str) -> list[tuple[str, str]]:
    blocks = re.split(r"(?=^### Scene \d+\s*$)", markdown, flags=re.MULTILINE)
    scenes: list[tuple[str, str]] = []
    for block in blocks:
        if not re.match(r"^### Scene \d+\s*$", block.strip(), flags=re.MULTILINE):
            continue
        number_match = re.search(r"^### Scene (\d+)", block, flags=re.MULTILINE)
        prompt_match = re.search(r"^\*\*Image prompt:\*\*\s*(.+)$", block, flags=re.MULTILINE)
        if number_match and prompt_match:
            scenes.append((number_match.group(1), prompt_match.group(1).strip()))
    return scenes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--story", required=True, help="Markdown story path")
    parser.add_argument("--output-dir", default="images/generated")
    args = parser.parse_args()

    story_path = Path(args.story)
    if not story_path.is_file():
        print(f"ERROR: Story file not found: {story_path}", file=sys.stderr)
        return 1

    scenes = extract_scenes(story_path.read_text(encoding="utf-8"))
    if not scenes:
        print("ERROR: No numbered scenes with Image prompt fields were found.", file=sys.stderr)
        return 1

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    session = requests.Session()

    for index, (number, scene_prompt) in enumerate(scenes):
        if index:
            print(f"Waiting {WAIT_SECONDS}s to respect the public endpoint limit...")
            time.sleep(WAIT_SECONDS)

        # Scene 2's app lettering is added later as a subtitle/graphic overlay;
        # image models are unreliable at rendering exact small text.
        if number == "2":
            scene_prompt = (
                "Close-up of a modern smartphone showing a generic ride-booking "
                "interface with abstract unreadable interface shapes, no legible "
                "letters or numbers, reflected faintly on Rahul's nervous face, "
                "neon reflections on glass, cinematic suspense."
            )

        prompt = STYLE + CHARACTERS + scene_prompt
        url = IMAGE_URL + quote(prompt, safe="")
        params = {"width": 432, "height": 768}

        try:
            response = session.get(url, params=params, timeout=(30, 240))
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "")
            if not content_type.startswith("image/"):
                raise RuntimeError(
                    f"Image service returned {content_type or 'unknown content'}, not an image."
                )
            destination = output_dir / f"scene-{int(number):02d}.jpg"
            destination.write_bytes(response.content)
            print(f"Saved scene {number}: {destination} ({len(response.content)} bytes)")
        except (requests.RequestException, RuntimeError) as exc:
            print(f"ERROR generating scene {number}: {exc}", file=sys.stderr)
            return 1

    print(f"Generated {len(scenes)} scene images in {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

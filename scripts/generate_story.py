#!/usr/bin/env python3
"""Generate one original Hindi horror Short script using Vaaya's free LLM API."""

from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import requests

API_URL = "https://vaaya.ai/api/llm/v1/chat/completions"
MODEL = "vaaya/free"

PROMPT = """Write one original Hindi horror story for a YouTube Short.

Requirements:
- Language: natural, conversational Hindi (Devanagari), suitable for a general audience.
- Length: narration for about 50-60 seconds (roughly 110-140 Hindi words).
- Tone: eerie, suspenseful, cinematic; build tension and end with a memorable twist.
- Keep it fictional and non-graphic. No gore, explicit violence, or real-world harmful instructions.
- Do not copy or imitate a known film, story, creator, or copyrighted character.
- Make the plot self-contained and easy to understand when heard once.
- Include 6 numbered visual scenes. Each visual prompt must be in English and describe a cinematic still image in a consistent visual style. Do not include text inside the image.
- Include one short Hindi subtitle line for each scene.

Return exactly this Markdown structure:

# [Short Hindi title]

## Narration
[Complete Hindi narration as one coherent story]

## Scenes
### Scene 1
**Hindi subtitle:** ...
**Image prompt:** ...

[Repeat through Scene 6]

Do not add an introduction, analysis, or notes outside this structure.
"""


def safe_filename(value: str) -> str:
    value = re.sub(r"[^\w\-]+", "-", value.strip(), flags=re.UNICODE)
    return value.strip("-_")[:60] or "hindi-horror-story"


def generate_story(api_key: str) -> str:
    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a careful Hindi short-form fiction writer. Follow the requested format exactly.",
                },
                {"role": "user", "content": PROMPT},
            ],
            "temperature": 0.85,
            "max_tokens": 1800,
        },
        timeout=90,
    )

    if response.status_code == 429:
        raise RuntimeError(
            "Vaaya rate/daily limit reached (HTTP 429). Try again later; daily usage resets according to Vaaya's policy."
        )
    if response.status_code in (401, 403):
        raise RuntimeError(
            "Vaaya rejected the API key (HTTP authentication error). Check the VAAYA_API_KEY repository secret."
        )
    if not response.ok:
        raise RuntimeError(
            f"Vaaya API returned HTTP {response.status_code}: {response.text[:500]}"
        )

    data = response.json()
    try:
        story = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("The API response did not contain a chat completion.") from exc

    if len(story) < 300 or "## Narration" not in story or "## Scenes" not in story:
        raise RuntimeError(
            "The model response did not match the expected story format. Run it again or adjust the prompt."
        )
    return story


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        default="stories/generated",
        help="Folder where the Markdown story will be saved.",
    )
    args = parser.parse_args()

    api_key = os.environ.get("VAAYA_API_KEY")
    if not api_key:
        print("ERROR: VAAYA_API_KEY environment variable is not set.", file=sys.stderr)
        return 1

    try:
        story = generate_story(api_key)
        title_match = re.search(r"^#\s+(.+)$", story, flags=re.MULTILINE)
        title = title_match.group(1) if title_match else "hindi-horror-story"
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        filename = f"{timestamp}-{safe_filename(title)}.md"

        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / filename
        output_path.write_text(story + "\n", encoding="utf-8")

        print(f"Story generated successfully: {output_path}")
        print(f"Characters: {len(story)}")
        return 0
    except (requests.RequestException, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

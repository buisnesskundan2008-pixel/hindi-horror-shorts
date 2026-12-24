#!/usr/bin/env python3
"""Render scene stills + Hindi narration + subtitles into a vertical MP4 using FFmpeg."""
from __future__ import annotations
import argparse, json, re, subprocess, sys
from pathlib import Path

def run(command):
    subprocess.run(command, check=True)

def scenes_from(markdown):
    blocks = re.split(r"(?=^### Scene \\d+\\s*$)", markdown, flags=re.M)
    scenes = []
    for block in blocks:
        n = re.search(r"^### Scene (\\d+)", block, re.M)
        s = re.search(r"^\\*\\*Hindi subtitle:\\*\\*\\s*(.+)$", block, re.M)
        if n and s:
            scenes.append((int(n.group(1)), s.group(1).strip()))
    return scenes

def duration_of(audio):
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio)
    ], text=True)
    return float(result.strip())

def timestamp(seconds):
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--story", required=True)
    p.add_argument("--audio", default="audio/narration.mp3")
    p.add_argument("--images", default="images/generated")
    p.add_argument("--output", default="output/hindi-horror-short.mp4")
    args = p.parse_args()
    story = Path(args.story).read_text(encoding="utf-8")
    scenes = scenes_from(story)
    if not scenes:
        raise SystemExit("No scene subtitles found in story.")
    audio = Path(args.audio)
    if not audio.is_file():
        raise SystemExit(f"Audio not found: {audio}")
    image_dir = Path(args.images)
    missing = [image_dir / f"scene-{n:02}.jpg" for n, _ in scenes if not (image_dir / f"scene-{n:02}.jpg").is_file()]
    if missing:
        raise SystemExit("Missing scene images: " + ", ".join(map(str, missing)))

    total = duration_of(audio)
    segment_duration = total / len(scenes)
    work = Path("build")
    work.mkdir(exist_ok=True)
    concat_file = work / "segments.txt"
    lines = []
    for index, (number, subtitle) in enumerate(scenes):
        image = image_dir / f"scene-{number:02}.jpg"
        segment = work / f"segment-{index:02}.mp4"
        frames = max(1, round(segment_duration * 24))
        vf = ("scale=1080:1920:force_original_aspect_ratio=increase,"
              "crop=1080:1920,zoompan=z='min(zoom+0.0007,1.08)':d=1:"
              "s=1080x1920:fps=24,setsar=1")
        run(["ffmpeg", "-y", "-loop", "1", "-i", str(image), "-t", f"{segment_duration:.3f}",
             "-vf", vf, "-r", "24", "-frames:v", str(frames), "-an",
             "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(segment)])
        lines.append(f"file '{segment.resolve()}'")
    concat_file.write_text("\\n".join(lines) + "\\n", encoding="utf-8")

    srt = work / "subtitles.srt"
    entries = []
    for i, (_, subtitle) in enumerate(scenes):
        start = i * segment_duration
        end = min(total, (i + 1) * segment_duration)
        entries.append(f"{i+1}\\n{timestamp(start)} --> {timestamp(end)}\\n{subtitle}\\n")
    srt.write_text("\\n".join(entries), encoding="utf-8")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Noto Devanagari is installed by the workflow so Hindi glyphs render correctly.
    subtitle_filter = "subtitles=build/subtitles.srt:force_style='FontName=Noto Sans Devanagari,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=115'"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
         "-i", str(audio), "-vf", subtitle_filter, "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "aac",
         "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(output)])
    print(f"Rendered video: {output} ({total:.1f}s, 1080x1920)")

if __name__ == "__main__":
    main()

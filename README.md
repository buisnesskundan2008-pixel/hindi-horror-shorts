# Hindi Horror Shorts

A cloud-based pipeline for creating Hindi horror YouTube Shorts with:
- Original Hindi horror stories
- Cinematic AI-generated still images
- Hindi male narration
- Hindi subtitles
- Vertical 9:16 video rendering
- Optional scheduled YouTube publishing

## Project status

Starter structure only. Generation and publishing are not configured yet.

## Planned workflow

1. Generate an original short Hindi horror script.
2. Create scene-by-scene image prompts and images.
3. Generate Hindi narration.
4. Render images, motion effects, narration, and subtitles into a vertical video.
5. Review the finished video.
6. Upload to YouTube after YouTube API setup and explicit publishing configuration.

## Safety and secrets

Never commit API keys, passwords, OAuth tokens, or YouTube credentials. Store required credentials as GitHub Actions repository secrets when setup reaches that stage.

## Local development

Python dependencies will be listed in `requirements.txt`. The cloud workflow will be added after the individual pipeline steps are tested.

# YouTube Converter

A simple Windows desktop app that downloads YouTube videos and converts them to
**MP4**, **MP3**, **WAV**, or **FLAC**. Built with Python +
[CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) for a Discord
dark-theme look, powered by [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) and
`ffmpeg`.

## Features

- Paste a YouTube URL and download with one click
- Output formats: MP4 (video), MP3 / WAV / FLAC (audio)
- Quality selection for MP4: Best / 1080p / 720p / 480p
- Choose any output folder (defaults to your Downloads)
- Live progress bar and status, running in a background thread so the UI stays responsive

## Requirements

- **Python 3.9+** (tested on 3.14) with Tkinter (included in the standard python.org Windows installer)
- **ffmpeg** on your `PATH` (required for merging video and all audio conversions)
  - Check with: `ffmpeg -version`
  - If missing, install from <https://ffmpeg.org/download.html> or via `winget install Gyan.FFmpeg`

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

1. Paste a YouTube URL.
2. Pick a format (and quality for MP4).
3. Choose where to save it.
4. Click **Download & Convert**.

## Building the installer

Produce a self-contained Windows installer (`YouTubeConverter-Setup.exe`) that
bundles Python, all dependencies, **and** ffmpeg — end users install nothing else.

```powershell
.\build.ps1
```

The script bundles the app with [PyInstaller](https://pyinstaller.org/) and
compiles it into an installer with [Inno Setup](https://jrsoftware.org/isinfo.php),
installing either tool via `pip` / `winget` if it is missing. It requires
`ffmpeg` and `ffprobe` on your `PATH` at build time (they get copied into the
bundle). The finished installer lands in `dist\YouTubeConverter-Setup.exe`.

To regenerate the app icon: `python scripts/make_icon.py` (needs Pillow).

## Project structure

```
main.py                  Entry point (launches the GUI)
converter/
  app.py                 CustomTkinter UI (Discord dark theme)
  theme.py               Discord color palette + sizing constants
  downloader.py          yt-dlp + ffmpeg engine (finds bundled ffmpeg when frozen)
assets/app.ico           App icon
scripts/make_icon.py     Regenerates assets/app.ico
youtube_converter.spec   PyInstaller build config
installer/setup.iss      Inno Setup installer script
build.ps1                One-command installer build
requirements.txt         Python dependencies
```

## Notes

- Only download content you have the rights to. This tool is intended for personal use.
- If downloads start failing after YouTube changes, update the engine: `pip install -U yt-dlp`.

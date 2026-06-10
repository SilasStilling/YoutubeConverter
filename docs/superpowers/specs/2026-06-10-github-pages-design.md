# GitHub Pages landing site — YouTube Converter

**Date:** 2026-06-10
**Status:** Approved (design), implementing

## Goal

A single-page marketing/landing site for the app, served from GitHub Pages,
styled to match the app's Discord dark + purple theme. Mirrors the structure
and quality of the author's existing Glizzyizer site.

## Decisions (made during brainstorming)

1. **Hosting:** GitHub Pages from the `/docs` folder on `main` (classic/legacy
   Pages), same as the Glizzyizer repo. URL:
   `https://silasstilling.github.io/YoutubeConverter/`.
2. **Download button:** points at a **GitHub Release**. A `v1.0.0` release is
   created with `YouTubeConverter-Setup.exe` attached; the button links to
   `releases/latest`.
3. **Theme:** Discord dark + purple `#a855f7`, matching `converter/theme.py`.
   Layout/CSS conventions follow the Glizzyizer site (sticky blur nav, hero with
   radial-gradient glow, card grid, ordered steps, footer).

## File layout (mirrors Glizzyizer)

```
docs/
  .nojekyll          disables Jekyll processing
  index.html         the page
  style.css          Discord-purple theme + layout
  assets/
    logo.png         purple play icon (brand + favicon)
    screenshot.png   the app window (purple theme)
```

Note: `docs/superpowers/specs/` already lives under `docs/`. With Pages serving
`/docs`, those markdown files are reachable but unlinked — harmless.

## Page sections

- **Nav** (sticky, blurred): logo + "YouTube Converter"; links Features /
  Install / Build / GitHub.
- **Hero**: tag ("Windows · MP4 · MP3 · WAV · FLAC"), headline with purple
  highlight, lede, CTA row (primary **Download for Windows** →
  `releases/latest`, ghost **See features**), app screenshot as hero art.
- **Features** (card grid): paste-and-convert; MP4/MP3/WAV/FLAC; quality picker
  (Best/1080p/720p/480p); bundled ffmpeg (no setup); Discord-style dark UI; live
  progress.
- **Install** (steps): download the installer from Releases → run it → launch
  from the Start menu → paste a URL and convert.
- **Build from source**: `pip install -r requirements.txt`, `python main.py`,
  and `.\build.ps1` for the installer.
- **Footer**: made by SilasStilling; powered by yt-dlp + ffmpeg.

## Assets generation

- `logo.png`: rendered from the same purple-play artwork as `assets/app.ico`
  (256×256 PNG, transparent).
- `screenshot.png`: the captured purple-theme app window.

## Deployment steps (outward-facing, user-authorized)

1. Commit `docs/` to `main`; `git push origin main`.
2. `gh release create v1.0.0` with `dist/YouTubeConverter-Setup.exe` uploaded.
3. Enable Pages via `gh api` (source: branch `main`, path `/docs`).
4. Verify the site builds and the download link resolves to the asset.

## Out of scope

- Custom domain (uses the default github.io URL).
- Multi-page docs, blog, analytics.
- CI to auto-publish releases (the release is created manually here).
- macOS/Linux download (Windows installer only).

## Testing / verification

- Open `docs/index.html` locally and confirm layout, theme, and that nav/anchors
  work; screenshot it.
- After deploy: confirm `https://silasstilling.github.io/YoutubeConverter/`
  serves the page and the Download button reaches the release asset.

# Windows installer — YouTube Converter

**Date:** 2026-06-10
**Status:** Approved (design), implementing

## Goal

Ship the app as a self-contained Windows installer (`YouTubeConverter-Setup.exe`)
that an end user can run with no Python, no pip, and no ffmpeg already on their
machine. After install, the app appears in the Start menu and "just works".

## Decisions (made during brainstorming)

1. **Deliverable: Inno Setup installer.** A real installer `.exe` — installs to
   Program Files, creates Start-menu + optional desktop shortcuts, registers a
   proper uninstaller. (Portable single-exe was the rejected alternative.)
2. **ffmpeg: bundled.** `ffmpeg.exe` and `ffprobe.exe` ship inside the package
   so conversion works out of the box. (Requiring the user to install ffmpeg
   was rejected for worse UX.)
3. **App icon: included.** A simple purple icon (`assets/app.ico`), generated
   once and committed so it is not a build-time dependency.

## Build pipeline (two stages)

```
main.py + converter/  ──PyInstaller──▶  dist/YouTube Converter/  ──Inno Setup──▶  YouTubeConverter-Setup.exe
                                         (+ ffmpeg.exe, ffprobe.exe)
```

1. **PyInstaller** (`youtube_converter.spec`): builds a **onedir**, **windowed**
   (no console) bundle named `YouTube Converter`. Entry point `main.py`.
   - `--collect-all customtkinter` (it ships theme JSON + assets that must be
     collected, or the app crashes at startup when frozen).
   - yt-dlp is pure Python and bundles cleanly; PyInstaller's standard hooks
     cover it.
   - Icon: `assets/app.ico`.
   - ffmpeg/ffprobe are added to the bundle root via the spec's `datas` so they
     land next to the app `.exe`.

2. **Inno Setup** (`installer/setup.iss`, compiled with `iscc`): packages the
   PyInstaller output folder into one installer. Installs to
   `{autopf}\YouTube Converter`, Start-menu shortcut, optional desktop shortcut
   (task checkbox), uninstaller, app icon. Output: `dist/YouTubeConverter-Setup.exe`.

3. **`build.ps1`** orchestrates both: verifies/installs PyInstaller (pip) and
   Inno Setup (winget), locates ffmpeg, runs PyInstaller, then `iscc`.

## ffmpeg sourcing & runtime discovery

**At build time:** `build.ps1` downloads a slim **"essentials"** ffmpeg build
(gyan.dev) once and extracts `ffmpeg.exe` + `ffprobe.exe` into
`build_tools/ffmpeg/` (cached for later builds, gitignored). The PyInstaller
spec bundles those staged binaries. A slim build is used deliberately so the
installer stays ~50–80 MB instead of ~250 MB from a full static build.

**At runtime:** the app must use the *bundled* ffmpeg, not rely on the end
user's PATH. Change in `converter/downloader.py`:

- New helper `ffmpeg_dir()` → returns the directory containing a usable ffmpeg:
  - If running frozen (`sys.frozen`), the directory of `sys.executable` if it
    contains `ffmpeg.exe`.
  - Else `None` (fall back to PATH — unchanged dev experience).
- `ffmpeg_available()` returns True if the bundled ffmpeg exists **or**
  `shutil.which("ffmpeg")` finds one (current behavior preserved).
- `_build_options()` sets `options["ffmpeg_location"] = <dir>` when a bundled
  ffmpeg dir is found, so yt-dlp uses it explicitly.

This is the only production-code change; it is isolated to `downloader.py` and
keeps the script-run (developer) path identical to today.

## New / changed files

| File | Purpose |
|------|---------|
| `youtube_converter.spec` | PyInstaller build config (new) |
| `installer/setup.iss` | Inno Setup script (new) |
| `build.ps1` | One-command build orchestration (new) |
| `assets/app.ico` | App icon, committed (new) |
| `converter/downloader.py` | Bundled-ffmpeg discovery (changed) |
| `.gitignore` | Ignore PyInstaller `build/` and `dist/` output (changed) |
| `README.md` | "Building the installer" section (changed) |

## Testing / verification

- **Unit (TDD):** the ffmpeg-discovery logic is a small pure function — test
  that, given a directory containing/​not containing `ffmpeg.exe`, it returns the
  right path or `None`. `downloader.py`'s other logic is unchanged.
- **Build smoke test:** run `build.ps1`, confirm `dist/YouTube Converter/YouTube
  Converter.exe` launches, the window renders, and the ffmpeg warning is **gone**
  (bundled ffmpeg detected). Confirm `YouTubeConverter-Setup.exe` is produced.
- Optionally run the installer and launch the installed app from the Start menu.

## Out of scope

- Code signing / Authenticode (installs will show the usual SmartScreen prompt).
- Auto-update mechanism.
- 32-bit build (64-bit only, matching the dev machine).
- Packaging for the Microsoft Store / MSIX.

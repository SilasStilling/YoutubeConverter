"""Core download/convert engine wrapping yt-dlp + ffmpeg."""

from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass, field
from typing import Callable, Optional

import yt_dlp


# Audio-only formats are extracted with ffmpeg; MP4 is a merged video format.
AUDIO_FORMATS = {"mp3", "wav", "flac"}
VIDEO_FORMATS = {"mp4"}
SUPPORTED_FORMATS = sorted(AUDIO_FORMATS | VIDEO_FORMATS)

# Quality choices apply to video only. "best" lets yt-dlp pick the highest.
QUALITY_CHOICES = ["Best", "1080p", "720p", "480p"]

# Preferred audio bitrate (kbps) for lossy formats. Lossless formats ignore it.
_MP3_BITRATE = "192"


class DownloadError(Exception):
    """Raised when a download or conversion fails."""


@dataclass
class ProgressUpdate:
    """A single progress event passed back to the UI."""

    status: str  # "downloading" | "converting" | "finished" | "error"
    percent: float = 0.0
    message: str = ""
    filename: str = ""


# Callback signature the UI provides to receive progress events.
ProgressCallback = Callable[[ProgressUpdate], None]


def _ffmpeg_dir_in(base: str) -> Optional[str]:
    """Return `base` if it contains an ffmpeg executable, else None."""
    for name in ("ffmpeg.exe", "ffmpeg"):
        if os.path.exists(os.path.join(base, name)):
            return base
    return None


def ffmpeg_dir() -> Optional[str]:
    """Directory of the bundled ffmpeg when running frozen, else None.

    In a PyInstaller build, ffmpeg.exe/ffprobe.exe are bundled and end up
    either in the PyInstaller data dir (``sys._MEIPASS``, the ``_internal``
    folder for a onedir build) or next to the app executable. We check both.
    When running as a normal script we return None and fall back to whatever
    ffmpeg is on PATH (unchanged developer experience).
    """
    if not getattr(sys, "frozen", False):
        return None

    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(meipass)
    candidates.append(os.path.dirname(sys.executable))

    for base in candidates:
        found = _ffmpeg_dir_in(base)
        if found:
            return found
    return None


def ffmpeg_available() -> bool:
    """Return True if a bundled ffmpeg exists or one is found on PATH."""
    return ffmpeg_dir() is not None or shutil.which("ffmpeg") is not None


def default_output_dir() -> str:
    """Best-effort path to the user's Downloads folder."""
    downloads = os.path.join(os.path.expanduser("~"), "Downloads")
    if os.path.isdir(downloads):
        return downloads
    return os.path.expanduser("~")


@dataclass
class Downloader:
    """Builds yt-dlp options for a chosen format and runs the download."""

    progress_callback: Optional[ProgressCallback] = None
    _last_filepath: str = field(default="", init=False)

    def _build_options(self, output_dir: str, fmt: str, quality: str) -> dict:
        fmt = fmt.lower()
        outtmpl = os.path.join(output_dir, "%(title)s.%(ext)s")

        options: dict = {
            "outtmpl": outtmpl,
            "noplaylist": True,
            "progress_hooks": [self._on_progress],
            "postprocessor_hooks": [self._on_postprocess],
            "quiet": True,
            "no_warnings": True,
            "restrictfilenames": False,
            "windowsfilenames": True,
        }

        # When frozen, point yt-dlp at the ffmpeg we ship next to the exe
        # instead of relying on the end user's PATH.
        location = ffmpeg_dir()
        if location:
            options["ffmpeg_location"] = location

        if fmt in AUDIO_FORMATS:
            options["format"] = "bestaudio/best"
            postprocessor = {
                "key": "FFmpegExtractAudio",
                "preferredcodec": fmt,
            }
            if fmt == "mp3":
                postprocessor["preferredquality"] = _MP3_BITRATE
            options["postprocessors"] = [postprocessor]
        elif fmt == "mp4":
            options["format"] = self._video_format_selector(quality)
            options["merge_output_format"] = "mp4"
            # Ensure the final container is mp4 even when source is webm.
            options["postprocessors"] = [
                {"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}
            ]
        else:
            raise DownloadError(f"Unsupported format: {fmt}")

        return options

    @staticmethod
    def _video_format_selector(quality: str) -> str:
        quality = (quality or "Best").lower()
        if quality == "best":
            return "bestvideo*+bestaudio/best"
        height = quality.rstrip("p")
        # Prefer mp4/m4a streams up to the requested height, then fall back.
        return (
            f"bestvideo[height<={height}]+bestaudio/"
            f"best[height<={height}]/best"
        )

    def _emit(self, update: ProgressUpdate) -> None:
        if self.progress_callback is not None:
            self.progress_callback(update)

    def _on_progress(self, data: dict) -> None:
        status = data.get("status")
        if status == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate")
            downloaded = data.get("downloaded_bytes", 0)
            percent = (downloaded / total * 100) if total else 0.0
            self._emit(
                ProgressUpdate(
                    status="downloading",
                    percent=percent,
                    message=f"Downloading... {percent:.1f}%",
                )
            )
        elif status == "finished":
            self._last_filepath = data.get("filename", self._last_filepath)
            self._emit(
                ProgressUpdate(
                    status="converting",
                    percent=100.0,
                    message="Converting / processing...",
                )
            )

    def _on_postprocess(self, data: dict) -> None:
        info = data.get("info_dict") or {}
        filepath = info.get("filepath")
        if filepath:
            self._last_filepath = filepath

    def download(self, url: str, output_dir: str, fmt: str, quality: str = "Best") -> str:
        """Download and convert `url`. Returns the final output file path."""
        url = (url or "").strip()
        if not url:
            raise DownloadError("Please enter a YouTube URL.")
        if not os.path.isdir(output_dir):
            raise DownloadError(f"Output folder does not exist:\n{output_dir}")
        if not ffmpeg_available():
            raise DownloadError(
                "ffmpeg was not found on your PATH. It is required for "
                "conversion. Install it and try again."
            )

        options = self._build_options(output_dir, fmt, quality)
        self._last_filepath = ""

        try:
            with yt_dlp.YoutubeDL(options) as ydl:
                info = ydl.extract_info(url, download=True)
        except yt_dlp.utils.DownloadError as exc:
            raise DownloadError(str(exc)) from exc
        except Exception as exc:  # noqa: BLE001 - surface any engine error to UI
            raise DownloadError(f"Unexpected error: {exc}") from exc

        final_path = self._resolve_final_path(info, output_dir, fmt)
        self._emit(
            ProgressUpdate(
                status="finished",
                percent=100.0,
                message="Done",
                filename=final_path,
            )
        )
        return final_path

    def _resolve_final_path(self, info: dict, output_dir: str, fmt: str) -> str:
        """Determine the saved file path after postprocessing."""
        fmt = fmt.lower()

        # Prefer the path captured by the postprocessor hook.
        if self._last_filepath:
            candidate = self._swap_extension(self._last_filepath, fmt)
            if os.path.exists(candidate):
                return candidate
            if os.path.exists(self._last_filepath):
                return self._last_filepath

        # Fall back to building the path from the info dict title.
        title = (info or {}).get("title", "")
        if title:
            guess = os.path.join(output_dir, f"{title}.{fmt}")
            if os.path.exists(guess):
                return guess

        return self._last_filepath or output_dir

    @staticmethod
    def _swap_extension(path: str, ext: str) -> str:
        root, _ = os.path.splitext(path)
        return f"{root}.{ext}"

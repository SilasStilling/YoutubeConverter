"""Tkinter UI for the YouTube converter."""

from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .downloader import (
    AUDIO_FORMATS,
    QUALITY_CHOICES,
    SUPPORTED_FORMATS,
    DownloadError,
    Downloader,
    ProgressUpdate,
    default_output_dir,
    ffmpeg_available,
)


class ConverterApp:
    """Main application window."""

    POLL_MS = 100

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("YouTube Converter")
        self.root.geometry("560x320")
        self.root.minsize(520, 320)

        self._events: "queue.Queue[ProgressUpdate]" = queue.Queue()
        self._worker: threading.Thread | None = None

        self.url_var = tk.StringVar()
        self.format_var = tk.StringVar(value="mp4")
        self.quality_var = tk.StringVar(value=QUALITY_CHOICES[0])
        self.output_var = tk.StringVar(value=default_output_dir())
        self.status_var = tk.StringVar(value="Ready")

        self._build_ui()
        self._toggle_quality_state()
        self._check_ffmpeg()

    # ---- UI construction -------------------------------------------------

    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 6}
        container = ttk.Frame(self.root, padding=14)
        container.pack(fill="both", expand=True)
        container.columnconfigure(1, weight=1)

        ttk.Label(container, text="YouTube URL:").grid(row=0, column=0, sticky="w", **pad)
        url_entry = ttk.Entry(container, textvariable=self.url_var)
        url_entry.grid(row=0, column=1, columnspan=2, sticky="ew", **pad)
        url_entry.focus()

        ttk.Label(container, text="Format:").grid(row=1, column=0, sticky="w", **pad)
        format_box = ttk.Combobox(
            container,
            textvariable=self.format_var,
            values=SUPPORTED_FORMATS,
            state="readonly",
            width=12,
        )
        format_box.grid(row=1, column=1, sticky="w", **pad)
        format_box.bind("<<ComboboxSelected>>", lambda _e: self._toggle_quality_state())

        ttk.Label(container, text="Quality:").grid(row=2, column=0, sticky="w", **pad)
        self.quality_box = ttk.Combobox(
            container,
            textvariable=self.quality_var,
            values=QUALITY_CHOICES,
            state="readonly",
            width=12,
        )
        self.quality_box.grid(row=2, column=1, sticky="w", **pad)

        ttk.Label(container, text="Save to:").grid(row=3, column=0, sticky="w", **pad)
        output_entry = ttk.Entry(container, textvariable=self.output_var)
        output_entry.grid(row=3, column=1, sticky="ew", **pad)
        ttk.Button(container, text="Browse...", command=self._browse_folder).grid(
            row=3, column=2, sticky="e", **pad
        )

        self.download_btn = ttk.Button(
            container, text="Download & Convert", command=self._start_download
        )
        self.download_btn.grid(row=4, column=0, columnspan=3, pady=(14, 6))

        self.progress = ttk.Progressbar(container, mode="determinate", maximum=100)
        self.progress.grid(row=5, column=0, columnspan=3, sticky="ew", **pad)

        ttk.Label(container, textvariable=self.status_var, foreground="#555").grid(
            row=6, column=0, columnspan=3, sticky="w", **pad
        )

    # ---- Helpers ---------------------------------------------------------

    def _toggle_quality_state(self) -> None:
        is_audio = self.format_var.get().lower() in AUDIO_FORMATS
        self.quality_box.configure(state="disabled" if is_audio else "readonly")

    def _check_ffmpeg(self) -> None:
        if not ffmpeg_available():
            self.status_var.set("Warning: ffmpeg not found on PATH - conversion will fail.")

    def _browse_folder(self) -> None:
        initial = self.output_var.get() if os.path.isdir(self.output_var.get()) else None
        folder = filedialog.askdirectory(initialdir=initial)
        if folder:
            self.output_var.set(folder)

    # ---- Download workflow ----------------------------------------------

    def _start_download(self) -> None:
        if self._worker and self._worker.is_alive():
            return

        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("Missing URL", "Please paste a YouTube URL first.")
            return

        self.download_btn.configure(state="disabled")
        self.progress.configure(value=0)
        self.status_var.set("Starting...")

        fmt = self.format_var.get()
        quality = self.quality_var.get()
        output_dir = self.output_var.get()

        self._worker = threading.Thread(
            target=self._run_download,
            args=(url, output_dir, fmt, quality),
            daemon=True,
        )
        self._worker.start()
        self.root.after(self.POLL_MS, self._poll_events)

    def _run_download(self, url: str, output_dir: str, fmt: str, quality: str) -> None:
        downloader = Downloader(progress_callback=self._events.put)
        try:
            path = downloader.download(url, output_dir, fmt, quality)
            self._events.put(
                ProgressUpdate(status="finished", percent=100.0, message="Done", filename=path)
            )
        except DownloadError as exc:
            self._events.put(ProgressUpdate(status="error", message=str(exc)))
        except Exception as exc:  # noqa: BLE001 - report anything else to the UI
            self._events.put(ProgressUpdate(status="error", message=str(exc)))

    def _poll_events(self) -> None:
        finished = False
        try:
            while True:
                update = self._events.get_nowait()
                finished = self._apply_update(update) or finished
        except queue.Empty:
            pass

        if self._worker and self._worker.is_alive() and not finished:
            self.root.after(self.POLL_MS, self._poll_events)
        elif finished:
            self.download_btn.configure(state="normal")

    def _apply_update(self, update: ProgressUpdate) -> bool:
        """Apply a progress event. Returns True when the workflow is done."""
        if update.status == "downloading":
            self.progress.configure(value=update.percent)
            self.status_var.set(update.message)
            return False
        if update.status == "converting":
            self.progress.configure(value=100)
            self.status_var.set(update.message)
            return False
        if update.status == "finished":
            self.progress.configure(value=100)
            self.status_var.set(f"Saved to: {update.filename}")
            messagebox.showinfo("Done", f"Saved to:\n{update.filename}")
            return True
        if update.status == "error":
            self.progress.configure(value=0)
            self.status_var.set("Error")
            messagebox.showerror("Download failed", update.message)
            return True
        return False


def run() -> None:
    root = tk.Tk()
    ConverterApp(root)
    root.mainloop()

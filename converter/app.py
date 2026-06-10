"""CustomTkinter UI for the YouTube converter (Discord dark theme)."""

from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import theme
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

    def __init__(self, root: ctk.CTk) -> None:
        self.root = root
        self.root.title("YouTube Converter")
        self.root.geometry("500x560")
        self.root.minsize(480, 560)
        self.root.configure(fg_color=theme.WINDOW_BG)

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

    def _label(self, master: ctk.CTkBaseClass, text: str) -> ctk.CTkLabel:
        """An uppercase muted field label, Discord-style."""
        return ctk.CTkLabel(
            master,
            text=text.upper(),
            font=theme.LABEL_FONT,
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )

    def _entry(self, master: ctk.CTkBaseClass, var: tk.StringVar, placeholder: str = "") -> ctk.CTkEntry:
        return ctk.CTkEntry(
            master,
            textvariable=var,
            placeholder_text=placeholder,
            height=theme.FIELD_HEIGHT,
            corner_radius=theme.CORNER_RADIUS,
            fg_color=theme.FIELD_BG,
            border_width=0,
            text_color=theme.TEXT_BODY,
            placeholder_text_color=theme.TEXT_PLACEHOLDER,
            font=theme.BODY_FONT,
        )

    def _dropdown(self, master: ctk.CTkBaseClass, var: tk.StringVar, values: list[str], command=None) -> ctk.CTkOptionMenu:
        return ctk.CTkOptionMenu(
            master,
            variable=var,
            values=values,
            command=command,
            height=theme.FIELD_HEIGHT,
            corner_radius=theme.CORNER_RADIUS,
            fg_color=theme.FIELD_BG,
            button_color=theme.FIELD_BG,
            button_hover_color=theme.PRIMARY,
            text_color=theme.TEXT_BODY,
            dropdown_fg_color=theme.TITLEBAR_BG,
            dropdown_hover_color=theme.PRIMARY,
            dropdown_text_color=theme.TEXT_BODY,
            font=theme.BODY_FONT,
        )

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self.root, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=theme.PAD_X, pady=theme.PAD_Y)
        container.columnconfigure(0, weight=1)

        # Header: circular blurple icon + title
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 18))
        icon = ctk.CTkLabel(
            header,
            text="🎬",
            width=36,
            height=36,
            corner_radius=18,
            fg_color=theme.ICON_BG,
            font=(theme.FONT_FAMILY, 16),
        )
        icon.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(
            header,
            text="YouTube Converter",
            font=theme.TITLE_FONT,
            text_color=theme.TEXT_PRIMARY,
        ).pack(side="left")

        # YouTube URL
        self._label(container, "YouTube URL").grid(row=1, column=0, sticky="ew", pady=(0, 6))
        url_entry = self._entry(container, self.url_var, "https://www.youtube.com/watch?v=…")
        url_entry.grid(row=2, column=0, sticky="ew", pady=(0, 16))
        url_entry.focus()

        # Format + Quality side by side
        fq = ctk.CTkFrame(container, fg_color="transparent")
        fq.grid(row=3, column=0, sticky="ew", pady=(0, 16))
        fq.columnconfigure(0, weight=1)
        fq.columnconfigure(1, weight=1)

        fmt_col = ctk.CTkFrame(fq, fg_color="transparent")
        fmt_col.grid(row=0, column=0, sticky="ew", padx=(0, 7))
        fmt_col.columnconfigure(0, weight=1)
        self._label(fmt_col, "Format").grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self._dropdown(
            fmt_col, self.format_var, SUPPORTED_FORMATS,
            command=lambda _choice: self._toggle_quality_state(),
        ).grid(row=1, column=0, sticky="ew")

        q_col = ctk.CTkFrame(fq, fg_color="transparent")
        q_col.grid(row=0, column=1, sticky="ew", padx=(7, 0))
        q_col.columnconfigure(0, weight=1)
        self._label(q_col, "Quality").grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.quality_box = self._dropdown(q_col, self.quality_var, QUALITY_CHOICES)
        self.quality_box.grid(row=1, column=0, sticky="ew")

        # Save to
        self._label(container, "Save to").grid(row=4, column=0, sticky="ew", pady=(0, 6))
        save_row = ctk.CTkFrame(container, fg_color="transparent")
        save_row.grid(row=5, column=0, sticky="ew", pady=(0, 22))
        save_row.columnconfigure(0, weight=1)
        self._entry(save_row, self.output_var).grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkButton(
            save_row,
            text="Browse",
            command=self._browse_folder,
            width=90,
            height=theme.FIELD_HEIGHT,
            corner_radius=theme.CORNER_RADIUS,
            fg_color=theme.SECONDARY,
            hover_color=theme.SECONDARY_HOVER,
            text_color=theme.TEXT_PRIMARY,
            font=theme.BODY_FONT,
        ).grid(row=0, column=1)

        # Download button
        self.download_btn = ctk.CTkButton(
            container,
            text="Download & Convert",
            command=self._start_download,
            height=theme.BUTTON_HEIGHT,
            corner_radius=theme.CORNER_RADIUS,
            fg_color=theme.PRIMARY,
            hover_color=theme.PRIMARY_HOVER,
            text_color="#ffffff",
            font=theme.BUTTON_FONT,
        )
        self.download_btn.grid(row=6, column=0, sticky="ew", pady=(0, 18))

        # Progress + status
        self.progress = ctk.CTkProgressBar(
            container,
            height=9,
            corner_radius=5,
            fg_color=theme.FIELD_BG,
            progress_color=theme.SUCCESS,
        )
        self.progress.set(0)
        self.progress.grid(row=7, column=0, sticky="ew", pady=(0, 8))

        self.status_label = ctk.CTkLabel(
            container,
            textvariable=self.status_var,
            font=theme.STATUS_FONT,
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.status_label.grid(row=8, column=0, sticky="ew")

    # ---- Helpers ---------------------------------------------------------

    def _toggle_quality_state(self) -> None:
        is_audio = self.format_var.get().lower() in AUDIO_FORMATS
        self.quality_box.configure(state="disabled" if is_audio else "normal")

    def _check_ffmpeg(self) -> None:
        if not ffmpeg_available():
            self._set_status(
                "Warning: ffmpeg not found on PATH - conversion will fail.",
                theme.ERROR,
            )

    def _set_status(self, text: str, color: str = theme.TEXT_MUTED) -> None:
        self.status_var.set(text)
        self.status_label.configure(text_color=color)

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
        self.progress.set(0)
        self._set_status("Starting...")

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
            self.progress.set(update.percent / 100)
            self._set_status(update.message)
            return False
        if update.status == "converting":
            self.progress.set(1.0)
            self._set_status(update.message)
            return False
        if update.status == "finished":
            self.progress.set(1.0)
            self._set_status(f"Saved to: {update.filename}", theme.SUCCESS)
            messagebox.showinfo("Done", f"Saved to:\n{update.filename}")
            return True
        if update.status == "error":
            self.progress.set(0)
            self._set_status("Error", theme.ERROR)
            messagebox.showerror("Download failed", update.message)
            return True
        return False


def run() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    root = ctk.CTk()
    ConverterApp(root)
    root.mainloop()

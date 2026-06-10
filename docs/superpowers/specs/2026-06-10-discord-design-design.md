# Discord-style redesign — YouTube Converter

**Date:** 2026-06-10
**Status:** Approved (design), pending implementation plan

## Goal

Give the existing YouTube Converter GUI a Discord-like look, without changing
what the app does. This is a **restyle only**: the same single window, the same
controls, the same behavior — recolored and reshaped to match Discord's dark
theme.

## Decisions (made during brainstorming)

1. **Layout direction: restyle only.** Keep the current single-window form.
   No server rail, channel sidebar, or chat-style shell.
2. **Rendering approach: CustomTkinter.** Add the `customtkinter` library to
   get rounded corners, smooth modern widgets, and hover effects — the details
   that make it actually *look* like Discord. Pure-Tkinter (square corners) was
   the considered alternative and was rejected for lower fidelity.
3. **Scope: no new features (YAGNI).** No download history, no light/dark
   toggle, no extra panels. Dark theme only.

## Visual design

Discord "Dark" theme palette (single source of truth in a new `theme.py`):

| Role             | Color     |
|------------------|-----------|
| Window body      | `#313338` |
| Title bar        | `#1e1f22` |
| Input fields     | `#1e1f22` |
| Primary button   | `#5865f2` (blurple) |
| Button hover     | `#4752c4` |
| Secondary button | `#4e5058` (Browse) |
| Progress fill    | `#23a55a` (green) |
| Error accent     | `#ed4245` (red) |
| Primary text     | `#f2f3f5` |
| Body text        | `#dbdee1` |
| Muted / labels   | `#b5bac1` |
| Placeholder text | `#87898c` |

Layout, top to bottom (single column, generous padding, ~480px wide):

- Header row: a small blurple circular icon + bold "YouTube Converter" title.
- **YOUTUBE URL** — uppercase muted label + full-width rounded entry.
- **FORMAT** and **QUALITY** — two rounded dropdowns side by side.
- **SAVE TO** — label + rounded entry + a secondary "Browse" button.
- **Download & Convert** — full-width blurple primary button.
- Rounded progress bar with green fill.
- Status text line below (muted).

Window keeps the native Windows title bar, set to dark. No frameless window.

## Code architecture

- **`converter/downloader.py`** — **unchanged.** All yt-dlp/ffmpeg logic,
  the `Downloader` class, `ProgressUpdate`, format/quality constants, and the
  progress-hook callbacks stay exactly as they are.

- **`converter/theme.py`** — **new.** Holds the Discord palette as named
  constants (and any shared sizing like corner radius / fonts). One place to
  tweak the look.

- **`converter/app.py`** — **rewritten to CustomTkinter.** Widget types change
  (`ctk.CTk`, `CTkEntry`, `CTkOptionMenu`, `CTkButton`, `CTkProgressBar`,
  `CTkLabel`) and styling is applied from `theme.py`. The threading model is
  **preserved unchanged**: the download runs in a background `threading.Thread`,
  progress events flow through a `queue.Queue`, and `_poll_events` drains the
  queue via `root.after(...)`. CustomTkinter's `CTk` root supports `.after()`
  the same way Tk does, so the event-pump pattern carries over directly.
  - Format ↔ quality coupling preserved: selecting an audio format disables the
    quality dropdown (`_toggle_quality_state`).
  - The "Download & Convert" button is disabled while a download is running and
    re-enabled when it finishes/errors, exactly as today.

- **`requirements.txt`** — add `customtkinter`.

- **`main.py`** — the existing tkinter-availability check stays. Optionally add
  a friendly message if `customtkinter` import fails (pointing at
  `pip install -r requirements.txt`).

- **`README.md`** — note the new dependency in Setup.

## Data flow (unchanged)

```
User clicks Download & Convert
  → app.py validates URL, disables button, starts worker thread
  → Downloader.download() runs yt-dlp + ffmpeg in the thread
  → progress hooks put ProgressUpdate objects on a queue.Queue
  → root.after-driven _poll_events drains the queue and updates
    the progress bar + status label on the UI thread
  → on finish/error: status updated, dialog shown, button re-enabled
```

## Error handling (behavior preserved, styled for dark theme)

- Missing URL → warning dialog ("Please paste a YouTube URL first.").
- ffmpeg not on PATH → warning shown in the status line on startup, and a
  hard error if a conversion is attempted.
- Download/convert failure → error dialog with the message, status set to
  "Error", progress reset, button re-enabled.
- Dialogs: CustomTkinter doesn't ship drop-in replacements for every
  `tkinter.messagebox`. Plan: use `CTkMessagebox` if we add it, otherwise keep
  the standard `messagebox` calls (functionally identical; only the dialog
  chrome is non-themed). Decision deferred to the implementation plan; not a
  blocker.

## Testing

- `downloader.py` is untouched, so its behavior is unchanged and can be
  smoke-tested as before (build options for each format, resolve final path).
- The UI layer is verified by **running the app** and visually confirming the
  window matches the approved mockup and that a real download still works.
  CustomTkinter UIs can't be meaningfully unit-tested headless.

## Out of scope

- Download history / activity log
- Light-mode or theme toggle
- Custom frameless window / custom title bar
- Any change to download formats, quality options, or engine behavior

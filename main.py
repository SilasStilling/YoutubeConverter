"""Entry point for the YouTube Converter GUI."""

import sys


def main() -> int:
    try:
        import tkinter  # noqa: F401
    except ImportError:
        sys.stderr.write(
            "tkinter is not available in this Python installation.\n"
            "On Windows, reinstall Python from python.org with the "
            "'tcl/tk and IDLE' option enabled.\n"
        )
        return 1

    try:
        import customtkinter  # noqa: F401
    except ImportError:
        sys.stderr.write(
            "customtkinter is not installed.\n"
            "Install the dependencies with: pip install -r requirements.txt\n"
        )
        return 1

    from converter.app import run

    run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

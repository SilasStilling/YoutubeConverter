"""Tests for bundled-ffmpeg discovery in the downloader."""

import os
import tempfile
import unittest

from converter.downloader import _ffmpeg_dir_in


class FfmpegDirInTests(unittest.TestCase):
    def test_returns_dir_when_ffmpeg_exe_present(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "ffmpeg.exe"), "w").close()
            self.assertEqual(_ffmpeg_dir_in(d), d)

    def test_returns_dir_when_ffmpeg_no_extension_present(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "ffmpeg"), "w").close()
            self.assertEqual(_ffmpeg_dir_in(d), d)

    def test_returns_none_when_ffmpeg_absent(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(_ffmpeg_dir_in(d))


if __name__ == "__main__":
    unittest.main()

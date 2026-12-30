"""Small native-FFmpeg integration test; it never needs or loads a large file into RAM."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import escaper_server  # noqa: E402


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "native FFmpeg/FFprobe not installed")
class NativeCompressionTests(unittest.TestCase):
    def test_native_compress_preserves_source_and_creates_mp4(self):
        with tempfile.TemporaryDirectory(prefix="escaper-native-test-") as temp:
            folder = Path(temp)
            source = folder / "source clip.mp4"
            subprocess.run(
                [
                    shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=12",
                    "-f", "lavfi", "-i", "sine=frequency=800:sample_rate=44100",
                    "-t", "2", "-c:v", "libx264", "-c:a", "aac", "-shortest", "-y", str(source),
                ], check=True, capture_output=True,
            )
            original_bytes = source.read_bytes()
            job = escaper_server.CompressionJob(source, escaper_server.unique_output_path(source), "avc", 1200)
            escaper_server.compress_job(job)
            result = job.snapshot()
            self.assertEqual(result["status"], "completed", result)
            output = Path(result["output"])
            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 0)
            self.assertEqual(source.read_bytes(), original_bytes)
            probe = subprocess.run(
                [shutil.which("ffprobe"), "-v", "error", "-show_entries", "format=format_name", "-of", "default=nw=1:nk=1", str(output)],
                check=True, capture_output=True, text=True,
            )
            self.assertIn("mp4", probe.stdout)

    def test_large_source_uses_a_path_not_a_browser_blob(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("state.source.arrayBuffer()", html)
        self.assertNotIn("FFmpeg WebAssembly memory limits", html)
        self.assertIn("/api/select-source", html)
        self.assertIn("/api/compress", html)


if __name__ == "__main__":
    unittest.main(verbosity=2)

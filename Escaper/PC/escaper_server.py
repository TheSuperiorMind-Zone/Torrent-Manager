#!/usr/bin/env python3
"""Escaper PC local controller: native FFmpeg process + same-origin UI server."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from collections import deque
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8766
JOBS: dict[str, "CompressionJob"] = {}
JOBS_LOCK = threading.Lock()
DIALOG_LOCK = threading.Lock()


def find_binary(name: str) -> str | None:
    local = BASE_DIR / "tools" / (name + (".exe" if os.name == "nt" else ""))
    if local.is_file():
        return str(local)
    return shutil.which(name)


class CompressionJob:
    def __init__(self, source: Path, output: Path, codec_mode: str, bitrate: int):
        self.id = uuid.uuid4().hex[:12]
        self.source = source
        self.output = output
        self.codec_mode = codec_mode
        self.bitrate = bitrate
        self.status = "queued"
        self.progress = 0.0
        self.phase = "Queued"
        self.message = "Waiting for FFmpeg"
        self.codec = ""
        self.started_at = time.time()
        self.finished_at: float | None = None
        self.duration = 0.0
        self.output_size = 0
        self.proc: subprocess.Popen[str] | None = None
        self.cancel_requested = False
        self.error = ""
        self._lock = threading.Lock()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "id": self.id,
                "status": self.status,
                "progress": round(self.progress, 2),
                "phase": self.phase,
                "message": self.message,
                "codec": self.codec,
                "source": str(self.source),
                "output": str(self.output) if self.status == "completed" else "",
                "outputSize": self.output_size,
                "duration": self.duration,
                "error": self.error,
            }

    def update(self, **values: Any) -> None:
        with self._lock:
            for key, value in values.items():
                setattr(self, key, value)

    def cancel(self) -> None:
        with self._lock:
            self.cancel_requested = True
            process = self.proc
            self.message = "Stopping FFmpeg…"
        if process and process.poll() is None:
            try:
                process.terminate()
            except OSError:
                pass


def json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


def ffmpeg_info() -> dict[str, Any]:
    ffmpeg = find_binary("ffmpeg")
    ffprobe = find_binary("ffprobe")
    result: dict[str, Any] = {"available": bool(ffmpeg and ffprobe), "ffmpeg": ffmpeg, "ffprobe": ffprobe, "encoders": [], "version": ""}
    if not ffmpeg or not ffprobe:
        result["message"] = "FFmpeg/FFprobe were not found. This ZIP includes Windows x64 binaries in tools/. Restore tools/ffmpeg.exe and tools/ffprobe.exe, or add compatible binaries to PATH."
        return result
    try:
        version = subprocess.run([ffmpeg, "-version"], capture_output=True, text=True, timeout=10, check=False)
        result["version"] = (version.stdout or version.stderr).splitlines()[0][:200]
        enc = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=30, check=False)
        listing = (enc.stdout or "") + "\n" + (enc.stderr or "")
        result["encoders"] = [name for name in ("libx265", "libx264", "hevc_nvenc", "h264_nvenc", "hevc_qsv", "h264_qsv", "hevc_amf", "h264_amf") if name in listing]
    except Exception as exc:
        result["available"] = False
        result["message"] = str(exc)
    return result


def get_duration(source: Path, ffprobe: str) -> float:
    try:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(source)],
            capture_output=True, text=True, timeout=60, check=False,
        )
        value = (proc.stdout or "").strip().splitlines()[0]
        duration = float(value)
        return duration if duration > 0 else 0.0
    except Exception:
        return 0.0


def unique_output_path(source: Path) -> Path:
    candidate = source.with_name(source.stem + "_escaper.mp4")
    index = 1
    while candidate.exists():
        candidate = source.with_name(f"{source.stem}_escaper_{index:03d}.mp4")
        index += 1
    return candidate


def run_ffmpeg_attempt(job: CompressionJob, ffmpeg: str, codec: str, duration: float) -> tuple[int, str]:
    output = job.output
    if output.exists():
        output = unique_output_path(job.source)
        job.output = output
    args = [
        ffmpeg, "-hide_banner", "-nostdin", "-y", "-i", str(job.source),
        "-map", "0:v:0", "-map", "0:a?", "-map_metadata", "0",
        "-c:v", codec, "-b:v", f"{job.bitrate}k", "-maxrate", f"{job.bitrate}k",
        "-bufsize", f"{job.bitrate * 2}k", "-preset", "medium",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
        "-stats_period", "1", "-progress", "pipe:1", "-nostats", str(output),
    ]
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", bufsize=1, creationflags=creationflags)
    job.update(proc=proc, codec=codec, status="running", phase="Encoding", message=f"Encoding with {codec}")
    stderr_tail: deque[str] = deque(maxlen=80)

    def read_stderr() -> None:
        if proc.stderr is None:
            return
        for line in proc.stderr:
            stderr_tail.append(line.rstrip())

    stderr_thread = threading.Thread(target=read_stderr, daemon=True)
    stderr_thread.start()
    if proc.stdout is not None:
        for raw in proc.stdout:
            line = raw.strip()
            if not line or "=" not in line:
                continue
            key, value = line.split("=", 1)
            if key == "out_time_ms" and duration > 0:
                try:
                    pct = max(0.0, min(99.5, (int(value) / 1_000_000.0) / duration * 100.0))
                    job.update(progress=pct, phase="Encoding", message=f"Encoding · {pct:.1f}%")
                except ValueError:
                    pass
            elif key == "progress" and value == "end":
                job.update(progress=99.5, message="Finalizing MP4…")
            if job.cancel_requested and proc.poll() is None:
                try:
                    proc.terminate()
                except OSError:
                    pass
    code = proc.wait()
    stderr_thread.join(timeout=2)
    for stream in (proc.stdout, proc.stderr):
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass
    with job._lock:
        job.proc = None
    return code, "\n".join(stderr_tail)


def compress_job(job: CompressionJob) -> None:
    try:
        ffmpeg = find_binary("ffmpeg")
        ffprobe = find_binary("ffprobe")
        if not ffmpeg or not ffprobe:
            raise RuntimeError("Không tìm thấy FFmpeg/FFprobe native. Hãy kiểm tra tools\ffmpeg.exe và tools\ffprobe.exe trong thư mục Escaper, hoặc cấu hình FFmpeg tương thích trong PATH.")
        if not job.source.exists() or not job.source.is_file():
            raise RuntimeError("Tệp nguồn không còn tồn tại hoặc Windows không cho phép đọc tệp này.")
        if not os.access(job.source, os.R_OK):
            raise RuntimeError("Windows không cấp quyền đọc tệp nguồn. Hãy đóng ứng dụng đang khóa tệp hoặc chọn tệp khác.")
        enc_info = ffmpeg_info()
        available = set(enc_info.get("encoders", []))
        job.update(status="starting", phase="Preparing", message="Reading video metadata with FFprobe…")
        duration = get_duration(job.source, ffprobe)
        job.duration = duration
        if job.codec_mode == "hevc":
            if "libx265" not in available:
                raise RuntimeError("Bản FFmpeg native hiện tại không có libx265. Chọn Auto/H.264 hoặc cài bản FFmpeg có libx265.")
            codec = "libx265"
        elif job.codec_mode == "avc":
            if "libx264" not in available:
                raise RuntimeError("Bản FFmpeg native hiện tại không có libx264. Cài bản FFmpeg có libx264 hoặc chọn encoder phù hợp.")
            codec = "libx264"
        else:
            codec = "libx265" if "libx265" in available else "libx264"
            if codec not in available:
                raise RuntimeError("Không tìm thấy encoder libx265 hoặc libx264 trong FFmpeg native.")
        if job.output.exists():
            job.output = unique_output_path(job.source)
        job.update(status="running", codec=codec, phase="Encoding", message="Starting native FFmpeg…")
        code, error_text = run_ffmpeg_attempt(job, ffmpeg, codec, duration)
        if job.cancel_requested:
            try:
                job.output.unlink(missing_ok=True)
            except OSError:
                pass
            job.update(status="cancelled", phase="Cancelled", message="Compression cancelled", finished_at=time.time())
            return
        if code != 0 and job.codec_mode == "auto" and codec == "libx265" and "libx264" in available:
            job.output.unlink(missing_ok=True)
            job.update(status="running", codec="libx264", phase="Fallback", message="HEVC failed; retrying with H.264…", progress=0.0)
            code, error_text = run_ffmpeg_attempt(job, ffmpeg, "libx264", duration)
        if code != 0:
            job.output.unlink(missing_ok=True)
            raise RuntimeError((error_text or f"FFmpeg exited with code {code}")[-5000:])
        if not job.output.is_file() or job.output.stat().st_size == 0:
            raise RuntimeError("FFmpeg finished without producing a valid output file.")
        out_size = job.output.stat().st_size
        job.update(status="completed", progress=100.0, phase="Completed", message="Compression completed. The original file was preserved.", output_size=out_size, finished_at=time.time())
    except Exception as exc:
        try:
            if job.output.exists() and job.status != "completed":
                job.output.unlink()
        except OSError:
            pass
        job.update(status="failed", phase="Failed", message="Compression failed", error=str(exc), finished_at=time.time())


class EscaperHandler(SimpleHTTPRequestHandler):
    server_version = "EscaperLocal/1.0"

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def log_message(self, fmt: str, *args: Any) -> None:
        print("[Escaper] " + (fmt % args))

    def _send_json(self, data: Any, status: int = 200) -> None:
        payload = json_bytes(data)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(payload)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length > 1024 * 1024:
            raise ValueError("Request too large")
        raw = self.rfile.read(length) if length else b"{}"
        value = json.loads(raw.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("JSON object expected")
        return value

    def _check_origin(self) -> bool:
        origin = self.headers.get("Origin")
        return not origin or origin in (f"http://{HOST}:{PORT}", f"http://localhost:{PORT}")

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/status":
            info = ffmpeg_info()
            self._send_json(info)
            return
        if parsed.path.startswith("/api/job/"):
            job_id = parsed.path.rsplit("/", 1)[-1]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if not job:
                self._send_json({"error": "Job not found"}, 404)
            else:
                self._send_json(job.snapshot())
            return
        if parsed.path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        if not self._check_origin():
            self._send_json({"error": "Cross-origin request blocked"}, 403)
            return
        parsed = urlparse(self.path)
        try:
            body = self._read_json()
        except Exception as exc:
            self._send_json({"error": str(exc)}, 400)
            return
        if parsed.path == "/api/select-source":
            try:
                with DIALOG_LOCK:
                    import tkinter as tk
                    from tkinter import filedialog
                    root = tk.Tk()
                    root.withdraw()
                    try:
                        root.attributes("-topmost", True)
                    except Exception:
                        pass
                    selected = filedialog.askopenfilename(
                        parent=root,
                        title="Select source video for Escaper",
                        filetypes=[("Video files", "*.mp4 *.mkv *.mov *.avi *.webm *.m4v *.ts *.mpg *.mpeg *.wmv"), ("All files", "*.*")],
                    )
                    root.destroy()
                if not selected:
                    self._send_json({"cancelled": True})
                    return
                path = Path(selected).resolve(strict=True)
                stat = path.stat()
                if not path.is_file():
                    raise ValueError("Selected path is not a file")
                self._send_json({"path": str(path), "name": path.name, "size": stat.st_size})
            except Exception as exc:
                self._send_json({"error": f"Native file picker failed: {exc}"}, 500)
            return
        if parsed.path == "/api/compress":
            try:
                source = Path(str(body.get("source", ""))).expanduser().resolve(strict=True)
                if not source.is_file():
                    raise ValueError("Source path is not a file")
                bitrate = int(body.get("bitrate", 3500))
                if bitrate not in (1200, 2000, 3500, 5000):
                    raise ValueError("Unsupported bitrate preset")
                mode = str(body.get("codec", "auto"))
                if mode not in ("auto", "hevc", "avc"):
                    raise ValueError("Unsupported codec mode")
                job = CompressionJob(source, unique_output_path(source), mode, bitrate)
                with JOBS_LOCK:
                    JOBS[job.id] = job
                threading.Thread(target=compress_job, args=(job,), daemon=True, name=f"Escaper-{job.id}").start()
                self._send_json({"jobId": job.id, "sourceSize": source.stat().st_size})
            except Exception as exc:
                self._send_json({"error": str(exc)}, 400)
            return
        if parsed.path == "/api/cancel":
            job_id = str(body.get("jobId", ""))
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if not job:
                self._send_json({"error": "Job not found"}, 404)
            else:
                job.cancel()
                self._send_json({"ok": True})
            return
        if parsed.path == "/api/open-output":
            job_id = str(body.get("jobId", ""))
            with JOBS_LOCK:
                job = JOBS.get(job_id)
            if not job or job.status != "completed":
                self._send_json({"error": "Completed output not found"}, 404)
                return
            folder = str(job.output.parent)
            try:
                if os.name == "nt":
                    os.startfile(folder)  # type: ignore[attr-defined]
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", folder])
                else:
                    subprocess.Popen(["xdg-open", folder])
                self._send_json({"ok": True})
            except Exception as exc:
                self._send_json({"error": str(exc)}, 500)
            return
        self._send_json({"error": "Not found"}, 404)


def main() -> None:
    print("=" * 62)
    print("ESCAPER — Preserve Every Frame · Native PC mode")
    print(f"Local address: http://{HOST}:{PORT}/")
    print("Large-file compression uses native FFmpeg; no browser upload or WebAssembly RAM copy.")
    info = ffmpeg_info()
    if info.get("available"):
        print(f"FFmpeg: {info.get('version', 'available')}")
        print(f"Encoders: {', '.join(info.get('encoders', [])) or 'check encoder support'}")
    else:
        print("WARNING: " + info.get("message", "FFmpeg not found"))
    print("Keep this window open while using Escaper. Press Ctrl+C to stop.")
    print("=" * 62)
    server = ThreadingHTTPServer((HOST, PORT), EscaperHandler)
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("\nStopping Escaper server…")
    finally:
        for job in list(JOBS.values()):
            if job.status in ("queued", "starting", "running"):
                job.cancel()
        server.server_close()


if __name__ == "__main__":
    main()

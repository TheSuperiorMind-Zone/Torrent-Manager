#!/usr/bin/env python3
"""Mystery Gift Lucky PC — local Windows UI and aria2 BitTorrent controller."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
HOST = "127.0.0.1"
DEFAULT_PORT = 8767
MAX_TORRENT_BYTES = 64 * 1024 * 1024
VIDEO_EXTENSIONS = {
    ".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".ts",
    ".mpeg", ".mpg", ".3gp", ".wmv", ".flv", ".m2ts", ".mts",
}
RPC_STATUS_KEYS = [
    "gid", "status", "totalLength", "completedLength", "uploadLength",
    "downloadSpeed", "uploadSpeed", "connections", "numSeeders",
    "errorCode", "errorMessage", "infoHash", "dir", "files",
]


def app_state_dir() -> Path:
    root = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    if root:
        return Path(root) / "TheSuperiorMindZone" / "MysteryGiftLuckyPC"
    return Path.home() / ".mystery-gift-lucky-pc"


def default_download_dir() -> Path:
    return Path.home() / "Downloads" / "Mystery Gift Lucky"


def bdecode(data: bytes, *, require_eof: bool = True) -> tuple[Any, int]:
    """Decode a bounded bencode object and return (value, next_offset)."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise ValueError("Torrent metadata must be binary data.")
    raw = bytes(data)
    if not raw or len(raw) > MAX_TORRENT_BYTES:
        raise ValueError("Torrent metadata is empty or larger than 64 MB.")

    item_count = 0

    def parse(offset: int, depth: int = 0) -> tuple[Any, int]:
        nonlocal item_count
        item_count += 1
        if item_count > 500_000 or depth > 64 or offset >= len(raw):
            raise ValueError("Torrent metadata is malformed or exceeds parser limits.")
        token = raw[offset]

        if token == ord("i"):
            end = raw.find(b"e", offset + 1)
            if end < 0:
                raise ValueError("Invalid bencode integer.")
            number = raw[offset + 1:end]
            if not number or number in (b"-0",) or (number.startswith(b"0") and len(number) > 1) or number.startswith(b"-0"):
                raise ValueError("Non-canonical bencode integer.")
            try:
                return int(number), end + 1
            except ValueError as exc:
                raise ValueError("Invalid bencode integer.") from exc

        if token == ord("l"):
            result = []
            pos = offset + 1
            while pos < len(raw) and raw[pos] != ord("e"):
                value, pos = parse(pos, depth + 1)
                result.append(value)
            if pos >= len(raw):
                raise ValueError("Unterminated bencode list.")
            return result, pos + 1

        if token == ord("d"):
            result: dict[bytes, Any] = {}
            pos = offset + 1
            while pos < len(raw) and raw[pos] != ord("e"):
                key, pos = parse(pos, depth + 1)
                if not isinstance(key, bytes):
                    raise ValueError("Bencode dictionary keys must be byte strings.")
                value, pos = parse(pos, depth + 1)
                result[key] = value
            if pos >= len(raw):
                raise ValueError("Unterminated bencode dictionary.")
            return result, pos + 1

        if ord("0") <= token <= ord("9"):
            colon = raw.find(b":", offset)
            if colon < 0:
                raise ValueError("Invalid bencode byte-string length.")
            length_text = raw[offset:colon]
            if len(length_text) > 12 or (len(length_text) > 1 and length_text.startswith(b"0")):
                raise ValueError("Invalid bencode byte-string length.")
            try:
                length = int(length_text)
            except ValueError as exc:
                raise ValueError("Invalid bencode byte-string length.") from exc
            start = colon + 1
            end = start + length
            if length < 0 or end > len(raw):
                raise ValueError("Truncated bencode byte string.")
            return raw[start:end], end

        raise ValueError("Unknown bencode token.")

    value, end = parse(0)
    if require_eof and end != len(raw):
        raise ValueError("Unexpected data after torrent metadata.")
    return value, end


def _bdecode_value_at(data: bytes, offset: int) -> tuple[Any, int]:
    value, end = bdecode(data[offset:], require_eof=False)
    return value, offset + end


def _safe_torrent_component(value: Any) -> str:
    if not isinstance(value, bytes):
        raise ValueError("Torrent contains an invalid file path.")
    text = value.decode("utf-8", "replace")
    if (
        not text or text in {".", ".."} or "/" in text or "\\" in text
        or ":" in text or any(ord(ch) < 32 or ord(ch) == 127 for ch in text)
        or text.endswith((" ", "."))
    ):
        raise ValueError("Torrent contains an unsafe Windows file path.")
    return text


def _torrent_info_bytes(raw: bytes) -> bytes:
    if not raw.startswith(b"d"):
        raise ValueError("The selected file is not a valid .torrent file.")
    pos = 1
    while pos < len(raw) and raw[pos] != ord("e"):
        key, pos = _bdecode_value_at(raw, pos)
        value_start = pos
        _, pos = _bdecode_value_at(raw, pos)
        if key == b"info":
            return raw[value_start:pos]
    raise ValueError("Torrent metadata does not contain an info dictionary.")


def parse_torrent(raw: bytes) -> dict[str, Any]:
    """Parse the metadata needed by the UI; aria2 remains the transfer engine."""
    root, _ = bdecode(raw)
    if not isinstance(root, dict) or not isinstance(root.get(b"info"), dict):
        raise ValueError("The selected file is not a valid BitTorrent v1 .torrent file.")
    info = root[b"info"]
    name_raw = info.get(b"name.utf-8", info.get(b"name"))
    name = _safe_torrent_component(name_raw)
    info_bytes = _torrent_info_bytes(raw)
    info_hash = hashlib.sha1(info_bytes).hexdigest()

    files: list[dict[str, Any]] = []
    entries = info.get(b"files")
    if isinstance(entries, list):
        for index, entry in enumerate(entries, start=1):
            if not isinstance(entry, dict):
                raise ValueError("Torrent contains an invalid file entry.")
            length = entry.get(b"length")
            parts = entry.get(b"path.utf-8", entry.get(b"path"))
            if not isinstance(length, int) or length < 0 or not isinstance(parts, list) or not parts:
                raise ValueError("Torrent contains an invalid file path or size.")
            safe_parts = [_safe_torrent_component(part) for part in parts]
            relative = "/".join([name, *safe_parts])
            ext = Path(safe_parts[-1]).suffix.lower()
            files.append({
                "index": index,
                "path": relative,
                "name": safe_parts[-1],
                "size": length,
                "is_video": ext in VIDEO_EXTENSIONS,
            })
        is_multi = True
    else:
        length = info.get(b"length")
        if not isinstance(length, int) or length < 0:
            raise ValueError("Torrent does not contain a valid file size.")
        ext = Path(name).suffix.lower()
        files.append({
            "index": 1,
            "path": name,
            "name": name,
            "size": length,
            "is_video": ext in VIDEO_EXTENSIONS,
        })
        is_multi = False

    if not files:
        raise ValueError("Torrent metadata does not contain any files.")
    total = sum(item["size"] for item in files)
    return {
        "name": name,
        "info_hash": info_hash,
        "is_multi": is_multi,
        "total_size": total,
        "file_count": len(files),
        "piece_length": info.get(b"piece length", 0),
        "files": files,
        "video_count": sum(1 for item in files if item["is_video"]),
    }


def find_aria2() -> str | None:
    exe_name = "aria2c.exe" if os.name == "nt" else "aria2c"
    candidates = [
        BASE_DIR / "engine" / exe_name,
        BASE_DIR / exe_name,
        BASE_DIR.parent / "engine" / exe_name,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return shutil.which("aria2c")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((HOST, 0))
        return int(sock.getsockname()[1])


class Aria2Engine:
    def __init__(self, state_dir: Path, metadata_dir: Path):
        self.state_dir = state_dir
        self.metadata_dir = metadata_dir
        self.executable = find_aria2()
        self.secret = secrets.token_urlsafe(32)
        self.port = 0
        self.process: subprocess.Popen[bytes] | None = None
        self.log_path = state_dir / "aria2.log"
        self._log_handle = None
        self.lock = threading.RLock()
        self.version = ""

    def start(self) -> None:
        with self.lock:
            if self.process and self.process.poll() is None:
                return
            if not self.executable:
                return
            self.port = _free_port()
            command = [
                self.executable,
                "--no-conf=true",
                "--enable-rpc=true",
                f"--rpc-listen-port={self.port}",
                f"--rpc-secret={self.secret}",
                "--rpc-listen-all=false",
                "--continue=true",
                "--auto-file-renaming=true",
                "--file-allocation=none",
                "--check-integrity=true",
                "--enable-dht=true",
                "--enable-peer-exchange=true",
                "--bt-enable-lpd=true",
                "--bt-max-peers=80",
                "--max-concurrent-downloads=3",
                "--max-connection-per-server=8",
                "--split=8",
                "--console-log-level=warn",
                "--summary-interval=0",
                "--quiet=true",
                f"--dir={default_download_dir()}",
            ]
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
            self._log_handle = open(self.log_path, "ab")
            self.process = subprocess.Popen(
                command,
                cwd=str(Path(self.executable).resolve().parent),
                stdin=subprocess.DEVNULL,
                stdout=self._log_handle,
                stderr=subprocess.STDOUT,
                creationflags=creationflags,
            )
        deadline = time.time() + 12
        last_error = "aria2 RPC did not start."
        while time.time() < deadline:
            if self.process and self.process.poll() is not None:
                last_error = f"aria2 exited with code {self.process.returncode}. Check {self.log_path}."
                break
            try:
                self.rpc("system.listMethods", [], authorized=False, timeout=1)
                version = subprocess.run(
                    [self.executable, "--version"],
                    capture_output=True, text=True, timeout=5, check=False,
                    creationflags=creationflags,
                )
                self.version = (version.stdout or version.stderr).splitlines()[0].strip()
                return
            except Exception as exc:
                last_error = str(exc)
                time.sleep(0.2)
        raise RuntimeError(last_error)

    def rpc(self, method: str, params: list[Any] | None = None, *, authorized: bool = True, timeout: int = 12) -> Any:
        if not self.process or self.process.poll() is not None or not self.port:
            raise RuntimeError("The BitTorrent engine is not running. Restart Mystery Gift Lucky PC.")
        values = list(params or [])
        if authorized:
            values.insert(0, "token:" + self.secret)
        payload = json.dumps({
            "jsonrpc": "2.0",
            "id": secrets.token_hex(8),
            "method": method,
            "params": values,
        }).encode("utf-8")
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/jsonrpc",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            raise RuntimeError(f"aria2 RPC failed: {exc}") from exc
        if "error" in result:
            error = result["error"]
            raise RuntimeError(error.get("message", "aria2 reported an error."))
        return result.get("result")

    def add_magnet_metadata_job(self, magnet: str, metadata_dir: Path) -> str:
        options = {
            "dir": str(metadata_dir),
            "bt-metadata-only": "true",
            "bt-save-metadata": "true",
            "bt-enable-lpd": "true",
            "seed-time": "0",
        }
        return str(self.rpc("aria2.addUri", [[magnet], options]))

    def add_torrent(self, raw: bytes, selected: list[int], directory: Path) -> str:
        options = {
            "dir": str(directory),
            "select-file": ",".join(str(index) for index in selected),
            "continue": "true",
            "check-integrity": "true",
            "bt-save-metadata": "true",
            "bt-enable-lpd": "true",
            "seed-time": "0",
            "max-connection-per-server": "8",
            "split": "8",
        }
        encoded = base64.b64encode(raw).decode("ascii")
        return str(self.rpc("aria2.addTorrent", [encoded, [], options]))

    def status(self, gid: str) -> dict[str, Any]:
        result = self.rpc("aria2.tellStatus", [gid, RPC_STATUS_KEYS])
        if not isinstance(result, dict):
            raise RuntimeError("aria2 returned an invalid transfer status.")
        return result

    def close(self) -> None:
        with self.lock:
            process = self.process
            if not process or process.poll() is not None:
                if self._log_handle:
                    self._log_handle.close()
                    self._log_handle = None
                return
            try:
                self.rpc("aria2.shutdown", [], timeout=3)
            except Exception:
                pass
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
        if self._log_handle:
            self._log_handle.close()
            self._log_handle = None


class AppState:
    def __init__(self):
        self.state_dir = app_state_dir()
        self.metadata_dir = self.state_dir / "metadata"
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        self.engine = Aria2Engine(self.state_dir, self.metadata_dir)
        self.sessions: dict[str, dict[str, Any]] = {}
        self.metadata_jobs: dict[str, dict[str, Any]] = {}
        self.current_gid: str | None = None
        self.current_session: str | None = None
        self.lock = threading.RLock()
        self.engine_error = ""

    def start(self) -> None:
        try:
            self.engine.start()
            self.engine_error = ""
        except Exception as exc:
            self.engine_error = str(exc)

    def engine_status(self) -> dict[str, Any]:
        ready = bool(self.engine.process and self.engine.process.poll() is None and self.engine.port)
        return {
            "ready": ready,
            "version": self.engine.version,
            "error": self.engine_error or ("" if ready else "aria2c.exe was not found. Use the official Windows package or restore PC/engine/aria2c.exe."),
            "download_dir": str(default_download_dir()),
        }

    def create_session(self, raw: bytes, label: str) -> dict[str, Any]:
        meta = parse_torrent(raw)
        session_id = secrets.token_urlsafe(18)
        with self.lock:
            self.sessions[session_id] = {
                "raw": raw,
                "meta": meta,
                "label": label,
                "created": time.time(),
            }
        return {"session_id": session_id, "metadata": meta}

    def start_magnet_metadata(self, magnet: str) -> dict[str, Any]:
        if not magnet.lower().startswith("magnet:?") or "xt=urn:btih:" not in magnet.lower():
            raise ValueError("Enter a valid Magnet URI containing an info hash.")
        gid = self.engine.add_magnet_metadata_job(magnet, self.metadata_dir)
        with self.lock:
            self.metadata_jobs[gid] = {"source": "magnet", "created": time.time()}
        return {"pending": True, "gid": gid, "message": "Retrieving torrent metadata from peers…"}

    def metadata_status(self, gid: str) -> dict[str, Any]:
        with self.lock:
            job = self.metadata_jobs.get(gid)
        if not job:
            raise ValueError("Magnet metadata task was not found. Load the source again.")
        status = self.engine.status(gid)
        state = status.get("status", "unknown")
        if state == "error":
            message = status.get("errorMessage") or "Could not retrieve Magnet metadata."
            try:
                self.engine.rpc("aria2.forceRemove", [gid])
            except Exception:
                pass
            with self.lock:
                self.metadata_jobs.pop(gid, None)
            raise RuntimeError(message)
        if state != "complete":
            return {
                "ready": False,
                "status": state,
                "message": "Retrieving torrent metadata from peers…",
                "connections": int(status.get("connections", "0") or 0),
                "seeders": int(status.get("numSeeders", "0") or 0),
            }

        info_hash = str(status.get("infoHash", "")).lower()
        if not re.fullmatch(r"[0-9a-f]{40}", info_hash):
            raise RuntimeError("aria2 completed metadata retrieval without a valid BitTorrent info hash.")
        torrent_path = self.metadata_dir / f"{info_hash}.torrent"
        if not torrent_path.is_file():
            deadline = time.time() + 3
            while time.time() < deadline and not torrent_path.is_file():
                time.sleep(0.15)
        if not torrent_path.is_file():
            raise RuntimeError("Metadata was received, but aria2 did not save the .torrent file.")
        raw = torrent_path.read_bytes()
        result = self.create_session(raw, f"Magnet {info_hash[:12]}")
        try:
            self.engine.rpc("aria2.forceRemove", [gid])
        except Exception:
            pass
        with self.lock:
            self.metadata_jobs.pop(gid, None)
        return {"ready": True, **result}

    def download_torrent_url(self, url: str) -> dict[str, Any]:
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme.lower() != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Only direct HTTPS .torrent URLs are accepted.")
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "MysteryGiftLuckyPC/1.0", "Accept": "application/x-bittorrent,*/*"},
        )
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                final = urllib.parse.urlsplit(response.geturl())
                if final.scheme.lower() != "https":
                    raise ValueError("The torrent URL redirected to a non-HTTPS address.")
                declared = response.headers.get("Content-Length")
                if declared and int(declared) > MAX_TORRENT_BYTES:
                    raise ValueError("Torrent metadata is larger than 64 MB.")
                raw = response.read(MAX_TORRENT_BYTES + 1)
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Could not retrieve the HTTPS torrent URL: {exc}") from exc
        if len(raw) > MAX_TORRENT_BYTES:
            raise ValueError("Torrent metadata is larger than 64 MB.")
        return self.create_session(raw, url)

    def start_selected(self, session_id: str, selected: list[Any], directory: str) -> dict[str, Any]:
        with self.lock:
            session = self.sessions.get(session_id)
            active_gid = self.current_gid
        if not session:
            raise ValueError("Torrent metadata session expired. Load the source again.")
        if active_gid:
            try:
                active_status = self.engine.status(active_gid)
                if active_status.get("status") in {"active", "waiting", "paused"}:
                    raise ValueError("A transfer is already active. Pause or stop it before starting another.")
            except ValueError:
                raise
            except Exception:
                pass

        allowed = {int(item["index"]) for item in session["meta"]["files"]}
        indexes: list[int] = []
        for value in selected:
            try:
                index = int(value)
            except (TypeError, ValueError) as exc:
                raise ValueError("A selected file index is invalid.") from exc
            if index in allowed and index not in indexes:
                indexes.append(index)
        if not indexes:
            raise ValueError("Select at least one video file.")
        target_text = str(directory or "").strip()
        target = Path(target_text).expanduser().resolve() if target_text else default_download_dir().resolve()
        target.mkdir(parents=True, exist_ok=True)
        gid = self.engine.add_torrent(session["raw"], indexes, target)
        with self.lock:
            self.current_gid = gid
            self.current_session = session_id
        return {"gid": gid, "directory": str(target), "selected_count": len(indexes)}

    def transfer_status(self, gid: str | None = None) -> dict[str, Any]:
        target_gid = gid or self.current_gid
        if not target_gid:
            return {"active": False, "message": "No transfer started."}
        result = self.engine.status(target_gid)
        total = int(result.get("totalLength", "0") or 0)
        done = int(result.get("completedLength", "0") or 0)
        result["progress"] = round(done * 100 / total, 2) if total else 0.0
        result["active"] = True
        return result

    def transfer_action(self, action: str) -> dict[str, Any]:
        with self.lock:
            gid = self.current_gid
        if not gid:
            raise ValueError("There is no active transfer.")
        if action == "pause":
            self.engine.rpc("aria2.pause", [gid])
        elif action == "resume":
            self.engine.rpc("aria2.unpause", [gid])
        elif action == "stop":
            self.engine.rpc("aria2.forceRemove", [gid])
            with self.lock:
                self.current_gid = None
                self.current_session = None
        else:
            raise ValueError("Unknown transfer action.")
        return {"ok": True, "action": action}


STATE = AppState()


def json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False).encode("utf-8")


class MGLHandler(BaseHTTPRequestHandler):
    server_version = "MysteryGiftLuckyPC/1.0"
    sys_version = ""

    def log_message(self, fmt: str, *args: Any) -> None:
        print("[Mystery Gift Lucky] " + (fmt % args))

    def send_bytes(self, payload: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(payload)

    def send_json(self, value: Any, status: int = 200) -> None:
        self.send_bytes(json_bytes(value), "application/json; charset=utf-8", status)

    def check_host(self) -> bool:
        host = self.headers.get("Host", "")
        port = getattr(self.server, "server_port", DEFAULT_PORT)
        return host in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def check_origin(self) -> bool:
        origin = self.headers.get("Origin")
        port = getattr(self.server, "server_port", DEFAULT_PORT)
        return not origin or origin in {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > 2 * 1024 * 1024:
            raise ValueError("Request body is too large.")
        raw = self.rfile.read(length) if length else b"{}"
        value = json.loads(raw.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("A JSON object was expected.")
        return value

    def do_GET(self) -> None:
        if not self.check_host():
            self.send_json({"error": "Local access only."}, 403)
            return
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path in {"/", "/index.html"}:
            page = BASE_DIR / "index.html"
            self.send_bytes(page.read_bytes(), "text/html; charset=utf-8")
            return
        if parsed.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if parsed.path == "/api/health":
            self.send_json(STATE.engine_status())
            return
        if parsed.path == "/api/metadata-status":
            gid = urllib.parse.parse_qs(parsed.query).get("gid", [""])[0]
            try:
                self.send_json(STATE.metadata_status(gid))
            except Exception as exc:
                self.send_json({"error": str(exc)}, 400)
            return
        if parsed.path == "/api/status":
            try:
                gid = urllib.parse.parse_qs(parsed.query).get("gid", [None])[0]
                self.send_json(STATE.transfer_status(gid))
            except Exception as exc:
                self.send_json({"error": str(exc)}, 400)
            return
        self.send_json({"error": "Not found."}, 404)

    def do_POST(self) -> None:
        if not self.check_host() or not self.check_origin():
            self.send_json({"error": "Local same-origin access only."}, 403)
            return
        route = urllib.parse.urlsplit(self.path).path
        try:
            if route == "/api/metadata/file":
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > MAX_TORRENT_BYTES:
                    raise ValueError("Torrent metadata must be between 1 byte and 64 MB.")
                raw = self.rfile.read(length)
                result = STATE.create_session(raw, self.headers.get("X-Torrent-Name", "Local .torrent file"))
                self.send_json(result)
                return

            body = self.read_json()
            if route == "/api/metadata":
                source = str(body.get("source", "")).strip()
                if source.lower().startswith("magnet:?"):
                    self.send_json(STATE.start_magnet_metadata(source))
                elif source.lower().startswith("https://"):
                    self.send_json(STATE.download_torrent_url(source))
                else:
                    raise ValueError("Enter a Magnet URI, an HTTPS .torrent URL, or choose a local .torrent file.")
                return

            if route == "/api/start":
                result = STATE.start_selected(
                    str(body.get("session_id", "")),
                    body.get("selected", []),
                    str(body.get("directory", "")),
                )
                self.send_json(result)
                return

            if route in {"/api/pause", "/api/resume", "/api/stop"}:
                self.send_json(STATE.transfer_action(route.rsplit("/", 1)[-1]))
                return

            if route == "/api/choose-folder":
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                try:
                    root.attributes("-topmost", True)
                except Exception:
                    pass
                selected = filedialog.askdirectory(
                    parent=root,
                    title="Choose Mystery Gift Lucky download folder",
                    initialdir=str(default_download_dir()),
                    mustexist=False,
                )
                root.destroy()
                self.send_json({"cancelled": not bool(selected), "directory": selected or ""})
                return

            if route == "/api/open-folder":
                directory = Path(str(body.get("directory", ""))).expanduser().resolve()
                if not directory.exists() or not directory.is_dir():
                    raise ValueError("The selected folder does not exist.")
                if os.name == "nt":
                    os.startfile(str(directory))  # type: ignore[attr-defined]
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", str(directory)])
                else:
                    subprocess.Popen(["xdg-open", str(directory)])
                self.send_json({"ok": True})
                return

            raise ValueError("Not found.")
        except Exception as exc:
            self.send_json({"error": str(exc)}, 400)


def main() -> None:
    STATE.start()
    server = None
    for port in range(DEFAULT_PORT, DEFAULT_PORT + 20):
        try:
            server = ThreadingHTTPServer((HOST, port), MGLHandler)
            break
        except OSError:
            continue
    if server is None:
        print("Could not reserve a local port for Mystery Gift Lucky PC.")
        STATE.engine.close()
        raise SystemExit(1)
    url = f"http://{HOST}:{server.server_port}/"
    print("=" * 66)
    print("MYSTERY GIFT LUCKY — SELECTIVE TORRENT DOWNLOADER · PC")
    print(f"Local interface: {url}")
    health = STATE.engine_status()
    if health["ready"]:
        print(f"BitTorrent engine: {health['version']}")
    else:
        print("ENGINE NOT READY: " + health["error"])
    print("The interface and aria2 RPC are restricted to this computer.")
    print("Keep this console open while downloads are running. Press Ctrl+C to exit.")
    print("=" * 66)
    try:
        webbrowser.open(url)
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("\nStopping Mystery Gift Lucky PC…")
    finally:
        server.shutdown()
        server.server_close()
        STATE.engine.close()


if __name__ == "__main__":
    main()

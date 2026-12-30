# Escaper PC — Preserve Every Frame

Escaper PC is the Windows desktop edition of **Escaper**, the local video-archive utility by **The Superior Mind-Zone**. It provides three tools in one interface: native video compression, complete BitTorrent v1 archive creation, and SHA-1 integrity verification.

> © The Superior Mind-Zone

## What it does

### Compress video

- Reads the source video directly from its original path using native FFmpeg. Large videos are not copied into browser memory or uploaded to a server.
- Creates a new MP4 beside the source, using an `_escaper` suffix. The original file is never overwritten.
- Auto mode prefers H.265/HEVC (`libx265`) and falls back to H.264/AVC (`libx264`) if HEVC cannot start.
- Offers H.265/HEVC and H.264/AVC modes when the corresponding encoder is available.
- Provides 1,200, 2,000, 3,500 and 5,000 kbps video-bitrate presets, progress reporting and cancellation.

### Create torrents

- Creates valid BitTorrent v1 `.torrent` files and matching Magnet URIs.
- Supports both single-file videos and complete multi-file film folders.
- Preserves relative directory structure for the video, subtitles, separate audio, posters, NFO files and other companion files.
- Calculates piece hashes continuously across file boundaries, as required by BitTorrent v1.
- Supports optional HTTP, HTTPS and UDP announce URLs. With no tracker specified, the torrent metadata remains valid and clients can use DHT.

### Verify archive integrity

- Parses BitTorrent v1 metadata and checks the selected source files against the torrent's relative paths, lengths and SHA-1 piece hashes.
- Supports single-file and multi-file torrents, including complete film folders with separate subtitles and audio.
- Reports valid and failed pieces. Verification detects missing or changed data; it does not reconstruct missing pieces.

Escaper prepares torrent metadata. Downloading and seeding are handled by an external torrent client; Escaper is not a P2P downloader.

## Download a self-contained Windows package

The repository keeps the Escaper source code and third-party license notices. The large FFmpeg executables are not stored as ordinary Git files.

To build and publish the one-file distribution ZIP:

1. Open **Actions** in this repository.
2. Select **Build Escaper PC release**.
3. Choose **Run workflow**, enter a version (for example `1.0.0`), and run it from `main`.
4. The Windows runner downloads the pinned FFmpeg 9.1 Essentials archive, verifies its SHA-256 checksum, assembles the package, and publishes `Escaper-PC-with-FFmpeg.zip` as a GitHub Release asset.

The release ZIP contains Escaper, `ffmpeg.exe`, `ffprobe.exe`, the FFmpeg GPLv3 license, and the required notices. No separate FFmpeg installation or PATH setup is required.

## Requirements

- Windows 10 or Windows 11, 64-bit.
- Python 3.10 or newer. The launcher checks for `py -3` or `python`.
- The self-contained release ZIP already contains FFmpeg and FFprobe. Python remains a system requirement.

## Run

1. Extract the complete release ZIP to a normal local folder.
2. Double-click `START-ESCAPER.bat`.
3. The launcher starts the local Python server and opens `http://127.0.0.1:8766/` in your browser.
4. Keep the Escaper server console open while using the application.

Do not open `index.html` directly. The local server provides the native Windows file picker, the FFmpeg job API, ES Modules and Web Workers.

## Local processing and privacy

The local server binds only to `127.0.0.1`. Compression passes a local disk path to a native FFmpeg process. The video is not uploaded to a remote server and is not loaded completely into browser RAM. Torrent generation and integrity verification run locally in a Web Worker.

## Tests

The repository includes tests for native compression job handling and BitTorrent creation, parsing, worker execution and single-/multi-file verification.

Python tests:

```powershell
python -m unittest discover -s tests -v
```

JavaScript tests (Node.js 22 or newer):

```powershell
node --experimental-default-type=module tests/torrent-core.test.mjs
node --experimental-default-type=module tests/torrent-worker.test.mjs
```

## Reconstruction basis

The Android source directory in this repository originally contained its feature README, but not the Android APK or Gradle source project. Escaper PC is therefore a functional PC reconstruction of the documented Escaper features, not a source-level or binary port of the Android application.

## Third-party components and licensing

- **FFmpeg 9.1 / FFprobe**, GyanD Windows x64 Essentials build, are included in the generated distribution ZIP. The supplied build license identifies GNU GPL version 3; the complete license and notices are included in `tools/`.
- The original FFmpeg archive is pinned in the release workflow and verified against SHA-256 before packaging.
- FFmpeg is third-party software and is not proprietary TSMZ code. Preserve the license and notices when redistributing the package.
- No separate open-source license for the complete Escaper application was supplied. Do not infer an MIT, Apache-2.0 or BSD license for the application from a dependency's license.

## Responsible use

Use Escaper only with content you own or are authorized to process, archive or distribute. Users are responsible for complying with copyright and other applicable laws.

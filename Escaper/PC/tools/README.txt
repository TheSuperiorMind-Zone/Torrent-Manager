FFmpeg runtime files are packaged into the Windows release ZIP by:
  .github/workflows/build-escaper-pc-release.yml

The workflow downloads the pinned GyanD FFmpeg 9.1 Essentials Windows x64
archive, verifies its SHA-256, then adds ffmpeg.exe, ffprobe.exe and LICENSE.
The executables are intentionally not stored as ordinary Git blobs.

The resulting self-contained ZIP does not require a separate FFmpeg install.
Python 3.10+ is still required to launch the local Escaper server.

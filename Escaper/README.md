# Escaper

**Escaper — Preserve Every Frame** is an Android application by **The Superior Mind-Zone** for creating smaller video archive copies, generating BitTorrent files, and checking downloaded video integrity.

> © Copyright by The Superior Mind-Zone

## Overview

Escaper creates a separate MP4 output from a selected source video. The original file is kept unchanged and is not overwritten. The app can also create BitTorrent v1 `.torrent` files, generate Magnet URIs, and verify a downloaded video against the torrent's piece hashes.

Escaper is an archiving and torrent-preparation tool, not a full peer-to-peer torrent downloader. Actual downloading and seeding are handled by an external torrent client.

## Features

### Video compression

- Select a source video from the device.
- Create a separate MP4 output without modifying the original.
- Select an encoding mode:
  - **Auto:** prefers H.265/HEVC and falls back to H.264/AVC if HEVC cannot start.
  - **H.265/HEVC:** requires a compatible encoder on the device.
  - **H.264/AVC:** offers wider device compatibility.
- Choose a bitrate preset: 1,200, 2,000, 3,500, or 5,000 kbps.
- Actual size and quality depend on the input video, encoding settings, and the encoder available on the device.

### Background processing

- Compression runs through an Android Foreground Service and can continue when the app is in the background, subject to Android and manufacturer power-management restrictions.
- A system notification displays progress.
- The task can be cancelled through the notification.
- The original video remains untouched if processing fails or is cancelled.

### Torrent creation

- Generate a BitTorrent v1 `.torrent` file for an exported video.
- Generate a Magnet URI from the torrent metadata.
- Copy the Magnet URI or open it in an external torrent client.
- Torrent downloading and seeding are not performed by Escaper itself.

### Integrity verification

- Select a `.torrent` file and its corresponding downloaded video.
- Verify the data piece by piece using SHA-1.
- View torrent metadata, the info hash, and verification results.
- Verification can detect missing or changed data; it does not recreate pieces that have not been downloaded.

### Languages

- Follow the Android system language.
- Vietnamese.
- English.
- Simplified Chinese.

## Quick start

### Compress a video

1. Open Escaper and select a source video.
2. Choose Auto, H.265/HEVC, or H.264/AVC.
3. Choose a bitrate preset.
4. Start compression.
5. Monitor progress in the app or Android notification.
6. Find the new MP4 output in the app's output location. The source file is not overwritten.

### Create a torrent

1. Select the torrent-creation function for the exported video.
2. Choose where to save the `.torrent` file.
3. Copy the Magnet URI or open it with an external torrent client.

### Verify a download

1. Choose the matching `.torrent` file.
2. Choose the downloaded video.
3. Start verification and review the piece-check results.

## Requirements

| Property | Value |
|---|---|
| App name | Escaper |
| Package ID | `com.thesuperiormindzone.videotorrentarchive` |
| App version | 1.4.1 |
| Version code | 141 |
| Minimum Android | API 24 (Android 7.0) |
| Target SDK | 35 |
| Video output | MP4 |
| Codecs | H.265/HEVC or H.264/AVC, subject to device encoder support |
| Torrent format | BitTorrent v1 and Magnet URI |
| Verification | SHA-1 piece verification |

## Notes and limitations

- Not all devices provide a working H.265/HEVC encoder. Use Auto or H.264/AVC if HEVC encoding fails.
- Compression does not guarantee that every output will be smaller than its source.
- Android and manufacturer-specific battery management can stop or restrict background processing.
- Keep enough free storage for the original and the new MP4 at the same time.
- The supplied APK does not declare Android's `INTERNET` permission. Torrent creation and Magnet URI generation are local operations; network downloading and seeding are handled by the external torrent client.

## Copyright and lawful use

Use Escaper only with videos you own or are authorized to process, archive, or distribute. Users are responsible for complying with copyright and other applicable laws.

## Third-party components

The inspected APK contains AndroidX Media3/Transformer and related AndroidX components, which are distributed under Apache License 2.0. Upstream license: <https://github.com/androidx/media/blob/release/LICENSE>.

The exact dependency versions and complete transitive license notices must be checked against the original Gradle project. The Gradle source project was not included in the supplied release package. No separate open-source license for the complete Escaper app was supplied.

## Download

The APK is intended to be attached to a GitHub Release. See the repository's [Releases page](https://github.com/TheSuperiorMind-Zone/Tools-mod-AC-Rogue-only-for-ChatGPT/releases).

---

**© Copyright by The Superior Mind-Zone**

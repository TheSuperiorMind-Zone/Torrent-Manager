# Mystery Gift Lucky

**Mystery Gift Lucky** is an Android application for downloading selected video files from BitTorrent sources. It accepts Magnet URIs, local `.torrent` files, and HTTPS URLs that point directly to a `.torrent` file.

> © Copyright by The Superior Mind-Zone

## Overview

A torrent may contain many files even when the user only needs one or two videos. Mystery Gift Lucky reads the torrent metadata, lists its files, and allows the user to select individual videos for download instead of requesting the entire file set.

The app is not a torrent search engine and does not include a built-in video catalogue. Users provide their own torrent sources.

## Features

### Open a torrent source

Supported sources:

- Magnet URI pasted into the app or opened from another app.
- A local `.torrent` file selected from device storage.
- A torrent file shared from another Android app.
- An HTTPS URL pointing directly to a `.torrent` file.
- A Magnet URI received through Android text sharing.

**URL and metadata limits:**

- Only HTTPS torrent URLs are accepted; HTTP URLs are not supported.
- Torrent metadata files larger than 64 MB are rejected.

### Select individual videos

- Read and display the file list from torrent metadata.
- Filter entries by filename or folder.
- Select one or more video files.
- Select the currently displayed video entries.
- Selected videos receive download priority; unselected files are skipped.
- The supplied APK recognizes common video formats including MP4, MOV, WebM, MKV, and AVI.

BitTorrent transfers data in pieces. A small amount of additional data around file boundaries may be required even when only selected files are requested.

### Background downloads

- Keep transfers running through an Android Foreground Service.
- Display download status through a system notification.
- Pause and resume active tasks.
- Stop a download task.
- Report torrent-engine and transfer errors.

Background execution remains subject to Android notification permissions, power-management settings, and manufacturer-specific process management.

### Transfer monitoring

The app can display:

- Download speed.
- Upload speed.
- Session data transferred.
- Torrent engine status.
- Metadata and file-list status.
- Storage warnings.

### Export completed videos

- Completed downloads are stored in the app-specific download area.
- Use **Export Completed Files** to copy completed files to a location selected through Android's document picker.

## Quick start

### Download from a Magnet URI

1. Open Mystery Gift Lucky.
2. Paste a Magnet URI or open one from another app.
3. Wait for the torrent metadata and file list to load.
4. Select the videos you want.
5. Start the download.
6. Monitor progress in the app or system notification.
7. Export completed videos using **Export Completed Files**.

### Download from a local torrent file

1. Choose **Choose Torrent**.
2. Select a `.torrent` file.
3. Wait for its metadata to load.
4. Select video files and start the download.

### Download from an HTTPS URL

1. Paste an HTTPS URL that points directly to a `.torrent` file.
2. Wait for the file to be retrieved and parsed.
3. Select the videos you want to download.

## Requirements

| Property | Value |
|---|---|
| App name | Mystery Gift Lucky |
| Package ID | `com.mentor.torrentbox` |
| App version | 1.2 |
| Version code | 3 |
| Minimum Android | API 28 (Android 9) |
| Target SDK | 34 |
| Input | Magnet URI, local `.torrent`, HTTPS torrent URL |
| Torrent engine | libtorrent4j / native libtorrent |
| APK native ABIs | `armeabi-v7a`, `arm64-v8a` |
| Maximum accepted torrent metadata size | 64 MB |

## Storage and network privacy

Downloads are kept in the app-specific storage area until exported. Android's document picker is used to choose the export destination.

BitTorrent is peer-to-peer networking. During transfers, the device connects to peers and trackers associated with a torrent. Network addresses and connection information may be visible to other participants as part of normal protocol operation.

An Internet connection and reachable peers or metadata sources are required. A Magnet URI may fail to load if no peer can provide the torrent metadata.

## Known limitations

- Torrent URLs must use HTTPS.
- Torrent metadata larger than 64 MB is rejected.
- Only selected files receive download priority, but piece boundaries may result in some additional data transfer.
- Background execution can be interrupted by Android or manufacturer battery-management features.
- The supplied APK contains ARMv7 and ARM64 native libraries. It is not confirmed for x86 devices or emulators.
- The app does not assess whether torrent content is lawful, safe, or trustworthy.

## Copyright and lawful use

Use Mystery Gift Lucky only to download content you own or are authorized to access. Users are responsible for the torrent sources they provide and for complying with copyright and other applicable laws.

## Third-party components

The inspected APK contains:

- **libtorrent4j** — Java/SWIG interface for libtorrent; upstream license: MIT. <https://github.com/aldenml/libtorrent4j/blob/master/LICENSE.md>
- **libtorrent** — C++ BitTorrent library; upstream project and BSD-style license information: <https://github.com/arvidn/libtorrent>
- **AndroidX DocumentFile** — AndroidX component distributed under Apache License 2.0. <https://github.com/androidx/androidx>

Exact dependency versions and all transitive notices must be confirmed against the original build project. The supplied package did not include Gradle sources or a dependency lockfile. No separate open-source license for the complete Mystery Gift Lucky app was supplied.

## Download

The APK is intended to be attached to a GitHub Release. See the repository's [Releases page](https://github.com/TheSuperiorMind-Zone/Tools-mod-AC-Rogue-only-for-ChatGPT/releases).

---

**© Copyright by The Superior Mind-Zone**

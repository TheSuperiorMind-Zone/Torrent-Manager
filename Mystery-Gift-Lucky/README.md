# Mystery Gift Lucky

**Mystery Gift Lucky** is an Android application by **The Superior Mind-Zone** for downloading selected video files from BitTorrent sources.

> © Copyright by The Superior Mind-Zone

## Android source and build

The Android project is now included in this directory. It is a **functional source reconstruction** based on the documented feature set because the original Gradle project, original APK binary and original signing key were not present in the repository.

- Android application ID: `com.mentor.torrentbox`
- Version: `1.3.0` (version code `4`)
- Minimum Android: API 28 (Android 9)
- Target SDK: API 34
- Native ABIs: `armeabi-v7a`, `arm64-v8a`
- Language: Java 17
- Torrent engine: libtorrent4j `2.1.0-39`

### Build locally

Open this directory in Android Studio, or use Gradle 8.13 with JDK 17 and Android SDK Platform 35:

```bash
gradle --no-daemon :app:assembleDebug
```

The debug APK is written to:

`app/build/outputs/apk/debug/app-debug.apk`

The debug build uses Android's debug signing key. It is intended for installation and testing, not as a signed update to the historical 1.2 APK. Android may require uninstalling the previous APK before installing this build; back up its data first.

### Build with GitHub Actions

1. Open the repository's **Actions** tab.
2. Select **Build Mystery Gift Lucky Android APK**.
3. Choose **Run workflow** and enter a version (default `1.3.0`).
4. Download the APK and SHA-256 file from the workflow artifact or prerelease.

The workflow verifies the package ID, minimum/target SDK, APK signature and the ARMv7/ARM64 native libraries before publishing.

## Overview

A torrent may contain many files even when the user only needs one or two videos. Mystery Gift Lucky reads the torrent metadata, lists supported video files, and allows the user to select individual videos for download instead of requesting the entire file set.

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

- Read and display supported video entries from torrent metadata.
- Filter entries by filename or folder.
- Select one or more video files.
- Select or deselect the currently filtered entries.
- Selected videos receive download priority; unselected files are assigned the ignore priority.
- Supported filename extensions include MP4, MOV, WebM, MKV, AVI, M4V, TS, MPEG, MPG, 3GP, WMV and FLV.

BitTorrent transfers data in pieces. A small amount of additional data around file boundaries may be required even when only selected files are requested.

### Background downloads

- Keep transfers running through an Android Foreground Service.
- Display download status through a system notification.
- Pause and resume active tasks.
- Stop a download task.
- Report torrent-engine, metadata and transfer errors.

Background execution remains subject to Android notification permissions, power-management settings, and manufacturer-specific process management.

### Transfer monitoring

The app displays selected-file progress, download speed and connected-peer count.

### Export completed videos

- Completed downloads are stored in the app-specific download area.
- Use **Export completed videos** to copy completed selected videos to a destination chosen through Android's document picker.
- Relative folder paths inside the torrent are preserved during export.

## Quick start

### Download from a Magnet URI

1. Open Mystery Gift Lucky.
2. Paste a Magnet URI or open one from another app.
3. Wait for the torrent metadata and video file list to load.
4. Select the videos you want.
5. Start the download.
6. Monitor progress in the app or system notification.
7. Export completed videos using **Export completed videos**.

### Download from a local torrent file

1. Choose **Choose .torrent**.
2. Select a `.torrent` file.
3. Wait for its metadata to load.
4. Select video files and start the download.

### Download from an HTTPS URL

1. Paste an HTTPS URL that points directly to a `.torrent` file.
2. Wait for the file to be retrieved and parsed.
3. Select the videos you want to download.

## Storage and network privacy

Downloads are kept in the app-specific external Downloads area, with an app-internal fallback if external app storage is unavailable. Android's document picker is used to choose the export destination.

BitTorrent is peer-to-peer networking. During transfers, the device connects to peers and trackers associated with a torrent. Network addresses and connection information may be visible to other participants as part of normal protocol operation.

An Internet connection and reachable peers or metadata sources are required. A Magnet URI may fail to load if no peer can provide the torrent metadata.

## Known limitations

- Torrent URLs must use HTTPS.
- Torrent metadata larger than 64 MB is rejected.
- Only selected video files receive download priority, but piece boundaries may result in some additional data transfer.
- Background execution can be interrupted by Android or manufacturer battery-management features.
- The APK includes ARMv7 and ARM64 native libraries. x86 devices and emulators are not included.
- This reconstruction does not preserve the original APK's signing identity or its existing application data.
- The app does not assess whether torrent content is lawful, safe, or trustworthy.

## Third-party components

- **libtorrent4j 2.1.0-39** — Java/SWIG interface and Android native bindings, MIT License. <https://github.com/aldenml/libtorrent4j>
- **libtorrent** — C++ BitTorrent engine; upstream BSD-style license information. <https://github.com/arvidn/libtorrent>
- **AndroidX Core 1.15.0** — Apache License 2.0. <https://developer.android.com/jetpack/androidx>
- **AndroidX DocumentFile 1.0.1** — Apache License 2.0. <https://developer.android.com/jetpack/androidx>

See the repository's [third-party notices](../THIRD_PARTY_NOTICES.md). Preserve upstream license texts and notices when redistributing the APK.

## Copyright and lawful use

Use Mystery Gift Lucky only to download content you own or are authorized to access. Users are responsible for the torrent sources they provide and for complying with copyright and other applicable laws.

---

**© Copyright by The Superior Mind-Zone**

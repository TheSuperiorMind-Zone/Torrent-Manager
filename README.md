# Torrent Manager

**Torrent Manager** is a toolkit by **The Superior Mind-Zone** for video archiving and selected BitTorrent workflows. The repository contains Android and Windows PC editions of Escaper and Mystery Gift Lucky.

> © The Superior Mind-Zone

## Applications

| Application | Version | Platform | Purpose |
|---|---:|---|---|
| [Escaper — Android](Escaper/README.md#android-edition) | 1.4.1 | Android 7.0 / API 24+ | Create a smaller MP4 archive copy, generate BitTorrent v1 torrents and Magnet URIs, and verify file pieces. |
| [Escaper — PC](Escaper/PC/README.md) | 1.0.0 | Windows 10/11 x64 | Native FFmpeg video compression, single-/multi-file torrent creation, and SHA-1 integrity verification. |
| [Mystery Gift Lucky — PC](Mystery-Gift-Lucky/PC/README.md) | 1.0.0 | Windows 10/11 x64 | Selective BitTorrent video downloads using Magnet URIs, .torrent files, and aria2. |
| [Mystery Gift Lucky — Android](Mystery-Gift-Lucky/README.md) | 1.3.0 | Android 9 / API 28+ | Open Magnet URIs or torrent files, select individual videos from a multi-file torrent, and download them. |

The apps are independent. Escaper prepares archive copies and torrent metadata. Mystery Gift Lucky downloads selected files from a torrent source.

## Downloads

### Escaper PC

[Download Escaper-PC-with-FFmpeg.zip](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/download/escaper-pc-vpc-build-1/Escaper-PC-with-FFmpeg.zip) from the [Escaper PC release](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/tag/escaper-pc-vpc-build-1). It includes FFmpeg 9.1, FFprobe and their GPLv3 license notices. Python 3.10+ is required; no separate FFmpeg installation is needed.

### Mystery Gift Lucky PC

[Download Mystery-Gift-Lucky-PC-1.0.0.zip](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/download/mystery-gift-lucky-pc-v1.0.0/Mystery-Gift-Lucky-PC-1.0.0.zip) and its [SHA-256 file](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/download/mystery-gift-lucky-pc-v1.0.0/Mystery-Gift-Lucky-PC-1.0.0-SHA256.txt) from the [public Mystery Gift Lucky PC 1.0.0 release](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/tag/mystery-gift-lucky-pc-v1.0.0). The Windows ZIP includes aria2 1.37.0, its GPL license and corresponding upstream source archive. Requires Windows 10/11 x64 and Python 3.10+; run `START-MYSTERY-GIFT-LUCKY.bat` after extracting.

### Mystery Gift Lucky Android

[Download Mystery-Gift-Lucky-1.3.0-debug.apk](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/download/mystery-gift-lucky-v1.3.0/Mystery-Gift-Lucky-1.3.0-debug.apk) and its [SHA-256 file](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/download/mystery-gift-lucky-v1.3.0/Mystery-Gift-Lucky-1.3.0-SHA256SUMS.txt) from the [Mystery Gift Lucky 1.3.0 prerelease](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/tag/mystery-gift-lucky-v1.3.0).

**Signing notice:** this is a debug-signed build from the reconstructed source project. The original 1.2 signing key was not present, so this APK is not guaranteed to install as an in-place update over the historical APK. Back up app data before uninstalling an older build.

### Escaper Android

The historical Escaper 1.4.1 APK is not rebuilt by the PC release workflow. See the repository's [Releases page](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases) for any previously published Android package.

## Compatibility

- **Escaper Android:** Android 7.0 (API 24) or later.
- **Escaper PC:** Windows 10/11 x64 and Python 3.10 or later. The release ZIP includes Windows x64 FFmpeg/FFprobe binaries.
- **Mystery Gift Lucky PC:** Windows 10/11 x64 and Python 3.10+; the self-contained ZIP includes aria2 1.37.0, its license and corresponding source archive.
- **Mystery Gift Lucky Android:** Android 9 (API 28) or later; the new APK contains ARMv7 and ARM64 native libraries.
- Actual codec support, background-task behavior, storage availability, trackers, peers, and network conditions depend on the device and environment.

## Repository contents

- `Escaper/README.md` — Android Escaper guide and PC edition entry point.
- `Escaper/PC/` — Windows PC source, interface, local server, torrent modules, tests and build documentation.
- `.github/workflows/build-escaper-pc-release.yml` — builds the self-contained Windows ZIP and publishes a GitHub Release.
- `Mystery-Gift-Lucky/PC/` — Windows interface, local Python controller, aria2 integration, anti-analysis resource, tests and packaging notes.
- `Mystery-Gift-Lucky/` — Android Java/Gradle source reconstruction, manifest, service, UI and build documentation.
- `.github/workflows/build-mystery-gift-lucky-pc.yml` — tests and packages the Windows PC edition; it does not build APKs.
- `.github/workflows/build-mystery-gift-lucky.yml` — compiles, verifies and publishes the Mystery Gift Lucky Android APK.
- `THIRD_PARTY_NOTICES.md` — third-party component and license references.
- `SHA256SUMS.txt` — historical checksums for the Android APKs supplied with the earlier documentation package; the 1.3.0 APK has a separate checksum asset attached to its release.
- `docs/` — release notes and publication checklist.

## Source-code availability

The original Android Gradle source projects and signing key were not included in the historical Android package. The current Mystery Gift Lucky 1.3.0 project is a functional source reconstruction based on the documented behavior; it is not a source-level continuation of the historical 1.2 binary. Escaper PC is also a functional reconstruction of the documented Escaper features, not a source-level or binary port of the Android application. The historical Escaper Android source project remains unavailable.

## Licensing

The supplied copyright statement is:

`© Copyright by The Superior Mind-Zone`

No separate open-source license for the complete Escaper or Mystery Gift Lucky applications was supplied. Do not infer an MIT, Apache-2.0, or BSD license for those apps from the licenses of their dependencies. The Escaper PC release bundles FFmpeg under GNU GPLv3; the Android Mystery Gift Lucky build uses libtorrent4j and AndroidX components under their upstream licenses. See [Third-party notices](THIRD_PARTY_NOTICES.md) and [Escaper PC licensing](Escaper/PC/README.md#third-party-components-and-licensing).

## Responsible use

Users are responsible for ensuring they have the rights to archive, create torrents for, share, or download the content they use. BitTorrent is a peer-to-peer protocol; connection information and network addresses may be visible to other participants. These applications do not determine whether a torrent or its contents are lawful, safe, or reliable.

## Bug reports

Open an Issue and include the app name, app version, operating system or Android version, device model where relevant, and reproducible steps. Do not attach copyrighted video content or private torrent data unless you have permission to share it.

---

**© The Superior Mind-Zone**
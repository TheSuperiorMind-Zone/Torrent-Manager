# Torrent Manager

**Torrent Manager** is a toolkit by **The Superior Mind-Zone** for video archiving and selected BitTorrent workflows. The repository contains two Android applications and a Windows PC edition of Escaper.

> © The Superior Mind-Zone

## Applications

| Application | Version | Platform | Purpose |
|---|---:|---|---|
| [Escaper — Android](Escaper/README.md#android-edition) | 1.4.1 | Android 7.0 / API 24+ | Create a smaller MP4 archive copy, generate BitTorrent v1 torrents and Magnet URIs, and verify file pieces. |
| [Escaper — PC](Escaper/PC/README.md) | 1.0.0 | Windows 10/11 x64 | Native FFmpeg video compression, single-/multi-file torrent creation, and SHA-1 integrity verification. |
| [Mystery Gift Lucky](Mystery-Gift-Lucky/README.md) | 1.2 | Android 9 / API 28+ | Open Magnet URIs or torrent files, select individual videos from a multi-file torrent, and download them. |

The apps are independent. Escaper prepares archive copies and torrent metadata. Mystery Gift Lucky downloads selected files from a torrent source.

## Downloads

### Escaper PC

A self-contained Windows ZIP is built and published through GitHub Actions:

1. Open **Actions**.
2. Select **Build Escaper PC release**.
3. Choose **Run workflow** on `main` and enter a version such as `1.0.0`.
4. Download `Escaper-PC-with-FFmpeg.zip` from the generated GitHub Release.

The package includes FFmpeg 9.1, FFprobe and their GPLv3 license notices. Python 3.10+ is required; no separate FFmpeg installation is needed.

### Android APKs

The Android APKs are intended to be attached as separate assets to a GitHub Release:

- `Escaper.apk`
- `Mystery Gift Lucky.apk`
- `SHA256SUMS.txt`

See this repository's [Releases page](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases). Until the Android APK assets are attached there, the Android folders should be treated as documentation and release metadata only.

## Compatibility

- **Escaper Android:** Android 7.0 (API 24) or later.
- **Escaper PC:** Windows 10/11 x64 and Python 3.10 or later. The release ZIP includes the Windows x64 FFmpeg/FFprobe binaries.
- **Mystery Gift Lucky:** Android 9 (API 28) or later; the supplied APK contains ARMv7 and ARM64 native libraries.
- Actual codec support, background-task behavior, storage availability, trackers, peers, and network conditions depend on the device and environment.

## Repository contents

- `Escaper/README.md` — Android Escaper guide and PC edition entry point.
- `Escaper/PC/` — Windows PC source, interface, local server, torrent modules, tests and build documentation.
- `.github/workflows/build-escaper-pc-release.yml` — builds the self-contained Windows ZIP and publishes a GitHub Release.
- `Mystery-Gift-Lucky/README.md` — Mystery Gift Lucky user guide.
- `THIRD_PARTY_NOTICES.md` — third-party component and license references.
- `SHA256SUMS.txt` — SHA-256 checksums for the supplied Android APKs.
- `docs/` — release notes and publication checklist.

## Source-code availability

The original Android Gradle source projects were not included in the supplied Android package. Escaper PC source code is included in `Escaper/PC`; it is a functional PC reconstruction of the documented Escaper features, not a source-level or binary port of the Android app.

## Licensing

The supplied copyright statement is:

`© Copyright by The Superior Mind-Zone`

No separate open-source license for the complete Escaper or Mystery Gift Lucky applications was supplied. Do not infer an MIT, Apache-2.0, or BSD license for those apps from the licenses of their dependencies. The Escaper PC release bundles FFmpeg under GNU GPLv3; the full license and third-party notices are included in the ZIP. See [Third-party notices](THIRD_PARTY_NOTICES.md) and [Escaper PC licensing](Escaper/PC/README.md#third-party-components-and-licensing).

## Responsible use

Users are responsible for ensuring they have the rights to archive, create torrents for, share, or download the content they use. BitTorrent is a peer-to-peer protocol; connection information and network addresses may be visible to other participants. These applications do not determine whether a torrent or its contents are lawful, safe, or reliable.

## Bug reports

Open an Issue and include the app name, app version, operating system or Android version, device model where relevant, and reproducible steps. Do not attach copyrighted video content or private torrent data unless you have permission to share it.

---

**© The Superior Mind-Zone**
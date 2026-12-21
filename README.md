# Torrent Manager

**Torrent Manager** is a two-app Android toolkit published by **The Superior Mind-Zone** for video archiving and selected BitTorrent downloads.

> © Copyright by The Superior Mind-Zone

## Applications

| App | Version | Role | Minimum Android |
|---|---:|---|---:|
| [Escaper](Escaper/README.md) | 1.4.1 | Create a smaller MP4 archive copy, generate BitTorrent v1 torrent files and Magnet URIs, and verify file pieces. | Android 7.0 / API 24 |
| [Mystery Gift Lucky](Mystery-Gift-Lucky/README.md) | 1.2 | Open Magnet URIs or torrent files, select individual videos from a multi-file torrent, and download them. | Android 9 / API 28 |

The apps are independent. Escaper prepares video archive copies and torrent metadata. Mystery Gift Lucky downloads selected files from a torrent source.

## Downloads

The APKs are intended to be attached as separate assets to a GitHub Release:

- `Escaper.apk`
- `Mystery Gift Lucky.apk`
- `SHA256SUMS.txt`

See the [Releases page](https://github.com/TheSuperiorMind-Zone/Tools-mod-AC-Rogue-only-for-ChatGPT/releases). Until the APK files are attached there, the repository should be treated as documentation and release metadata only.

## Compatibility

- **Escaper:** Android 7.0 (API 24) or later.
- **Mystery Gift Lucky:** Android 9 (API 28) or later; the supplied APK contains ARMv7 and ARM64 native libraries.
- Actual codec support, background-task behavior, storage availability, trackers, peers, and network conditions depend on the device and environment.

## Repository contents

- `Escaper/README.md` — Escaper user guide.
- `Mystery-Gift-Lucky/README.md` — Mystery Gift Lucky user guide.
- `THIRD_PARTY_NOTICES.md` — third-party component and license references.
- `SHA256SUMS.txt` — SHA-256 checksums for the supplied APKs.
- `docs/` — release notes and publication checklist.

## Source-code availability

This is an **APK distribution and documentation repository**. The supplied package contained the APK binaries and copyright notice, but not the original Gradle source projects. This repository therefore does not claim to provide source code or reproducible build instructions.

## Licensing

The supplied copyright statement is:

`© Copyright by The Superior Mind-Zone`

No separate open-source license for the complete Escaper or Mystery Gift Lucky applications was supplied. Do not infer an MIT, Apache-2.0, or BSD license for the apps from the licenses of their dependencies. See [Third-party notices](THIRD_PARTY_NOTICES.md).

## Responsible use

Users are responsible for ensuring they have the rights to archive, create torrents for, share, or download the content they use. BitTorrent is a peer-to-peer protocol; connection information and network addresses may be visible to other participants. These applications do not determine whether a torrent or its contents are lawful, safe, or reliable.

## Bug reports

Open an Issue and include the app name, app version, Android version, device model, and reproducible steps. Do not attach copyrighted video content or private torrent data unless you have permission to share it.

---

**© Copyright by The Superior Mind-Zone**

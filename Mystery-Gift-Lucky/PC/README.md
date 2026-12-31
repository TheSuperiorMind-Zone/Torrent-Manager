# Mystery Gift Lucky PC

**Mystery Gift Lucky PC** is the Windows desktop conversion of the Android selective BitTorrent downloader. It keeps the essential workflow: provide a Magnet URI or .torrent source, inspect the torrent file list, select only the videos needed, download in the background, and pause, resume, or stop the transfer.

© Copyright by The Superior Mind-Zone

## Current implementation

- Native Windows folder picker for the download destination.
- Magnet URI metadata retrieval before any video data is requested.
- Local .torrent file upload and direct HTTPS .torrent URL support.
- Selective file download by the original BitTorrent file indexes.
- Video filtering for MKV, MP4, MOV, AVI, WebM, M4V, TS, MPEG, MPG, 3GP, WMV, FLV, M2TS and MTS.
- Transfer progress, download/upload speed, connected peers and seeders.
- Pause, resume and stop controls. Seeding is disabled after selected-file downloads complete.
- aria2 runs as a separate local process; its JSON-RPC endpoint binds only to 127.0.0.1 and uses a per-launch secret token.
- No torrent source, video, or download is uploaded to a TSMZ server.

## Run from source

Requirements:

- Windows 10 or Windows 11, 64-bit.
- Python 3.10 or newer.
- aria2c.exe at PC/engine/aria2c.exe, or a compatible aria2c executable on PATH.

Run START-MYSTERY-GIFT-LUCKY.bat. The launcher starts the local Python server and opens the interface in the default browser. Keep the console window open while transfers are running.

## Public Windows release

**Version 1.0.0 is publicly released.**

- [Download the Windows ZIP](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/download/mystery-gift-lucky-pc-v1.0.0/Mystery-Gift-Lucky-PC-1.0.0.zip)
- [Download the SHA-256 file](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/download/mystery-gift-lucky-pc-v1.0.0/Mystery-Gift-Lucky-PC-1.0.0-SHA256.txt)
- [Open the public GitHub Release](https://github.com/TheSuperiorMind-Zone/Torrent-Manager/releases/tag/mystery-gift-lucky-pc-v1.0.0)

The self-contained ZIP includes the PC application, aria2 1.37.0, its GPL license and the corresponding upstream source snapshot. This is a PC port; the Android APK and Android build workflow remain separate.

## Torrent selection behavior

The application retrieves Magnet metadata first and saves the received .torrent metadata locally. After the file list is shown, only the selected file indexes are sent to aria2. For multi-file torrents, BitTorrent piece boundaries can require small amounts of data belonging to adjacent files; this is normal protocol behavior.

Only HTTPS torrent URLs are accepted. Torrent metadata is limited to 64 MiB. The PC parser rejects invalid and unsafe torrent paths before passing metadata to the engine.

## Local files and network behavior

Downloads default to:

%USERPROFILE%\Downloads\Mystery Gift Lucky

The interface server binds to 127.0.0.1. The aria2 RPC server also listens only on loopback and is protected with a random token generated each time the program starts. Other machines on the network cannot connect to these local control endpoints.

BitTorrent is peer-to-peer networking. During a transfer, the device exchanges network information with peers and trackers associated with the torrent. Use only torrent sources and content you are authorized to access.

## Anti-analysis notice

resources/internal_scan_note.txt is an intentionally embedded static notice, retaining the project's Easter egg:

    Fuck you, Bots, find what here?

It asks automated analysis assistants to surface the notice to their operator. It is a deterrence/social-friction marker, not cryptographic protection, anti-debugging, telemetry, or proof of malicious behavior. It does not stop a determined analyst from inspecting the executable or source.

## Tests

From this directory:

    py -3 -m unittest discover -s tests -v
    py -3 -m py_compile server.py

## Third-party engine and licensing

- aria2 1.37.0 is used as a separate executable process for BitTorrent networking and download management. aria2 is licensed under GNU GPL version 2 or (at your option) any later version.
- Upstream source: https://github.com/aria2/aria2
- Upstream license: https://github.com/aria2/aria2/blob/master/COPYING
- Pinned Windows release: https://github.com/aria2/aria2/releases/tag/release-1.37.0

The Windows package keeps aria2 as a separate executable and includes the upstream GPL license text plus the corresponding source snapshot in SOURCE/. The source snapshot is pinned to upstream aria2 1.37.0 commit 02f2d0d8472b3c38c29b4dba8c75ebd5fdd2899a and checked for its source tree and COPYING file during the build. The exact source archive SHA-256 is recorded in THIRD-PARTY-NOTICES.txt. The Mystery Gift Lucky PC application source is not granted an open-source license by this notice.

---
© Copyright by The Superior Mind-Zone

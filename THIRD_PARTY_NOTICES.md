# Third-Party Notices

This file records third-party components identified in the Android packages and the current source projects. It is a practical notice, not a complete software bill of materials or legal audit. Preserve upstream license texts and notices when redistributing the applications.

## Escaper

### Android edition

- **AndroidX Media3 / Transformer and related AndroidX components** — Apache License 2.0. Upstream license: <https://github.com/androidx/media/blob/release/LICENSE>.

### PC edition

- **FFmpeg / FFprobe 9.1 Essentials Windows x64 build** — GNU General Public License version 3 as supplied with the selected GyanD build. The self-contained Windows release ZIP includes the upstream LICENSE file and build notice. The binaries are downloaded and SHA-256 verified during the GitHub Actions release build.
- FFmpeg is third-party software and is not proprietary TSMZ code.

## Mystery Gift Lucky PC edition

- **aria2 1.37.0** — separate BitTorrent engine process, licensed under GNU GPL version 2 or (at your option) any later version. The Windows distribution includes the unmodified executable, upstream COPYING text, and the corresponding source snapshot in `Mystery-Gift-Lucky/PC/SOURCE/aria2-1.37.0-source.tar.gz`.
- The source snapshot is pinned to upstream release commit `02f2d0d8472b3c38c29b4dba8c75ebd5fdd2899a`. The build checks the source archive structure and confirms that the upstream `COPYING` file is present. The archive's SHA-256 is recorded in the package's `THIRD-PARTY-NOTICES.txt`.

## Mystery Gift Lucky Android edition 1.3.0

The reconstructed Gradle project declares:

- **libtorrent4j 2.1.0-39** — Java/SWIG interface to libtorrent; MIT License. Upstream source and license: <https://github.com/aldenml/libtorrent4j> and <https://github.com/aldenml/libtorrent4j/blob/master/LICENSE.md>.
- **libtorrent** — native BitTorrent engine bundled by the libtorrent4j Android ABI artifacts. Upstream project and BSD-style license information: <https://github.com/arvidn/libtorrent>.
- **AndroidX Core 1.15.0** — Apache License 2.0. Upstream project: <https://github.com/androidx/androidx>.
- **AndroidX DocumentFile 1.0.1** — Apache License 2.0. Upstream project: <https://github.com/androidx/androidx>.

The release is built for `armeabi-v7a` and `arm64-v8a`. The APK contains the native libraries supplied by the upstream Maven artifacts; no native engine source is claimed to be authored by TSMZ.

## Audit status and reconstruction note

The historical Android package supplied for the original documentation did not include the Gradle source project, dependency lockfiles, original signing key, or a complete third-party license directory. Mystery Gift Lucky 1.3.0 is therefore built from a new source reconstruction of the documented feature set; it is not a reproducible rebuild of the historical 1.2 APK. The debug signing certificate is different from the historical key.

Exact transitive native library contents and all notices packaged in upstream artifacts should be checked again before making a production-signed commercial distribution. Do not describe this file as an exhaustive software bill of materials.

## Application copyright

The supplied copyright statement is:

`© Copyright by The Superior Mind-Zone`

No separate open-source license for the complete Escaper or Mystery Gift Lucky applications was supplied. Do not infer an MIT, Apache-2.0, or BSD license for either application from the licenses of individual dependencies.

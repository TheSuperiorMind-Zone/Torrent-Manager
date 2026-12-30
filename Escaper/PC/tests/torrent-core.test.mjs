import assert from 'node:assert/strict';
import { createTorrent, parseTorrent, verifyTorrentData } from '../torrent-core.js';

class TestFile extends Blob {
  constructor(data, name, webkitRelativePath = '') {
    super([data]);
    this.name = name;
    this.webkitRelativePath = webkitRelativePath;
  }
}

const movieBytes = new Uint8Array(10_000).map((_, i) => i % 251);
const audioBytes = new Uint8Array(22_000).map((_, i) => (i * 7) % 253);
const subtitleBytes = new TextEncoder().encode('Phụ đề tiếng Việt — Xin chào');

// Single-file torrent round-trip.
const singleFile = new TestFile(movieBytes, 'film.mkv');
const singleTorrent = await createTorrent([singleFile], {
  pieceLength: 16 * 1024,
  trackers: ['https://tracker.example/announce'],
  comment: 'Single-file test archive',
});
const singleMeta = parseTorrent(singleTorrent.bytes);
assert.equal(singleMeta.isMulti, false);
assert.equal(singleMeta.infoHash, singleTorrent.infoHash);
assert.equal(singleMeta.totalLength, movieBytes.length);
assert.equal((await verifyTorrentData(singleMeta, [singleFile])).failed, 0);

// Edited data must fail verification.
const changedFile = new TestFile(new Uint8Array(movieBytes.length).fill(7), 'film.mkv');
assert.ok((await verifyTorrentData(singleMeta, [changedFile])).failed > 0);

// Multi-file torrent: piece hashes must continue across file boundaries.
const archiveFiles = [
  new TestFile(movieBytes, 'film.mkv', 'Film Archive/film.mkv'),
  new TestFile(audioBytes, 'vi.flac', 'Film Archive/Audio/vi.flac'),
  new TestFile(subtitleBytes, 'vi.srt', 'Film Archive/Subtitles/vi.srt'),
];
const multiTorrent = await createTorrent(archiveFiles, {
  rootName: 'Film Archive',
  pieceLength: 16 * 1024,
  trackers: ['udp://tracker.example:6969/announce', 'https://tracker.example/announce'],
  comment: 'Vietnamese translated film archive',
});
const multiMeta = parseTorrent(multiTorrent.bytes);
assert.equal(multiMeta.isMulti, true);
assert.equal(multiMeta.files.length, 3);
assert.equal(multiMeta.infoHash, multiTorrent.infoHash);
assert.equal(multiMeta.pieceCount, Math.ceil(multiMeta.totalLength / multiMeta.pieceLength));
const verified = await verifyTorrentData(multiMeta, archiveFiles);
assert.equal(verified.failed, 0);
assert.equal(verified.filesVerified, 3);

// Missing files and invalid tracker schemes must be rejected.
await assert.rejects(() => verifyTorrentData(multiMeta, archiveFiles.slice(0, 2)), /Missing file/);
await assert.rejects(() => createTorrent([singleFile], { trackers: ['ftp://tracker.example/announce'] }), /HTTP, HTTPS or UDP/);

console.log('Escaper torrent-core tests: PASS');
console.log(`Single-file: ${singleMeta.pieceCount} piece(s), info hash ${singleMeta.infoHash}`);
console.log(`Multi-file: ${multiMeta.files.length} files, ${multiMeta.pieceCount} piece(s), info hash ${multiMeta.infoHash}`);

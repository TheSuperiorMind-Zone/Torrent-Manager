import assert from 'node:assert/strict';
import { Blob } from 'node:buffer';

const messages = [];
globalThis.self = globalThis;
globalThis.addEventListener = (type, callback) => {
  if (type !== 'message') throw new Error(`Unexpected listener: ${type}`);
  globalThis.__escaperWorkerHandler = callback;
};
globalThis.postMessage = (message) => messages.push(message);
await import('../torrent-worker.js');

async function run(task, payload) {
  messages.length = 0;
  await globalThis.__escaperWorkerHandler({ data: { task, payload } });
  const result = messages.find(message => message.type === 'done');
  const error = messages.find(message => message.type === 'error');
  if (error) throw new Error(error.error);
  assert.ok(result, `Worker task ${task} did not return a result.`);
  return result.result;
}

function sourceFile(name, bytes, relativePath = '') {
  return { blob: new Blob([bytes]), name, size: bytes.length, relativePath };
}

const video = Uint8Array.from({ length: 120_000 }, (_, i) => i % 251);
const subtitles = new TextEncoder().encode('1\n00:00:01,000 --> 00:00:02,000\nPhụ đề tiếng Việt');
const files = [
  sourceFile('film.mkv', video, 'Film/film.mkv'),
  sourceFile('vi.srt', subtitles, 'Film/Subtitles/vi.srt'),
];

const created = await run('create', {
  files,
  options: { rootName: 'Film', pieceLength: 16 * 1024, trackers: [], comment: 'Worker archive test' },
});
assert.ok(created.bytes instanceof ArrayBuffer);
assert.equal(created.fileCount, 2);
assert.ok(created.pieceCount > 1);

const parsed = await run('parse', { bytes: created.bytes });
assert.equal(parsed.infoHash, created.infoHash);
assert.equal(parsed.files.length, 2);

const verified = await run('verify', { meta: parsed, files });
assert.equal(verified.failed, 0);
assert.equal(verified.filesVerified, 2);

console.log('Escaper torrent-worker tests: PASS');
console.log(`Multi-file archive: ${created.fileCount} files, ${created.pieceCount} pieces, info hash ${created.infoHash}`);

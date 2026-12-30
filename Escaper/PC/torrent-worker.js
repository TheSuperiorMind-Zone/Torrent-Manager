import { createTorrent, parseTorrent, verifyTorrentData } from './torrent-core.js';

function wrapFiles(entries) {
  return (entries || []).map((entry) => {
    const blob = entry.blob;
    if (!(blob instanceof Blob)) throw new Error('A selected source file could not be transferred to the background worker.');
    return {
      name: entry.name || blob.name || 'file',
      size: Number(entry.size ?? blob.size),
      relativePath: entry.relativePath || '',
      slice: (start, end) => blob.slice(start, end),
    };
  });
}

function sendProgressThrottle() {
  let lastSent = 0;
  return (progress, force = false) => {
    const now = Date.now();
    if (force || now - lastSent >= 120) {
      lastSent = now;
      self.postMessage({ type: 'progress', progress });
    }
  };
}

self.addEventListener('message', async (event) => {
  const { task, payload } = event.data || {};
  const report = sendProgressThrottle();
  try {
    if (task === 'create') {
      const files = wrapFiles(payload.files);
      const result = await createTorrent(files, {
        ...(payload.options || {}),
        onProgress: (done, total, pieces) => report({ done, total, pieces }),
      });
      const parsed = parseTorrent(result.bytes);
      if (parsed.infoHash !== result.infoHash || parsed.totalLength !== result.totalSize || parsed.pieceCount !== result.pieceCount || parsed.files.length !== result.fileCount) {
        throw new Error('Torrent self-check failed: metadata or piece hash count does not match.');
      }
      const exactBuffer = result.bytes.buffer.slice(result.bytes.byteOffset, result.bytes.byteOffset + result.bytes.byteLength);
      self.postMessage({
        type: 'done',
        result: {
          bytes: exactBuffer,
          magnet: result.magnet,
          infoHash: result.infoHash,
          name: result.name,
          totalSize: result.totalSize,
          fileCount: result.fileCount,
          pieceLength: result.pieceLength,
          pieceCount: result.pieceCount,
          isMulti: result.isMulti,
          trackers: result.trackers,
        },
      }, [exactBuffer]);
      return;
    }

    if (task === 'parse') {
      const parsed = parseTorrent(new Uint8Array(payload.bytes));
      const result = {
        name: parsed.name,
        isMulti: parsed.isMulti,
        files: parsed.files,
        totalLength: parsed.totalLength,
        pieceLength: parsed.pieceLength,
        pieces: parsed.pieces,
        pieceCount: parsed.pieceCount,
        infoHash: parsed.infoHash,
      };
      self.postMessage({ type: 'done', result }, [result.pieces.buffer]);
      return;
    }

    if (task === 'verify') {
      const files = wrapFiles(payload.files);
      const meta = payload.meta;
      const result = await verifyTorrentData(meta, files, {
        onProgress: (done, total, pieces, passed, failed) => report({ done, total, pieces, passed, failed }),
      });
      self.postMessage({ type: 'done', result });
      return;
    }

    throw new Error(`Unknown background task: ${task}`);
  } catch (error) {
    self.postMessage({ type: 'error', error: error?.message || String(error) });
  }
});

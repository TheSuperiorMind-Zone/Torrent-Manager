// Escaper PC — BitTorrent v1 core
// Complete single-file and multi-file torrent creation, parsing and verification.
// No external library or network access is required for torrent operations.

const UTF8 = new TextEncoder();
const UTF8_FATAL = new TextDecoder('utf-8', { fatal: true });

export function concatBytes(parts) {
  const total = parts.reduce((n, p) => n + p.length, 0);
  const out = new Uint8Array(total);
  let offset = 0;
  for (const part of parts) { out.set(part, offset); offset += part.length; }
  return out;
}

export function bencode(value) {
  if (typeof value === 'number' || typeof value === 'bigint') {
    if (!Number.isSafeInteger(Number(value))) throw new Error('Bencode integers must be safe integers.');
    return UTF8.encode(\`i${value}e\`);
  }
  if (typeof value === 'string') value = UTF8.encode(value);
  if (value instanceof Uint8Array) return concatBytes([UTF8.encode(\`${value.length}:\`), value]);
  if (Array.isArray(value)) return concatBytes([UTF8.encode('l'), ...value.map(bencode), UTF8.encode('e')]);
  if (value && typeof value === 'object') {
    const keys = Object.keys(value).sort((a, b) => compareBytes(UTF8.encode(a), UTF8.encode(b)));
    const parts = [UTF8.encode('d')];
    for (const key of keys) parts.push(bencode(key), bencode(value[key]));
    parts.push(UTF8.encode('e'));
    return concatBytes(parts);
  }
  throw new Error('Unsupported bencode value.');
}

function compareBytes(a, b) {
  const n = Math.min(a.length, b.length);
  for (let i = 0; i < n; i++) if (a[i] !== b[i]) return a[i] - b[i];
  return a.length - b.length;
}

function sha1Sync(message) {
  const bitLength = message.length * 8;
  const paddedLength = Math.ceil((message.length + 9) / 64) * 64;
  const padded = new Uint8Array(paddedLength);
  padded.set(message);
  padded[message.length] = 0x80;
  const view = new DataView(padded.buffer);
  view.setUint32(paddedLength - 8, Math.floor(bitLength / 0x100000000));
  view.setUint32(paddedLength - 4, bitLength >>> 0);
  let h0 = 0x67452301, h1 = 0xefcdab89, h2 = 0x98badcfe, h3 = 0x10325476, h4 = 0xc3d2e1f0;
  const words = new Int32Array(80);
  for (let offset = 0; offset < paddedLength; offset += 64) {
    for (let i = 0; i < 16; i++) words[i] = view.getInt32(offset + i * 4);
    for (let i = 16; i < 80; i++) {
      const x = words[i - 3] ^ words[i - 8] ^ words[i - 14] ^ words[i - 16];
      words[i] = (x << 1) | (x >>> 31);
    }
    let a = h0, b = h1, c = h2, d = h3, e = h4;
    for (let i = 0; i < 80; i++) {
      let f, k;
      if (i < 20) { f = (b & c) | (~b & d); k = 0x5a827999; }
      else if (i < 40) { f = b ^ c ^ d; k = 0x6ed9eba1; }
      else if (i < 60) { f = (b & c) | (b & d) | (c & d); k = 0x8f1bbcdc; }
      else { f = b ^ c ^ d; k = 0xca62c1d6; }
      const temp = ((((a << 5) | (a >>> 27)) + f + e + k + words[i]) | 0);
      e = d; d = c; c = (b << 30) | (b >>> 2); b = a; a = temp;
    }
    h0 = (h0 + a) | 0; h1 = (h1 + b) | 0; h2 = (h2 + c) | 0; h3 = (h3 + d) | 0; h4 = (h4 + e) | 0;
  }
  const out = new Uint8Array(20), outView = new DataView(out.buffer);
  [h0, h1, h2, h3, h4].forEach((v, i) => outView.setInt32(i * 4, v));
  return out;
}

async function sha1(bytes) {
  if (globalThis.crypto?.subtle) return new Uint8Array(await globalThis.crypto.subtle.digest('SHA-1', bytes));
  return sha1Sync(bytes);
}

export function bytesToHex(bytes) {
  return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('');
}

function safeComponent(value) {
  const part = String(value ?? '').normalize('NFC').trim();
  if (!part || part === '.' || part === '..' || /[\\/\u0000-\u001f\u007f]/.test(part)) {
    throw new Error(\`Invalid file or folder name: ${JSON.stringify(value)}\`);
  }
  return part;
}

function pathKey(parts) { return parts.join('/'); }

function normalizeInputFiles(inputFiles, requestedRootName) {
  const files = Array.from(inputFiles || []).filter(Boolean);
  if (!files.length) throw new Error('Choose at least one file.');
  for (const file of files) {
    if (!Number.isSafeInteger(file.size) || file.size < 0 || typeof file.slice !== 'function') {
      throw new Error('A selected item is not a readable regular file.');
    }
  }
  const totalSize = files.reduce((n, file) => n + file.size, 0);
  if (!Number.isSafeInteger(totalSize) || totalSize <= 0) throw new Error('The selected archive is empty.');

  const relativePathOf = file => file.relativePath || file.webkitRelativePath || '';
  const hasFolderPaths = files.some(file => relativePathOf(file).length > 0);
  if (files.length === 1 && !hasFolderPaths) {
    const name = safeComponent(files[0].name);
    return { isMulti: false, name, totalSize, entries: [{ file: files[0], path: [name] }] };
  }

  let rootName = requestedRootName || '';
  const entries = files.map(file => {
    const relative = relativePathOf(file) || file.name;
    const parts = relative.split('/').filter(Boolean).map(safeComponent);
    if (!parts.length) throw new Error('A selected file has an empty path.');
    if (hasFolderPaths) {
      if (!rootName) rootName = parts[0];
      if (parts[0] !== rootName) throw new Error('Select files from one folder only.');
      parts.shift();
    }
    if (!parts.length) throw new Error('A folder entry does not contain a file name.');
    return { file, path: parts };
  });
  rootName = safeComponent(rootName || 'Escaper Archive');
  entries.sort((a, b) => compareBytes(UTF8.encode(pathKey(a.path)), UTF8.encode(pathKey(b.path))));
  const seen = new Set();
  for (const entry of entries) {
    const key = pathKey(entry.path);
    if (seen.has(key)) throw new Error(\`Duplicate file path in archive: ${key}\`);
    seen.add(key);
  }
  return { isMulti: true, name: rootName, totalSize, entries };
}

async function calculatePieceHashes(entries, pieceLength, totalSize, onProgress, isCancelled) {
  const hashes = [];
  const pieceBuffer = new Uint8Array(pieceLength);
  let filled = 0, processed = 0;
  for (const entry of entries) {
    for (let offset = 0; offset < entry.file.size;) {
      if (isCancelled?.()) throw new Error('CANCELLED');
      const take = Math.min(pieceLength - filled, entry.file.size - offset);
      const chunk = new Uint8Array(await entry.file.slice(offset, offset + take).arrayBuffer());
      if (chunk.length !== take) throw new Error(\`Could not read all bytes from ${entry.file.name}.\`);
      pieceBuffer.set(chunk, filled);
      filled += chunk.length;
      offset += chunk.length;
      processed += chunk.length;
      if (filled === pieceLength) {
        hashes.push(await sha1(pieceBuffer));
        filled = 0;
      }
      onProgress?.(processed, totalSize, hashes.length);
      await new Promise(resolve => setTimeout(resolve, 0));
    }
  }
  if (filled > 0) hashes.push(await sha1(pieceBuffer.slice(0, filled)));
  if (isCancelled?.()) throw new Error('CANCELLED');
  if (hashes.length !== Math.ceil(totalSize / pieceLength)) throw new Error('Internal error: piece count does not match total data length.');
  return concatBytes(hashes);
}

function validateTrackers(trackers) {
  const values = Array.from(trackers || []).map(v => String(v).trim()).filter(Boolean);
  const unique = [...new Set(values)];
  for (const value of unique) {
    let parsed;
    try { parsed = new URL(value); } catch { throw new Error(\`Invalid tracker URL: ${value}\`); }
    if (!['http:', 'https:', 'udp:'].includes(parsed.protocol) || !parsed.hostname) {
      throw new Error(\`Tracker must use HTTP, HTTPS or UDP: ${value}\`);
    }
  }
  return unique;
}

export async function createTorrent(inputFiles, options = {}) {
  const pieceLength = Number(options.pieceLength ?? 256 * 1024);
  if (!Number.isSafeInteger(pieceLength) || pieceLength < 16 * 1024 || pieceLength > 16 * 1024 * 1024 || (pieceLength & (pieceLength - 1)) !== 0) {
    throw new Error('Piece length must be a power of two between 16 KiB and 16 MiB.');
  }
  const archive = normalizeInputFiles(inputFiles, options.rootName);
  const trackers = validateTrackers(options.trackers || []);
  const pieces = await calculatePieceHashes(archive.entries, pieceLength, archive.totalSize, options.onProgress, options.isCancelled);
  const info = archive.isMulti
    ? {
        files: archive.entries.map(entry => ({
          length: entry.file.size,
          path: entry.path.map(part => UTF8.encode(part)),
        })),
        name: UTF8.encode(archive.name),
        'piece length': pieceLength,
        pieces,
      }
    : {
        length: archive.entries[0].file.size,
        name: UTF8.encode(archive.name),
        'piece length': pieceLength,
        pieces,
      };
  const infoBytes = bencode(info);
  const infoHashBytes = await sha1(infoBytes);
  const infoHash = bytesToHex(infoHashBytes);
  const root = {
    'created by': 'Escaper PC — The Superior Mind-Zone',
    'creation date': Math.floor(Date.now() / 1000),
    encoding: UTF8.encode('UTF-8'),
    info,
  };
  if (options.comment?.trim()) root.comment = UTF8.encode(options.comment.trim());
  if (trackers.length) {
    root.announce = UTF8.encode(trackers[0]);
    root['announce-list'] = [trackers.map(tracker => UTF8.encode(tracker))];
  }
  const torrentBytes = bencode(root);
  const magnet = \`magnet:?xt=urn:btih:${infoHash}&dn=${encodeURIComponent(archive.name)}&xl=${archive.totalSize}\` +
    trackers.map(tracker => \`&tr=${encodeURIComponent(tracker)}\`).join('');
  return {
    bytes: torrentBytes,
    blob: new Blob([torrentBytes], { type: 'application/x-bittorrent' }),
    magnet,
    infoHash,
    name: archive.name,
    totalSize: archive.totalSize,
    fileCount: archive.entries.length,
    pieceLength,
    pieceCount: pieces.length / 20,
    isMulti: archive.isMulti,
    trackers,
  };
}

function decodeBencode(bytes) {
  let offset = 0, infoRaw = null;
  const decodeString = value => UTF8_FATAL.decode(value);
  function parse(depth = 0) {
    if (depth > 128) throw new Error('Torrent metadata nesting is too deep.');
    const start = offset;
    if (offset >= bytes.length) throw new Error('Unexpected end of torrent metadata.');
    const token = bytes[offset];
    if (token === 105) { // integer
      offset++;
      const end = bytes.indexOf(101, offset);
      if (end < 0) throw new Error('Unterminated bencode integer.');
      const raw = decodeString(bytes.subarray(offset, end));
      if (!/^(0|-[1-9]\\d*|[1-9]\\d*)$/.test(raw)) throw new Error('Non-canonical bencode integer.');
      const number = Number(raw);
      if (!Number.isSafeInteger(number)) throw new Error('Torrent integer exceeds the safe numeric range.');
      offset = end + 1;
      return number;
    }
    if (token === 108) { // list
      offset++;
      const list = [];
      while (offset < bytes.length && bytes[offset] !== 101) list.push(parse(depth + 1));
      if (bytes[offset] !== 101) throw new Error('Unterminated bencode list.');
      offset++;
      return list;
    }
    if (token === 100) { // dictionary
      offset++;
      const dict = Object.create(null);
      let previousKey = null;
      while (offset < bytes.length && bytes[offset] !== 101) {
        const key = parse(depth + 1);
        if (!(key instanceof Uint8Array)) throw new Error('Bencode dictionary keys must be byte strings.');
        if (previousKey && compareBytes(previousKey, key) >= 0) throw new Error('Torrent dictionary keys are not strictly sorted.');
        previousKey = key;
        const keyText = decodeString(key);
        const valueStart = offset;
        const value = parse(depth + 1);
        if (keyText === 'info') infoRaw = bytes.slice(valueStart, offset);
        if (Object.hasOwn(dict, keyText)) throw new Error(\`Duplicate torrent dictionary key: ${keyText}\`);
        dict[keyText] = value;
      }
      if (bytes[offset] !== 101) throw new Error('Unterminated bencode dictionary.');
      offset++;
      return dict;
    }
    if (token >= 48 && token <= 57) { // byte string
      let colon = offset;
      while (offset < bytes.length && bytes[offset] !== 58) offset++;
      if (offset >= bytes.length) throw new Error('Invalid bencode byte-string length.');
      const rawLength = decodeString(bytes.subarray(colon, offset));
      if (!/^(0|[1-9]\\d*)$/.test(rawLength)) throw new Error('Non-canonical bencode byte-string length.');
      const length = Number(rawLength);
      if (!Number.isSafeInteger(length)) throw new Error('Torrent byte string is too large.');
      offset++;
      if (offset + length > bytes.length) throw new Error('Truncated bencode byte string.');
      const result = bytes.slice(offset, offset + length);
      offset += length;
      return result;
    }
    throw new Error(\`Invalid bencode token at byte ${start}.\`);
  }
  const root = parse();
  if (offset !== bytes.length) throw new Error('Unexpected trailing bytes after torrent metadata.');
  return { root, infoRaw };
}

function requiredBytes(value, label) {
  if (!(value instanceof Uint8Array)) throw new Error(\`Torrent ${label} is missing or invalid.\`);
  return value;
}

export function parseTorrent(bytes) {
  if (!(bytes instanceof Uint8Array)) bytes = new Uint8Array(bytes);
  if (bytes.length < 1 || bytes.length > 64 * 1024 * 1024) throw new Error('Torrent metadata must be between 1 byte and 64 MiB.');
  const { root, infoRaw } = decodeBencode(bytes);
  const info = root.info;
  if (!info || !infoRaw) throw new Error('Torrent has no info dictionary.');
  if (info['meta version'] !== undefined) throw new Error('BitTorrent v2 or hybrid torrents are not supported by this Escaper PC build.');
  const name = new TextDecoder('utf-8', { fatal: true }).decode(requiredBytes(info.name, 'name'));
  const pieceLength = info['piece length'];
  if (!Number.isSafeInteger(pieceLength) || pieceLength <= 0) throw new Error('Invalid torrent piece length.');
  const pieces = requiredBytes(info.pieces, 'piece hashes');
  if (pieces.length % 20 !== 0) throw new Error('Torrent piece hash block is not a multiple of 20 bytes.');
  let files;
  const isMulti = Array.isArray(info.files);
  if (isMulti) {
    if (!info.files.length) throw new Error('Multi-file torrent has an empty file list.');
    files = info.files.map((entry, index) => {
      if (!entry || !Number.isSafeInteger(entry.length) || entry.length < 0 || !Array.isArray(entry.path) || !entry.path.length) {
        throw new Error(\`Invalid file entry at index ${index}.\`);
      }
      if (entry.attr instanceof Uint8Array && entry.attr.includes(112)) throw new Error('Torrent contains padding files, which this verifier does not support.');
      const path = entry.path.map((part, partIndex) => {
        const value = new TextDecoder('utf-8', { fatal: true }).decode(requiredBytes(part, \`file path ${index}\`));
        if (!value || value === '.' || value === '..' || /[\\\\/\\u0000-\\u001f\\u007f]/.test(value)) throw new Error('Torrent contains an unsafe file path.');
        return value;
      });
      return { length: entry.length, path, key: pathKey(path) };
    });
    const seen = new Set();
    for (const file of files) {
      if (seen.has(file.key)) throw new Error(\`Torrent contains a duplicate path: ${file.key}\`);
      seen.add(file.key);
    }
  } else {
    if (!Number.isSafeInteger(info.length) || info.length < 0) throw new Error('Invalid single-file torrent length.');
    files = [{ length: info.length, path: [name], key: name }];
  }
  const totalLength = files.reduce((sum, file) => sum + file.length, 0);
  if (!Number.isSafeInteger(totalLength)) throw new Error('Torrent total length exceeds the safe numeric range.');
  const expectedPieces = Math.ceil(totalLength / pieceLength);
  if (pieces.length / 20 !== expectedPieces) throw new Error(\`Torrent is incomplete: expected ${expectedPieces} piece hashes but found ${pieces.length / 20}.\`);
  return { root, info, infoRaw, name, isMulti, files, totalLength, pieceLength, pieces, pieceCount: expectedPieces, infoHash: bytesToHex(sha1Sync(infoRaw)) };
}

function relativePathsForSelection(selectedFiles) {
  const entries = Array.from(selectedFiles || []).filter(Boolean);
  if (!entries.length) throw new Error('Choose the downloaded file or folder.');
  const relativePathOf = file => file.relativePath || file.webkitRelativePath || '';
  const folderFiles = entries.filter(file => relativePathOf(file));
  let root = null;
  if (folderFiles.length) {
    const roots = new Set(folderFiles.map(file => relativePathOf(file).split('/')[0]));
    if (roots.size !== 1 || folderFiles.length !== entries.length) throw new Error('Choose one complete folder for multi-file verification.');
    root = [...roots][0];
  }
  return entries.map(file => {
    const raw = relativePathOf(file) || file.name;
    const parts = raw.split('/').filter(Boolean);
    if (root && parts[0] === root) parts.shift();
    const path = parts.map(safeComponent);
    return { file, path, key: pathKey(path) };
  });
}

export async function verifyTorrentData(meta, selectedFiles, options = {}) {
  const selected = relativePathsForSelection(selectedFiles);
  let ordered;
  if (!meta.isMulti) {
    let candidates = selected;
    if (selected.length > 1) candidates = selected.filter(entry => entry.file.name === meta.name);
    if (candidates.length !== 1) throw new Error(\`Select exactly the file named ${meta.name}.\`);
    if (candidates[0].file.size !== meta.totalLength) throw new Error(\`File size mismatch: expected ${meta.totalLength} bytes, found ${candidates[0].file.size}.\`);
    ordered = [candidates[0].file];
  } else {
    const byPath = new Map();
    for (const entry of selected) {
      if (byPath.has(entry.key)) throw new Error(\`Duplicate selected path: ${entry.key}\`);
      byPath.set(entry.key, entry.file);
    }
    ordered = meta.files.map(entry => {
      const file = byPath.get(entry.key);
      if (!file) throw new Error(\`Missing file in selected folder: ${entry.key}\`);
      if (file.size !== entry.length) throw new Error(\`File size mismatch for ${entry.key}: expected ${entry.length}, found ${file.size}.\`);
      return file;
    });
  }

  const pieceBuffer = new Uint8Array(meta.pieceLength);
  let filled = 0, pieceIndex = 0, processed = 0, passed = 0, failed = 0;
  const totalSize = meta.totalLength;
  for (const file of ordered) {
    for (let offset = 0; offset < file.size;) {
      if (options.isCancelled?.()) throw new Error('CANCELLED');
      const take = Math.min(meta.pieceLength - filled, file.size - offset);
      const chunk = new Uint8Array(await file.slice(offset, offset + take).arrayBuffer());
      if (chunk.length !== take) throw new Error(\`Could not read all bytes from ${file.name}.\`);
      pieceBuffer.set(chunk, filled);
      filled += chunk.length;
      offset += chunk.length;
      processed += chunk.length;
      if (filled === meta.pieceLength) {
        const digest = await sha1(pieceBuffer);
        const expected = meta.pieces.subarray(pieceIndex * 20, (pieceIndex + 1) * 20);
        if (digest.every((byte, index) => byte === expected[index])) passed++; else failed++;
        pieceIndex++;
        filled = 0;
      }
      options.onProgress?.(processed, totalSize, pieceIndex, passed, failed);
      await new Promise(resolve => setTimeout(resolve, 0));
    }
  }
  if (filled > 0) {
    const digest = await sha1(pieceBuffer.slice(0, filled));
    const expected = meta.pieces.subarray(pieceIndex * 20, (pieceIndex + 1) * 20);
    if (digest.every((byte, index) => byte === expected[index])) passed++; else failed++;
    pieceIndex++;
  }
  if (pieceIndex !== meta.pieceCount) throw new Error('Verification ended with an incomplete piece count.');
  return { passed, failed, total: pieceIndex, totalSize, filesVerified: ordered.length };
}

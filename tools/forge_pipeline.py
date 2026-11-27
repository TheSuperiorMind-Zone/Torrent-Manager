#!/usr/bin/env python3
"""Assemble browser-uploaded Forge chunks and emit a metadata-only Forge v27 index report."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import struct
import sys
from pathlib import Path, PurePosixPath

MAGIC = b"scimitar"
FILES_HEADER_SIZE = 48
ENTRY_RECORD_SIZE = 20
NAME_RECORD_SIZE = 0xC0
MAX_ENTRIES = 1_000_000
MAX_FILESETS = 100_000

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def safe_child(root: Path, rel: str) -> Path:
    p = PurePosixPath(rel)
    if p.is_absolute() or any(part in ("..", "") for part in p.parts):
        raise ValueError(f"Unsafe relative path in manifest: {rel!r}")
    target = (root / Path(*p.parts)).resolve()
    root_r = root.resolve()
    if target != root_r and root_r not in target.parents:
        raise ValueError(f"Path escapes staging directory: {rel!r}")
    return target

def read_at(f, off: int, length: int, file_size: int, label: str) -> bytes:
    if off < 0 or length < 0 or off + length > file_size:
        raise ValueError(f"{label} outside archive: offset=0x{off:X}, length={length}")
    f.seek(off)
    b = f.read(length)
    if len(b) != length:
        raise EOFError(f"Short read for {label}")
    return b

def parse_forge(path: Path, contains: str = "") -> dict:
    size = path.stat().st_size
    needle = contains.casefold()
    rows = []
    visited = set()
    filesets = []
    with path.open("rb") as f:
        head = read_at(f, 0, 0x40, size, "header")
        magic = head[:9].split(b"\0", 1)[0]
        if magic != MAGIC:
            raise ValueError(f"{path.name}: wrong magic {magic!r}")
        version = struct.unpack_from("<I", head, 9)[0]
        if version != 27:
            raise ValueError(f"{path.name}: expected Forge v27, got v{version}")
        header_size = struct.unpack_from("<q", head, 13)[0]
        index_header = read_at(f, header_size, 0x30, size, "index header")
        entries_count, _constant2 = struct.unpack_from("<ii", index_header, 0)
        fileset_count = struct.unpack_from("<i", index_header, 32)[0]
        first_fileset = struct.unpack_from("<q", index_header, 36)[0]
        if not 0 <= entries_count <= MAX_ENTRIES:
            raise ValueError(f"{path.name}: implausible entry count {entries_count}")
        if not 0 <= fileset_count <= MAX_FILESETS:
            raise ValueError(f"{path.name}: implausible fileset count {fileset_count}")
        off = first_fileset
        index = 0
        while off > 0:
            if off in visited:
                raise ValueError(f"{path.name}: fileset chain cycle at 0x{off:X}")
            visited.add(off)
            fh = read_at(f, off, FILES_HEADER_SIZE, size, "fileset header")
            count = struct.unpack_from("<i", fh, 0)[0]
            nxt = struct.unpack_from("<q", fh, 16)[0]
            names_off = struct.unpack_from("<Q", fh, 32)[0]
            if not 0 <= count <= 200_000:
                raise ValueError(f"{path.name}: implausible fileset count {count}")
            desc_off = off + FILES_HEADER_SIZE
            if desc_off + count * ENTRY_RECORD_SIZE > size:
                raise ValueError(f"{path.name}: descriptor table outside archive")
            if names_off + count * NAME_RECORD_SIZE > size:
                raise ValueError(f"{path.name}: name table outside archive")
            filesets.append({"offset": off, "count": count, "next": nxt})
            batch = 2048
            for base in range(0, count, batch):
                n = min(batch, count - base)
                desc = read_at(f, desc_off + base * ENTRY_RECORD_SIZE,
                               n * ENTRY_RECORD_SIZE, size, "entry descriptors")
                names = read_at(f, names_off + base * NAME_RECORD_SIZE,
                                n * NAME_RECORD_SIZE, size, "entry names")
                for j in range(n):
                    dpos = j * ENTRY_RECORD_SIZE
                    npos = j * NAME_RECORD_SIZE
                    data_off, file_id, blob_size = struct.unpack_from("<qQi", desc, dpos)
                    record_size = struct.unpack_from("<i", names, npos)[0]
                    typ = struct.unpack_from("<i", names, npos + 40)[0]
                    raw_name = names[npos + 44:npos + 44 + 0x80]
                    name = raw_name.split(b"\0", 1)[0].decode("latin-1", "replace")
                    if data_off < 0 or blob_size < 0 or data_off + blob_size > size:
                        raise ValueError(f"{path.name}: entry {index} payload outside archive ({name})")
                    if not needle or needle in name.casefold():
                        rows.append({
                            "index": index, "name": name, "offset": data_off,
                            "size": blob_size, "record_size": record_size,
                            "type": typ, "file_id": f"0x{file_id:016X}",
                            "descriptor_offset": desc_off + (base + j) * ENTRY_RECORD_SIZE,
                            "name_record_offset": names_off + (base + j) * NAME_RECORD_SIZE,
                            "fileset_offset": off,
                        })
                    index += 1
            off = nxt
    if index != entries_count:
        raise ValueError(f"{path.name}: entry count mismatch header={entries_count}, parsed={index}")
    if fileset_count and len(visited) != fileset_count:
        raise ValueError(f"{path.name}: fileset count mismatch header={fileset_count}, parsed={len(visited)}")
    return {
        "file": path.name, "bytes": size, "sha256": sha256_file(path),
        "version": version, "entries_total": entries_count,
        "filesets": len(visited), "filter": contains, "entries_matched": len(rows),
        "entries": rows,
    }

def assemble(manifest_path: Path, staging_root: Path, output_dir: Path) -> list[Path]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("format") != "ACR_FORGE_CHUNKS_V1":
        raise ValueError("Unsupported or missing manifest format")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        raise ValueError("Manifest contains no files")
    output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for item in files:
        name = Path(str(item.get("name", ""))).name
        if not name or name in (".", ".."):
            raise ValueError(f"Unsafe filename in manifest: {item.get('name')!r}")
        size_expected = int(item["size"])
        chunks = item.get("chunks")
        if not isinstance(chunks, list) or not chunks:
            raise ValueError(f"No chunks declared for {name}")
        out_path = output_dir / name
        h = hashlib.sha256()
        total = 0
        with out_path.open("wb") as out:
            for i, chunk in enumerate(chunks):
                rel = str(chunk["path"])
                source = safe_child(staging_root, rel)
                if not source.is_file():
                    raise FileNotFoundError(f"Chunk missing: {rel}")
                expected = int(chunk["size"])
                if source.stat().st_size != expected:
                    raise ValueError(f"Chunk {rel}: size mismatch")
                chunk_hash = sha256_file(source)
                if chunk_hash.lower() != str(chunk["sha256"]).lower():
                    raise ValueError(f"Chunk {rel}: SHA-256 mismatch")
                with source.open("rb") as inp:
                    while True:
                        block = inp.read(8 * 1024 * 1024)
                        if not block:
                            break
                        out.write(block)
                        h.update(block)
                        total += len(block)
        if total != size_expected:
            raise ValueError(f"{name}: assembled size {total} != expected {size_expected}")
        expected_file_hash = item.get("sha256")
        actual_hash = h.hexdigest()
        if expected_file_hash and expected_file_hash.lower() != actual_hash.lower():
            raise ValueError(f"{name}: whole-file SHA-256 mismatch")
        results.append(out_path)
        print(f"ASSEMBLED {name} bytes={total} sha256={actual_hash}", flush=True)
    return results

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--staging-root", type=Path, required=True)
    ap.add_argument("--output-dir", type=Path, required=True)
    ap.add_argument("--report-dir", type=Path, required=True)
    ap.add_argument("--contains", default="")
    args = ap.parse_args()
    files = assemble(args.manifest, args.staging_root, args.output_dir)
    args.report_dir.mkdir(parents=True, exist_ok=True)
    report = {"manifest": args.manifest.name, "contains": args.contains, "files": []}
    for path in files:
        if path.suffix.casefold() == ".forge":
            report["files"].append(parse_forge(path, args.contains))
        else:
            report["files"].append({
                "file": path.name, "bytes": path.stat().st_size,
                "sha256": sha256_file(path), "kind": "opaque_non_forge",
            })
    report_path = args.report_dir / "forge-index-report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["AC ROGUE FORGE INTAKE REPORT", ""]
    for f in report["files"]:
        lines.append(f"{f['file']} | {f['bytes']} bytes | SHA-256 {f['sha256']}")
        if f.get("version"):
            lines.append(f"  Forge v{f['version']} | {f['entries_total']} total entries | {f['filesets']} filesets | {f['entries_matched']} matched")
            for e in f["entries"]:
                lines.append(f"  [{e['index']}] {e['name']} | size={e['size']} | offset=0x{e['offset']:X} | type={e['type']} | file_id={e['file_id']}")
    (args.report_dir / "forge-index-report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"REPORT {report_path}", flush=True)
    print(json.dumps({"files": len(files), "reports": 2}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

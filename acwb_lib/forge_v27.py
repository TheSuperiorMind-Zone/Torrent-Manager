from __future__ import annotations
import mmap, os, struct, tempfile
from pathlib import Path
from .vault import copy_atomic

MAGIC = b"scimitar"
HEADER_NAMES_SIZE = 0xC0
ENTRY_RECORD_SIZE = 20
FILES_HEADER_SIZE = 48
ALIGNMENT = 0x8000

class ForgeV27:
    """Bounds-checked reader/writer for the Rogue/AC3-family scimitar Forge v27 index.

    Payloads remain opaque: this handles archive entries and offsets, not internal
    mesh/texture/animation codecs.
    """
    def __init__(self, path: str | Path):
        self.path = Path(path); self.size = self.path.stat().st_size
        self._file = self.path.open("rb")
        self._map = mmap.mmap(self._file.fileno(), 0, access=mmap.ACCESS_READ)
        try: self._parse()
        except Exception:
            self.close(); raise

    def close(self):
        if getattr(self, "_map", None) is not None:
            self._map.close(); self._map = None
        if getattr(self, "_file", None) is not None:
            self._file.close(); self._file = None

    def __enter__(self): return self
    def __exit__(self, *_): self.close()

    def _need(self, off: int, length: int, label: str):
        if off < 0 or length < 0 or off + length > self.size:
            raise ValueError(f"{label} outside archive: offset=0x{off:X}, length={length}")

    def _parse(self):
        self._need(0, 21, "header")
        magic = bytes(self._map[0:9]).split(b"\0", 1)[0]
        if magic != MAGIC: raise ValueError(f"Unexpected Forge magic: {magic!r}")
        self.version = struct.unpack_from("<I", self._map, 9)[0]
        self.header_size = struct.unpack_from("<q", self._map, 13)[0]
        if self.version != 27: raise ValueError(f"This reader supports Forge v27 only; found v{self.version}")
        if self.header_size < 0x40 or self.header_size + 0x30 > self.size:
            raise ValueError("Invalid Forge header-size pointer")
        p = self.header_size
        self.entries_count, self.constant2 = struct.unpack_from("<ii", self._map, p); p += 8
        p += 12
        self.h1, self.h2, self.h3, self.fileset_count = struct.unpack_from("<iiii", self._map, p); p += 16
        self.first_fileset_offset = struct.unpack_from("<q", self._map, p)[0]
        if self.entries_count < 0 or self.entries_count > 1_000_000: raise ValueError("Implausible Forge entry count")
        if self.fileset_count < 0 or self.fileset_count > 100_000: raise ValueError("Implausible Forge fileset count")
        self.entries = []; off = self.first_fileset_offset; visited = set()
        while off > 0:
            if off in visited: raise ValueError("Forge fileset chain contains a cycle")
            visited.add(off); self._need(off, FILES_HEADER_SIZE, "fileset header")
            count = struct.unpack_from("<i", self._map, off)[0]
            nxt = struct.unpack_from("<q", self._map, off + 16)[0]
            name_off = struct.unpack_from("<Q", self._map, off + 32)[0]
            if count < 0 or count > 200_000: raise ValueError("Implausible fileset entry count")
            desc_off = off + FILES_HEADER_SIZE
            self._need(desc_off, count * ENTRY_RECORD_SIZE, "entry descriptor table")
            self._need(name_off, count * HEADER_NAMES_SIZE, "entry name table")
            descriptors = []
            for i in range(count):
                r = desc_off + i * ENTRY_RECORD_SIZE
                data_off, file_id, blob_size = struct.unpack_from("<qQi", self._map, r)
                if data_off < 0 or blob_size < 0: raise ValueError("Negative Forge entry offset/size")
                self._need(data_off, blob_size, f"entry {i} data")
                descriptors.append((data_off, file_id, blob_size, r))
            for i, (data_off, file_id, blob_size, record_off) in enumerate(descriptors):
                nr = name_off + i * HEADER_NAMES_SIZE
                rec_size = struct.unpack_from("<i", self._map, nr)[0]
                typ = struct.unpack_from("<i", self._map, nr + 40)[0]
                raw_name = bytes(self._map[nr + 44:nr + 44 + 0x80])
                name = raw_name.split(b"\0", 1)[0].decode("latin-1", "replace")
                self.entries.append({"index": len(self.entries), "name": name, "offset": data_off,
                    "size": blob_size, "record_size": rec_size, "type": typ, "file_id": file_id,
                    "descriptor_offset": record_off, "name_record_offset": nr})
            if nxt <= 0: break
            off = nxt
        if len(self.entries) != self.entries_count:
            raise ValueError(f"Entry count mismatch: header says {self.entries_count}, parsed {len(self.entries)}")
        if self.fileset_count and len(visited) != self.fileset_count:
            raise ValueError(f"Fileset count mismatch: header says {self.fileset_count}, parsed {len(visited)}")

    def find(self, name: str) -> dict:
        hits = [e for e in self.entries if e["name"] == name]
        if len(hits) != 1: raise ValueError(f"Expected exactly one entry named {name!r}; found {len(hits)}")
        return hits[0]

    def read_entry(self, entry: dict) -> bytes:
        return bytes(self._map[entry["offset"]:entry["offset"] + entry["size"]])

    def extract(self, name: str, destination: str | Path) -> dict:
        e = self.find(name); data = self.read_entry(e)
        dest = Path(destination); dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
        return {"name": name, "bytes": len(data), "destination": str(dest)}

def replace_entry(archive_path: str | Path, entry_name: str, new_blob: bytes,
                  output_path: str | Path, backup_path: str | Path | None = None) -> dict:
    archive_path, output_path = Path(archive_path), Path(output_path)
    if not new_blob: raise ValueError("Refusing to replace an entry with an empty blob")
    with ForgeV27(archive_path) as forge:
        entry = forge.find(entry_name); old_size = entry["size"]
        desc_off, name_off = entry["descriptor_offset"], entry["name_record_offset"]
        expected_other_entries = [(e["name"], e["offset"], e["size"]) for e in forge.entries if e is not entry]
        old_len = forge.size
    if backup_path is not None: copy_atomic(archive_path, Path(backup_path))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=output_path.name + ".", suffix=".forge-tmp", dir=output_path.parent)
    try:
        with os.fdopen(fd, "wb") as out, archive_path.open("rb") as src:
            while True:
                block = src.read(16 * 1024 * 1024)
                if not block: break
                out.write(block)
            if len(new_blob) <= old_size:
                new_offset = entry["offset"]; out.seek(new_offset); out.write(new_blob)
                if len(new_blob) < old_size: out.write(b"\0" * (old_size - len(new_blob)))
            else:
                new_offset = (old_len + ALIGNMENT - 1) & ~(ALIGNMENT - 1)
                out.seek(old_len); out.write(b"\0" * (new_offset - old_len)); out.write(new_blob)
            out.seek(desc_off); out.write(struct.pack("<q", new_offset))
            out.seek(desc_off + 16); out.write(struct.pack("<i", len(new_blob)))
            out.seek(name_off); out.write(struct.pack("<i", len(new_blob)))
            out.flush(); os.fsync(out.fileno())
        with ForgeV27(tmp_name) as check:
            got = check.read_entry(check.find(entry_name))
            if got != new_blob: raise IOError("Forge replacement round-trip did not match input bytes")
            remaining = [(e["name"], e["offset"], e["size"]) for e in check.entries if e["name"] != entry_name]
            if not all(x in remaining for x in expected_other_entries):
                raise IOError("Forge verification detected unrelated index changes")
        os.replace(tmp_name, output_path)
    except Exception:
        try: os.unlink(tmp_name)
        except OSError: pass
        raise
    return {"archive": str(output_path), "entry": entry_name, "old_size": old_size,
            "new_size": len(new_blob), "new_offset": new_offset,
            "archive_grew_by": max(0, output_path.stat().st_size-old_len), "verified": True}

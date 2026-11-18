from __future__ import annotations
import os, struct, tempfile
from pathlib import Path
from .vault import copy_atomic

def inspect_pe(path: str | Path) -> dict:
    path = Path(path); size = path.stat().st_size
    with path.open("rb") as f:
        if f.read(2) != b"MZ": raise ValueError("Not a PE file: missing MZ signature")
        f.seek(0x3C); b = f.read(4)
        if len(b) != 4: raise ValueError("Truncated DOS header")
        peoff = struct.unpack("<I", b)[0]
        if peoff < 0x40 or peoff + 24 > size: raise ValueError("Invalid PE header offset")
        f.seek(peoff)
        if f.read(4) != b"PE\0\0": raise ValueError("Missing PE signature")
        coff = f.read(20)
        if len(coff) != 20: raise ValueError("Truncated COFF header")
        machine, nsec, timestamp, symptr, nsyms, opt_size, characteristics = struct.unpack("<HHIIIHH", coff)
        opt_off = peoff + 24
        if opt_size < 2 or opt_off + opt_size > size: raise ValueError("Invalid optional header size")
        f.seek(opt_off); opt = f.read(opt_size); magic = struct.unpack_from("<H", opt, 0)[0]
        if magic == 0x10B:
            kind, image_base = "PE32", struct.unpack_from("<I", opt, 28)[0] if len(opt) >= 32 else None
        elif magic == 0x20B:
            kind, image_base = "PE32+", struct.unpack_from("<Q", opt, 24)[0] if len(opt) >= 32 else None
        else: raise ValueError(f"Unsupported PE optional-header magic: 0x{magic:04X}")
        entry_rva = struct.unpack_from("<I", opt, 16)[0] if len(opt) >= 20 else None
        sec_off = opt_off + opt_size
        if nsec > 96 or sec_off + nsec * 40 > size: raise ValueError("Invalid section table")
        sections = []; f.seek(sec_off)
        for _ in range(nsec):
            raw = f.read(40)
            name = raw[:8].split(b"\0", 1)[0].decode("ascii", "replace")
            virtual_size, virtual_address, raw_size, raw_ptr = struct.unpack_from("<IIII", raw, 8)
            sections.append({"name": name, "virtual_size": virtual_size, "virtual_address": virtual_address,
                             "raw_size": raw_size, "raw_pointer": raw_ptr})
        return {"path": str(path), "bytes": size, "format": kind, "machine": f"0x{machine:04X}",
                "sections": sections, "section_count": nsec, "entry_point_rva": entry_rva,
                "image_base": image_base, "characteristics": f"0x{characteristics:04X}", "pe_offset": peoff}

def parse_hex(value: str) -> bytes:
    cleaned = value.lower().replace("0x", "").replace(" ", "").replace("_", "").replace(":", "")
    if len(cleaned) % 2: raise ValueError("Hex byte strings must have an even number of digits")
    try: return bytes.fromhex(cleaned)
    except ValueError as e: raise ValueError(f"Invalid hex byte string: {e}") from e

def patch_pe(path: str | Path, offset: int, expected: bytes, replacement: bytes, backup_path: Path) -> dict:
    path = Path(path)
    if len(expected) != len(replacement) or not expected:
        raise ValueError("PE patch must be non-empty and fixed-length")
    inspect_pe(path)
    if offset < 0 or offset + len(expected) > path.stat().st_size:
        raise ValueError("Patch offset is outside the executable")
    with path.open("rb") as f:
        f.seek(offset); actual = f.read(len(expected))
    if actual != expected:
        raise ValueError(f"Expected bytes mismatch at 0x{offset:X}: found {actual.hex()} not {expected.hex()}")
    copy_atomic(path, backup_path)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".patch", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as out, path.open("rb") as src:
            while True:
                block = src.read(16 * 1024 * 1024)
                if not block: break
                out.write(block)
            out.flush(); os.fsync(out.fileno())
        with open(tmp_name, "r+b") as f:
            f.seek(offset); f.write(replacement); f.flush(); os.fsync(f.fileno())
        inspect_pe(tmp_name)
        with open(tmp_name, "rb") as f:
            f.seek(offset)
            if f.read(len(replacement)) != replacement: raise IOError("Patch verification failed")
        os.replace(tmp_name, path)
    except Exception:
        try: os.unlink(tmp_name)
        except OSError: pass
        raise
    return {"path": str(path), "offset": offset, "old": expected.hex(), "new": replacement.hex(),
            "backup": str(backup_path)}

from __future__ import annotations
import json, shutil, zipfile
from pathlib import Path
from .vault import Vault, sha256_file, now_utc
from .pe import inspect_pe
from .forge_v27 import ForgeV27

def assemble(vault: Vault, project: str, exe: str, datapc: str, extra: str | None,
             destination: str | Path) -> dict:
    selected = [("Game/" + Path(exe).name, vault.work_file(project, exe)),
                ("Game/" + Path(datapc).name, vault.work_file(project, datapc))]
    if extra: selected.append(("Game/" + Path(extra).name, vault.work_file(project, extra)))
    pe_info = inspect_pe(selected[0][1]); forge_info = []
    for _, p in selected[1:]:
        with ForgeV27(p) as f:
            forge_info.append({"path": p.name, "version": f.version, "entries": len(f.entries), "bytes": f.size})
    dest = Path(destination).expanduser().resolve(); dest.mkdir(parents=True, exist_ok=True)
    manifest_files = []
    for arcname, src in selected:
        target = dest / arcname; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, target)
        manifest_files.append({"path": arcname, "bytes": target.stat().st_size, "sha256": sha256_file(target)})
    manifest = {"product": "AC Mod Linux Workbench build", "project": project, "created_at": now_utc(),
        "files": manifest_files,
        "validation": {"exe": {"format": pe_info["format"], "machine": pe_info["machine"], "sections": pe_info["section_count"]},
                       "forge_archives": forge_info},
        "notice": "Game files are user-supplied; this package contains only the selected build outputs."}
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    zip_path = dest.with_suffix(".zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for p in sorted(dest.rglob("*")):
            if p.is_file(): z.write(p, p.relative_to(dest.parent))
    return {"directory": str(dest), "zip": str(zip_path), "manifest": manifest}

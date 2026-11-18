#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path
from acwb_lib.vault import Vault, sha256_file
from acwb_lib.pe import inspect_pe, patch_pe, parse_hex
from acwb_lib.forge_v27 import ForgeV27, replace_entry
from acwb_lib.build import assemble

def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))

def main(argv=None):
    parser = argparse.ArgumentParser(prog="acwb", description="AC Mod Linux Workbench 1.3.0")
    parser.add_argument("--vault", default=os.environ.get("ACWB_VAULT", "./acwb_vault"),
                        help="Persistent Vault directory (default: ./acwb_vault or ACWB_VAULT)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="Initialize the Vault")
    sub.add_parser("status", help="Show Vault and disk status")
    pc = sub.add_parser("project-create"); pc.add_argument("project")
    sub.add_parser("project-list")
    imp = sub.add_parser("import"); imp.add_argument("project"); imp.add_argument("source"); imp.add_argument("--overwrite", action="store_true")
    fl = sub.add_parser("files"); fl.add_argument("project")
    hs = sub.add_parser("hash"); hs.add_argument("project"); hs.add_argument("path")
    bk = sub.add_parser("backup"); bk.add_argument("project"); bk.add_argument("path")
    rs = sub.add_parser("restore"); rs.add_argument("project"); rs.add_argument("path"); rs.add_argument("--backup", required=True)
    pi = sub.add_parser("pe-inspect"); pi.add_argument("project"); pi.add_argument("path")
    pp = sub.add_parser("pe-patch"); pp.add_argument("project"); pp.add_argument("path"); pp.add_argument("--offset", required=True, type=lambda x:int(x,0)); pp.add_argument("--expect", required=True); pp.add_argument("--replace", required=True)
    fi = sub.add_parser("forge-inspect"); fi.add_argument("project"); fi.add_argument("path")
    fls = sub.add_parser("forge-list"); fls.add_argument("project"); fls.add_argument("path"); fls.add_argument("--contains", default="")
    fe = sub.add_parser("forge-extract"); fe.add_argument("project"); fe.add_argument("path"); fe.add_argument("--entry", required=True); fe.add_argument("--output", required=True)
    fr = sub.add_parser("forge-replace-file"); fr.add_argument("project"); fr.add_argument("path"); fr.add_argument("--entry", required=True); fr.add_argument("--source-file", required=True)
    frf = sub.add_parser("forge-replace-from-forge"); frf.add_argument("project"); frf.add_argument("path"); frf.add_argument("--entry", required=True); frf.add_argument("--source-archive", required=True); frf.add_argument("--source-entry", required=True)
    bu = sub.add_parser("build"); bu.add_argument("project"); bu.add_argument("--exe", default="ACC.exe"); bu.add_argument("--datapc", default="DataPC.forge"); bu.add_argument("--extra", default="DataPC_extra_chr.forge"); bu.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    vault = Vault(args.vault)
    try:
        c = args.command
        if c in ("init", "status"): emit(vault.status())
        elif c == "project-create": emit(vault.create_project(args.project))
        elif c == "project-list": emit(vault.list_projects())
        elif c == "import": emit(vault.import_file(args.project, args.source, args.overwrite))
        elif c == "files": emit(vault.list_files(args.project))
        elif c == "hash":
            p = vault.work_file(args.project, args.path)
            emit({"path": args.path, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
        elif c == "backup": emit(vault.backup_file(args.project, args.path))
        elif c == "restore": emit(vault.restore_backup(args.project, args.backup, args.path))
        elif c == "pe-inspect": emit(inspect_pe(vault.work_file(args.project, args.path)))
        elif c == "pe-patch":
            p = vault.work_file(args.project, args.path)
            b = vault.backup_file(args.project, args.path, reason="before-pe-patch")
            result = patch_pe(p, args.offset, parse_hex(args.expect), parse_hex(args.replace), Path(b["backup"]))
            vault.event(args.project, args.path, "pe-patch", result); emit(result)
        elif c == "forge-inspect":
            p = vault.work_file(args.project, args.path)
            with ForgeV27(p) as f:
                emit({"path": args.path, "version": f.version, "entries": len(f.entries),
                      "filesets": f.fileset_count, "archive_bytes": f.size,
                      "unique_names": len(set(e["name"] for e in f.entries))})
        elif c == "forge-list":
            with ForgeV27(vault.work_file(args.project, args.path)) as f:
                needle = args.contains.casefold()
                emit([{k:e[k] for k in ("index","name","offset","size","type","file_id")}
                      for e in f.entries if needle in e["name"].casefold()])
        elif c == "forge-extract":
            p = vault.work_file(args.project, args.path)
            out = Path(args.output).expanduser()
            if not out.is_absolute(): out = vault.project_dir(args.project) / "reports" / out
            with ForgeV27(p) as f: emit(f.extract(args.entry, out))
        elif c == "forge-replace-file":
            p = vault.work_file(args.project, args.path)
            source = Path(args.source_file).expanduser().resolve()
            if not source.is_file(): raise FileNotFoundError(source)
            b = vault.backup_file(args.project, args.path, reason="before-forge-replacement")
            result = replace_entry(p, args.entry, source.read_bytes(), p)
            result["backup"] = b["backup"]; vault.event(args.project, args.path, "forge-replace", result); emit(result)
        elif c == "forge-replace-from-forge":
            p = vault.work_file(args.project, args.path); src = vault.work_file(args.project, args.source_archive)
            with ForgeV27(src) as sf: payload = sf.read_entry(sf.find(args.source_entry))
            b = vault.backup_file(args.project, args.path, reason="before-forge-replacement")
            result = replace_entry(p, args.entry, payload, p)
            result["source_entry"] = args.source_entry; result["source_archive"] = args.source_archive; result["backup"] = b["backup"]
            vault.event(args.project, args.path, "forge-replace-from-forge", result); emit(result)
        elif c == "build":
            extra = args.extra if args.extra else None
            emit(assemble(vault, args.project, args.exe, args.datapc, extra, args.out))
        return 0
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())

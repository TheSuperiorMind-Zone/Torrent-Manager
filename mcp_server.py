#!/usr/bin/env python3
"""Local MCP stdio server. Uses ACWB_VAULT for persistent local storage."""
from __future__ import annotations
import json, os, sys
from pathlib import Path
from acwb_lib.vault import Vault, sha256_file
from acwb_lib.pe import inspect_pe, patch_pe, parse_hex
from acwb_lib.forge_v27 import ForgeV27, replace_entry
from acwb_lib.build import assemble

VAULT = Vault(os.environ.get("ACWB_VAULT", "./acwb_vault"))

def schema(properties, required=()):
    return {"type":"object","properties":properties,"required":list(required)}
S = {"project":{"type":"string"},"path":{"type":"string"}}
TOOLS = [
 {"name":"vault_status","description":"Show Vault path, disk capacity and project names.","inputSchema":schema({})},
 {"name":"project_create","description":"Create a project in the Vault.","inputSchema":schema({"project":{"type":"string"}},["project"])},
 {"name":"project_list","description":"List Vault projects.","inputSchema":schema({})},
 {"name":"project_import","description":"Copy a local source file into original/ and work/ project folders.","inputSchema":schema({"project":{"type":"string"},"source":{"type":"string"},"overwrite":{"type":"boolean"}},["project","source"])},
 {"name":"project_files","description":"List project working files and SHA-256 values.","inputSchema":schema({"project":{"type":"string"}},["project"])},
 {"name":"file_hash","description":"Hash a working file.","inputSchema":schema(S,["project","path"])},
 {"name":"file_backup","description":"Create a timestamped backup of a working file.","inputSchema":schema(S,["project","path"])},
 {"name":"pe_inspect","description":"Inspect PE32/PE32+ headers and sections.","inputSchema":schema(S,["project","path"])},
 {"name":"pe_patch","description":"Apply a fixed-length patch at an offset only if expected bytes match.","inputSchema":schema({"project":{"type":"string"},"path":{"type":"string"},"offset":{"type":"integer","minimum":0},"expected_hex":{"type":"string"},"replacement_hex":{"type":"string"}},["project","path","offset","expected_hex","replacement_hex"])},
 {"name":"forge_inspect","description":"Inspect an AnvilNext scimitar Forge v27 index.","inputSchema":schema(S,["project","path"])},
 {"name":"forge_list","description":"Search Forge v27 entry names.","inputSchema":schema({"project":{"type":"string"},"path":{"type":"string"},"contains":{"type":"string"}},["project","path"])},
 {"name":"forge_extract","description":"Extract one raw Forge v27 entry into the project's reports folder.","inputSchema":schema({"project":{"type":"string"},"path":{"type":"string"},"entry":{"type":"string"},"output_name":{"type":"string"}},["project","path","entry","output_name"])},
 {"name":"forge_replace_file","description":"Replace a Forge v27 entry from a local raw blob file; makes a backup and verifies round-trip.","inputSchema":schema({"project":{"type":"string"},"path":{"type":"string"},"entry":{"type":"string"},"source_file":{"type":"string"}},["project","path","entry","source_file"])},
 {"name":"forge_replace_from_forge","description":"Replace one entry with another entry in a project Forge archive; makes a backup and verifies round-trip.","inputSchema":schema({"project":{"type":"string"},"path":{"type":"string"},"entry":{"type":"string"},"source_archive":{"type":"string"},"source_entry":{"type":"string"}},["project","path","entry","source_archive","source_entry"])},
 {"name":"build_assemble","description":"Validate and assemble working EXE/Forge files into a build folder and ZIP.","inputSchema":schema({"project":{"type":"string"},"exe":{"type":"string"},"datapc":{"type":"string"},"extra":{"type":"string"},"destination":{"type":"string"}},["project","destination"])}
]

def call_tool(name, a):
    if name == "vault_status": return VAULT.status()
    if name == "project_create": return VAULT.create_project(a["project"])
    if name == "project_list": return VAULT.list_projects()
    if name == "project_import": return VAULT.import_file(a["project"], a["source"], a.get("overwrite", False))
    if name == "project_files": return VAULT.list_files(a["project"])
    if name == "file_hash":
        p = VAULT.work_file(a["project"], a["path"])
        return {"path":a["path"],"bytes":p.stat().st_size,"sha256":sha256_file(p)}
    if name == "file_backup": return VAULT.backup_file(a["project"], a["path"])
    if name == "pe_inspect": return inspect_pe(VAULT.work_file(a["project"], a["path"]))
    if name == "pe_patch":
        p = VAULT.work_file(a["project"], a["path"])
        b = VAULT.backup_file(a["project"], a["path"], "before-pe-patch")
        r = patch_pe(p, int(a["offset"]), parse_hex(a["expected_hex"]), parse_hex(a["replacement_hex"]), Path(b["backup"]))
        VAULT.event(a["project"], a["path"], "pe-patch", r); return r
    if name == "forge_inspect":
        with ForgeV27(VAULT.work_file(a["project"], a["path"])) as f:
            return {"path":a["path"],"version":f.version,"entries":len(f.entries),"filesets":f.fileset_count,"bytes":f.size}
    if name == "forge_list":
        with ForgeV27(VAULT.work_file(a["project"], a["path"])) as f:
            n = a.get("contains","").casefold()
            return [{k:e[k] for k in ("index","name","offset","size","type","file_id")} for e in f.entries if n in e["name"].casefold()]
    if name == "forge_extract":
        p = VAULT.work_file(a["project"], a["path"])
        out = VAULT.project_dir(a["project"]) / "reports" / Path(a["output_name"]).name
        with ForgeV27(p) as f: return f.extract(a["entry"], out)
    if name == "forge_replace_file":
        p = VAULT.work_file(a["project"], a["path"]); src = Path(a["source_file"]).expanduser().resolve()
        if not src.is_file(): raise FileNotFoundError(src)
        b = VAULT.backup_file(a["project"], a["path"], "before-forge-replacement")
        r = replace_entry(p, a["entry"], src.read_bytes(), p); r["backup"] = b["backup"]
        VAULT.event(a["project"], a["path"], "forge-replace", r); return r
    if name == "forge_replace_from_forge":
        p = VAULT.work_file(a["project"], a["path"]); sp = VAULT.work_file(a["project"], a["source_archive"])
        with ForgeV27(sp) as f: blob = f.read_entry(f.find(a["source_entry"]))
        b = VAULT.backup_file(a["project"], a["path"], "before-forge-replacement")
        r = replace_entry(p, a["entry"], blob, p); r["backup"] = b["backup"]
        r["source_archive"] = a["source_archive"]; r["source_entry"] = a["source_entry"]
        VAULT.event(a["project"], a["path"], "forge-replace-from-forge", r); return r
    if name == "build_assemble":
        return assemble(VAULT, a["project"], a.get("exe","ACC.exe"), a.get("datapc","DataPC.forge"),
                        a.get("extra") or None, a["destination"])
    raise ValueError(f"Unknown tool: {name}")

def send(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, separators=(",",":")) + "\n")
    sys.stdout.flush()

def main():
    for line in sys.stdin:
        if not line.strip(): continue
        try:
            req = json.loads(line); method, ident = req.get("method"), req.get("id")
            if method == "notifications/initialized": continue
            if method == "initialize":
                send({"jsonrpc":"2.0","id":ident,"result":{"protocolVersion":"2024-11-05",
                    "capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"ac-mod-linux-workbench","version":"1.3.0"}}})
            elif method == "ping": send({"jsonrpc":"2.0","id":ident,"result":{}})
            elif method == "tools/list": send({"jsonrpc":"2.0","id":ident,"result":{"tools":TOOLS}})
            elif method == "tools/call":
                params = req.get("params",{})
                try:
                    result = call_tool(params.get("name",""), params.get("arguments",{}))
                    send({"jsonrpc":"2.0","id":ident,"result":{"content":[{"type":"text","text":json.dumps(result,ensure_ascii=False,indent=2)}],"isError":False}})
                except Exception as exc:
                    send({"jsonrpc":"2.0","id":ident,"result":{"content":[{"type":"text","text":str(exc)}],"isError":True}})
            elif ident is not None:
                send({"jsonrpc":"2.0","id":ident,"error":{"code":-32601,"message":f"Method not found: {method}"}})
        except Exception as exc:
            send({"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":str(exc)}})

if __name__ == "__main__": main()

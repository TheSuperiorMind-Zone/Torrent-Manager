# AC Mod Linux Workbench

Version 1.3.0 — source package for the persistent local AC modding Vault and editing/build pipeline.

## Download source package

The complete tested source package is stored in this repository as:

- `AC_Mod_Linux_Workbench_Source_1.3.0.zip`
- `AC_Mod_Linux_Workbench_Source_1.3.0.sha256`

Download the ZIP from the repository's Code/Files page. The ZIP contains the Python source, MCP stdio server, Forge v27 parser/rebuilder, PE editor, tests, CI workflow, docs and license.

## Capabilities

- Persistent local Vault with separate original and working copies.
- Streaming SHA-256, backups and restore.
- PE32/PE32+ inspection and expected-byte-verified fixed-length EXE patching.
- Forge v27 entry listing, extraction and replacement. Larger blobs are appended on a 0x8000 boundary and entry references are updated.
- Round-trip verification after Forge writes.
- Build folder + ZIP assembly with a SHA-256 manifest.
- Local newline-delimited JSON-RPC MCP server (14 tools).

## Install

Requires Python 3.10+ and no third-party Python packages.

```bash
unzip AC_Mod_Linux_Workbench_Source_1.3.0.zip
cd AC_Mod_Linux_Workbench_1.3.0
chmod +x run.sh
export ACWB_VAULT="$HOME/AC_Mod_Vault"
./run.sh init
./run.sh project-create ACR
```

See the full README inside the ZIP for import, PE patch, Forge replacement, build and MCP configuration examples.

## Important storage boundary

GitHub stores the **source code only**. The persistent Vault containing the user's own `ACC.exe`, `DataPC.forge`, `DataPC_extra_chr.forge`, backups and builds must live on a persistent Linux disk/VM volume. Do not upload game files or extracted game assets to this repository. GitHub Actions runners are temporary and are not a persistent Vault or a ChatGPT-connected Linux server.

The local MCP server requires a compatible MCP host to launch it on the machine that can access the Vault. Publishing this repository does not automatically connect it to ChatGPT account-wide.

## Verification

The source ZIP was CRC-tested. The included automated suite covers synthetic PE/Forge fixtures, Vault import/backup/restore/build and MCP JSON-RPC protocol. Real game archives were not included in this repository or CI tests.

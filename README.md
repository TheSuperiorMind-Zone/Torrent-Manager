# AC Mod Linux Workbench

**Version 1.3.0** — persistent local Vault and verified EXE / Forge v27 editing pipeline.

## Source tree

- `acwb.py` — CLI
- `acwb_lib/vault.py` — persistent Vault, import, backups, hashes and SQLite history
- `acwb_lib/pe.py` — PE32/PE32+ inspection and fixed-length expected-byte patching
- `acwb_lib/forge_v27.py` — Forge v27 index parser, extraction, entry replacement and round-trip check
- `acwb_lib/build.py` — game build folder and ZIP assembly
- `mcp_server.py` — newline-delimited JSON-RPC MCP stdio server (14 tools)
- `tests/` — synthetic PE/Forge fixtures and Vault/MCP tests
- `docs/` — setup and architecture notes

## Install

Python 3.10+; standard library only.

```bash
git clone https://github.com/TheSuperiorMind-Zone/Tools-mod-AC-Rogue-only-for-ChatGPT.git
cd Tools-mod-AC-Rogue-only-for-ChatGPT
chmod +x run.sh
export ACWB_VAULT="$HOME/AC_Mod_Vault"
./run.sh init
./run.sh project-create ACR
./run.sh import ACR /path/to/ACC.exe
./run.sh import ACR /path/to/DataPC.forge
./run.sh import ACR /path/to/DataPC_extra_chr.forge
```

Imported files are copied into `original/` and `work/`. After importing once, all edits use the Vault work copies; the game files do not need to be re-uploaded to a chat for every operation, provided the tool host can access this same Vault.

## Examples

```bash
./run.sh files ACR
./run.sh pe-inspect ACR ACC.exe
./run.sh forge-inspect ACR DataPC.forge
./run.sh forge-list ACR DataPC_extra_chr.forge --contains broom
./run.sh forge-extract ACR DataPC.forge --entry "EXACT/RESOURCE/NAME" --output raw.bin
./run.sh forge-replace-file ACR DataPC.forge --entry "EXACT/RESOURCE/NAME" --source-file ./edited_blob.bin
./run.sh build ACR --exe ACC.exe --datapc DataPC.forge --extra DataPC_extra_chr.forge --out ./ACR_Mod_Build
python3 -m unittest discover -v
```

PE byte patches require an exact expected-byte sequence and a known file offset. The tool does not discover gameplay logic or generate assembly patches automatically. Forge replacement handles archive entry placement/index updates; it does not decode or convert mesh, texture, animation or audio payload formats. A round-trip-valid archive still requires in-game testing.

## GitHub vs persistent Vault

This GitHub repository stores **source code, tests and documentation only**. The user's own `ACC.exe`, `DataPC.forge`, `DataPC_extra_chr.forge`, backups and build outputs remain on a persistent Linux disk or VM volume configured via `ACWB_VAULT`. Do not commit game files or extracted assets.

The MCP server is a local stdio process. A compatible MCP host must launch it in an environment that can access the Vault. Publishing the repository does not create a persistent server, network endpoint, or automatic ChatGPT account-wide connection. GitHub Actions machines are temporary CI runners, not the live Vault.

See [docs/quickstart.md](docs/quickstart.md), [docs/architecture.md](docs/architecture.md), [SECURITY.md](SECURITY.md) and [NOTICE.md](NOTICE.md).

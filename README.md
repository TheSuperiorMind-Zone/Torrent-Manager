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
- `html/ACR_Forge_Chunk_Uploader.html` — browser-side chunk uploader for large Forge files
- `tools/forge_pipeline.py` — chunk assembler, SHA-256 verifier and Forge v27 index scanner
- `.github/workflows/forge-intake.yml` — manual assemble/scan workflow
- `.github/workflows/forge-publish-release.yml` — publishes only validated `*_edited.forge` assets as a GitHub Release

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

## Large Forge transfer path (private repository)

This repository is private. For large archives, use the browser-side uploader instead of the GitHub web file upload:

1. Open `html/ACR_Forge_Chunk_Uploader.html` locally in Chrome or Edge.
2. Create a fine-grained PAT limited to this repository with **Contents: Read and write**. Enter it only in the local HTML page; do not send the token in chat.
3. Select `DataPC.forge` and/or `DataPC_Lisbon.forge`. The default chunk size is 24 MiB.
4. Upload to the side branch `forge-ingest`. The uploader writes `manifest.json` plus chunk blobs in one Git commit.
5. In GitHub Actions, run **Forge intake and scan**, source branch `forge-ingest`. The workflow verifies each chunk SHA-256, reassembles the original file on the runner, validates the Forge v27 index and publishes a metadata-only report artifact.
6. After an edited Forge has been produced and uploaded with a filename ending in `_edited.forge`, run **Publish edited Forge files as a main release**. It assembles, validates and attaches the edited archive to a release targeted at the current `main` commit.

The large raw archives are not committed to `main`. GitHub's regular Git file limit still applies; the release workflow uses release assets instead. The intake workflow does not edit game data by itself: it restores, hashes and indexes the uploaded source so that the exact resource entries can be inspected before a separate edit is applied.

## GitHub vs persistent Vault

This GitHub repository stores source code, tests and documentation on `main`. Large user-supplied archives may temporarily be stored as chunks on the private `forge-ingest` side branch for intake and scanning; edited outputs are distributed as private GitHub Release assets. Do not put complete game archives or extracted assets on `main`.

The MCP server is a local stdio process. A compatible MCP host must launch it in an environment that can access the Vault. Publishing the repository does not create a persistent server, network endpoint, or automatic ChatGPT account-wide connection. GitHub Actions machines are temporary CI runners, not the live Vault.

See [docs/quickstart.md](docs/quickstart.md), [docs/architecture.md](docs/architecture.md), [SECURITY.md](SECURITY.md) and [NOTICE.md](NOTICE.md).

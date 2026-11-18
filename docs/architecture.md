# Architecture

## Persistent Vault

```text
AC_Mod_Vault/
├── projects/ACR/{original,work,reports}/
├── backups/ACR/<UTC timestamp>/
├── builds/
├── reports/
└── vault.sqlite3
```

The Vault is a directory on a persistent filesystem. Set `ACWB_VAULT` to a mounted disk or persistent VM volume, not `/tmp`, an ephemeral container layer, or a GitHub Actions workspace.

## Data flow

1. Import copies each user-supplied file into `original/` and `work/`, recording the original SHA-256.
2. Editing commands operate only on `work/` and create timestamped backups.
3. PE patches require exact expected bytes and preserve file length.
4. Forge v27 edits update a unique named entry, then reopen the archive and verify the exact replacement bytes.
5. Build assembly validates the EXE and Forge indexes, copies selected work files to `Game/`, hashes them, and creates a ZIP.

The EXE is the gameplay/input logic branch. Forge files are the resource branch. For ACR keep `ACC.exe`, `DataPC.forge`, and `DataPC_extra_chr.forge` separate.

## MCP boundary

The MCP server is a newline-delimited JSON-RPC stdio subprocess. A compatible MCP host must launch it on a machine that can access the same Vault. It does not open a network listener.

# Quick start: ACR

1. Install Python 3.10+ on the persistent Linux machine.
2. Clone this repository.
3. Set `ACWB_VAULT` to a persistent disk/VM volume.
4. Create the `ACR` project and import `ACC.exe`, `DataPC.forge`, and `DataPC_extra_chr.forge` once.
5. Run `files ACR` and keep the `original/` copies untouched.
6. Use a disassembler to identify an EXE file offset and exact old bytes before using `pe-patch`.
7. Inspect Forge v27 entries; extract only needed raw resources. A replacement blob must already use the target resource format.
8. Run `build` to create a staging folder and ZIP.

Cloning the source repository on another machine does not copy the Vault, game files, backups or SQLite database. Move the Vault directory separately.

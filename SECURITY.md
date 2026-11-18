# Security

- Keep this repository private unless you intentionally publish the tooling source.
- Never commit game binaries, Forge archives, extracted assets, credentials, tokens or save files.
- Run editing against working copies and keep the originals untouched.
- PE patches require the exact expected old bytes and preserve file length.
- Forge writes update one unique named entry and round-trip verify the replacement. This does not prove that the game will load the modified archive.
- Treat extracted mod data as untrusted bytes. The Workbench does not execute asset payloads.
- Keep the Vault on a persistent disk/volume and maintain an independent backup.

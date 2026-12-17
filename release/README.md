# Tern TV release archive

- **tern-tv-beta-20261217-uiux2.zip** — final audit + UI/UX revision build (2026-12-17), first device pass on NGP45HT, **not yet device-accepted**. Implements `AUDIT.md` and `UI-UX.md`; 116 off-device tests, p4b 16/16 and p11 24/24 on device. SHA-256 `14a8d887c343a9bc174d17382a24bef90f63c230e1465de48e6918190ff0f4c4`. See `tern-tv-beta-20261217-uiux2.release-notes.md` and `docs/device-uiux-20261217.md`.
- **tern-tv-beta-20261217.zip** — accepted beta (2026-12-17); optional hardware decode experimental, default OFF. SHA-256 `7e22e26ef6fc63565df55998c13ec344399d869a8b3f9d9aaadd354ff2484753`. See `tern-tv-beta-20261217.accepted.txt` and `tern-tv-beta-20261217.release-notes.md`.
- **tern-tv-beta-20261215.zip** — previous release, preserved for rollback. SHA-256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

`SHA256SUMS` lists all three zips. Each zip has a sidecar `.sha256`; every zip carries its own `manifest.json` + `manifest.sha256` inside. The 20261217 accepted zip is unchanged.
# Tern TV release archive

- **tern-tv-beta-20261217-uiux.zip** — audit + UI/UX revision build (2026-12-17); **not yet device-accepted**. Implements `AUDIT.md` and `UI-UX.md`; 113 off-device tests. SHA-256 `295e731de87f4813911e92b9f51e4066b31b7a4101ec6ef920ca90e7e7b67ecb`. See `tern-tv-beta-20261217-uiux.release-notes.md`. Device checks remain required before publishing.
- **tern-tv-beta-20261217.zip** — accepted beta (2026-12-17); optional hardware decode experimental, default OFF. SHA-256 `7e22e26ef6fc63565df55998c13ec344399d869a8b3f9d9aaadd354ff2484753`. See `tern-tv-beta-20261217.accepted.txt` and `tern-tv-beta-20261217.release-notes.md`.
- **tern-tv-beta-20261215.zip** — previous release, preserved for rollback. SHA-256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

`SHA256SUMS` lists all three zips. Each zip has a sidecar `.sha256`; every zip carries its own `manifest.json` + `manifest.sha256` inside. The 20261217 accepted zip is unchanged.
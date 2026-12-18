# Tern TV release archive

- **tern-tv-beta-20261217-uiux6.zip** — AUDIT-2 remediation build (2026-12-18), off-device 152/152 tests plus the uiux6 NGP45HT checks; **not yet device-accepted**. N8 partial (dead screens removed + modern fallback; module split deferred); N16 open. SHA-256 `b14b659591e85e06ebe7e14f4b4f85b250b2d70b5609ca532922b59147cb0ed5`. See `tern-tv-beta-20261217-uiux6.release-notes.md` and `docs/audit2-remediation.md`.
- **tern-tv-beta-20261217.zip** — accepted beta (2026-12-17); optional hardware decode experimental, default OFF. SHA-256 `7e22e26ef6fc63565df55998c13ec344399d869a8b3f9d9aaadd354ff2484753`. See `tern-tv-beta-20261217.accepted.txt` and `tern-tv-beta-20261217.release-notes.md`.
- **tern-tv-beta-20261215.zip** — previous release, preserved for rollback. SHA-256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

`SHA256SUMS` lists all three zips. Each zip has a sidecar `.sha256`; every zip carries its own `manifest.json` + `manifest.sha256` inside. The 20261217 accepted zip is unchanged.
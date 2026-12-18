# Tern TV release archive

- **tern-tv-beta-20261218-uiux9.zip** — current build (2026-12-18): retro corner logo corrected to sleek ×1 (same 46×32 screen size as modern; original 52 px header restored), 2 h 10 min soak acceptance PASS (7/7 induced WAN outages recovered on line 1), START 上一台, 睡眠定时, on top of the uiux8 mascot adoption, uiux7 fixes and AUDIT-2. 175/175 tests. SHA-256 `bd315cb4df95ea9dd5395e20aca46e87c27b5d020b35773b83ea0479f03791f1`. See `tern-tv-beta-20261218-uiux9.release-notes.md` and `docs/uiux9-features.md`.
- **tern-tv-beta-20261217.zip** — accepted beta (2026-12-17); optional hardware decode experimental, default OFF. SHA-256 `7e22e26ef6fc63565df55998c13ec344399d869a8b3f9d9aaadd354ff2484753`. See `tern-tv-beta-20261217.accepted.txt` and `tern-tv-beta-20261217.release-notes.md`.
- **tern-tv-beta-20261215.zip** — previous release, preserved for rollback. SHA-256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

`SHA256SUMS` lists all three zips. Each zip has a sidecar `.sha256`; every zip carries its own `manifest.json` + `manifest.sha256` inside. The 20261217 accepted zip is unchanged. Superseded uiux8/uiux7/uiux6/uiux5/uiux4/uiux3 archives were removed from this directory.

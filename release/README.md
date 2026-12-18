# Tern TV release archive

- **tern-tv-beta-20261218-uiux10.zip** — current build (2026-12-18): quick wins on top of uiux9 — clock + battery in the list header (modern + retro), and opt-in 维护 → 自动更新节目源 background source updater (6 h throttle, current-source reload, deferred while playing). Includes uiux9 retro logo fix, 2 h soak PASS, START 上一台 + 睡眠定时, uiux8 mascot and AUDIT-2. 182/182 tests. SHA-256 `be1a5ece04ea4bfccc4296015802eb1885bd7e2e95a4e597a5f708940f5ead6f`. See `tern-tv-beta-20261218-uiux10.release-notes.md` and `docs/uiux10-features.md`.
- **tern-tv-beta-20261217.zip** — accepted beta (2026-12-17); optional hardware decode experimental, default OFF. SHA-256 `7e22e26ef6fc63565df55998c13ec344399d869a8b3f9d9aaadd354ff2484753`. See `tern-tv-beta-20261217.accepted.txt` and `tern-tv-beta-20261217.release-notes.md`.
- **tern-tv-beta-20261215.zip** — previous release, preserved for rollback. SHA-256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

`SHA256SUMS` lists all three zips. Each zip has a sidecar `.sha256`; every zip carries its own `manifest.json` + `manifest.sha256` inside. The 20261217 accepted zip is unchanged. Superseded uiux9/uiux8/uiux7/uiux6/uiux5/uiux4/uiux3 archives were removed from this directory.

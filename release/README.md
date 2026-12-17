# Tern TV release archive

- **tern-tv-beta-20261217-audit.zip** — audit remediation build (2026-12-17); **not yet device-accepted**. Includes all audit code/docs fixes, 95-test off-device suite, unique release builder, THIRD_PARTY notice and Noto Sans SC. SHA-256 `ec74b39f7c97ac46f2b303f50f3a33fe1629dd7631dd47764a8247504be6c243`. See `tern-tv-beta-20261217-audit.release-notes.md`. Device checks are still required before publishing.
- **tern-tv-beta-20261217.zip** — accepted beta (2026-12-17); optional hardware decode experimental, default OFF. SHA-256 `7e22e26ef6fc63565df55998c13ec344399d869a8b3f9d9aaadd354ff2484753`. See `tern-tv-beta-20261217.accepted.txt` and `tern-tv-beta-20261217.release-notes.md`.
- **tern-tv-beta-20261215.zip** — previous release, preserved for rollback. SHA-256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

`SHA256SUMS` lists all three zips. Each zip has a sidecar `.sha256`; every zip carries its own `manifest.json` + `manifest.sha256` inside. The 20261217 accepted zip is unchanged.

# Tern TV release archive

- **tern-tv-beta-20261218-uiux16-full.zip** — current full build (2026-12-18), with the hardware-decode bundle + runtime licence texts: AUDIT-5 S1/S2/S3, F1 hidden lines, F2 variants, L licence package, UX-T/U/V. 264 payload files, 27,587,983 B, sha256 `e47071132c7df6a9990e3bf05fef8c609e7809c472cbc9871d671b28075bc003`. 407 tests, OK (6 skipped).
- **tern-tv-beta-20261218-uiux16-lean.zip** — current lean build (~3.7 MB, no `gate3a-mpv`; hardware decode shows 不可用): 94 payload files, 3,737,611 B, sha256 `02b88edcc2c49c356429bf877db95c7e3115476e99962197030f8ca5dd856ce9`.
- **tern-tv-beta-20261218-uiux16-source.tar** — companion source archive (281,842,225 B, sha256 `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2`). Git-ignored; **upload it next to the zips** (GitHub Release) so the `SOURCE.txt` URL `releases/latest/download/…-source.tar` resolves.
- **tern-tv-beta-20261217.zip** — accepted beta (2026-12-17); optional hardware decode experimental, default OFF. SHA-256 `7e22e26ef6fc63565df55998c13ec344399d869a8b3f9d9aaadd354ff2484753`.
- **tern-tv-beta-20261215.zip** — previous release, preserved for rollback. SHA-256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

Both uiux16 zips have sidecar .sha256 files and an internal manifest.json + manifest.sha256 with a variant field. `SHA256SUMS` lists all four zip entries plus the source archive. Full release notes: `tern-tv-beta-20261218-uiux16.release-notes.md`; per-finding map: `../docs/audit5-remediation.md`.

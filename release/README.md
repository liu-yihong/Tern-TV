# Tern TV release archive

- **tern-tv-beta-20261218-uiux16-full.zip** — current full build (2026-12-18), with the hardware-decode `gate3a-mpv` bundle: AUDIT-5 S1/S2/S3, F1 hidden lines, F2 variants, L licence package, UX-T/U/V. 200 payload files, 27,401,273 B, sha256 `a0003719d67ec52b98d2801fd42368d65c31c7085af3da8bd49e0912b3891928`. 407 tests, OK (6 skipped).
- **tern-tv-beta-20261218-uiux16-lean.zip** — current lean build (~3.7 MB, no `gate3a-mpv`; hardware decode shows 不可用): 94 payload files, 3,736,945 B, sha256 `41cfd5c82306534611985535e8d2dd336c2403d1cb4134ec76b8931be65456c6`.
- **tern-tv-beta-20261217.zip** — accepted beta (2026-12-17); optional hardware decode experimental, default OFF. SHA-256 `7e22e26ef6fc63565df55998c13ec344399d869a8b3f9d9aaadd354ff2484753`.
- **tern-tv-beta-20261215.zip** — previous release, preserved for rollback. SHA-256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

Both uiux16 zips have sidecar .sha256 files and an internal manifest.json + manifest.sha256 with a variant field. `SHA256SUMS` lists all four zips. Full-build licensing caveat: runtime library licence texts and the source archive are not yet generated for the existing gate3a-mpv bundle (see docs/licensing.md); the lean zip under option A ships no third-party GPL binaries. Full release notes: `tern-tv-beta-20261218-uiux16.release-notes.md`; per-finding map: `../docs/audit5-remediation.md`.

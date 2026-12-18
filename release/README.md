# Tern TV release archive

- **tern-tv-beta-20261218-uiux12.zip** — current build (2026-12-18): stability fix for the amber playback-exit error (ARM64 old-LuaJIT render-JIT workaround, overlay state cleanup, clean modern fallback) on top of uiux11 line check, English/pinyin search, volume levelling, listen-only, uiux10 clock/battery + auto-update, uiux9 logo fix + soak PASS + previous channel + sleep timer, uiux8 mascot and AUDIT-2. 195/195 tests. SHA-256 `74ff179a380f43b3bc61348e7e5728095ebaa8d97d79e9b85eb79f7beb651b51`. See `tern-tv-beta-20261218-uiux12.release-notes.md` and `docs/uiux12-fixes.md`. EPG deferred.
- **tern-tv-beta-20261217.zip** — accepted beta (2026-12-17); optional hardware decode experimental, default OFF. SHA-256 `7e22e26ef6fc63565df55998c13ec344399d869a8b3f9d9aaadd354ff2484753`. See `tern-tv-beta-20261217.accepted.txt` and `tern-tv-beta-20261217.release-notes.md`.
- **tern-tv-beta-20261215.zip** — previous release, preserved for rollback. SHA-256 `24f1607355385313e32145d61969b44bd1a078e31d458a56b3ce8721c7b8bb2d`.

`SHA256SUMS` lists all three zips. Each zip has a sidecar `.sha256`; every zip carries its own `manifest.json` + `manifest.sha256` inside. The 20261217 accepted zip is unchanged. Superseded uiux11/uiux10/uiux9/uiux8/uiux7/uiux6/uiux5/uiux4/uiux3 archives were removed from this directory.

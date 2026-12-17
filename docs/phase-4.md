# Tern TV — Phase 4: release hardening

**Status (2026-12-15): Phase 4b done — release packaging + repeatable deploy + consolidated regression + bitmap soak.**

## Phase 4a — packaging and deployment
- `tools/build_release.py` assembles `release/tern-tv-beta-20261215.zip` from `src/`, `assets/fonts`, `assets/licenses`, `fonts.conf`, `deploy/tern.gptk`, the launcher, icon, gamelist entry, `INSTALL.txt`, `docs/`, and root README; writes `manifest.json` + `manifest.sha256` (per-file sha256) inside the zip.
- `tools/deploy_to_device.py`: repeatable SSH deploy through the existing `work/tv_migration/bin/dev.py` (uses `$env:TV_SSH_PW`, never stores it). It stops emustation, uploads current src/fonts/licences/fonts.conf/gptk/launcher/icon, chmod 755 launcher, checks Lua loadfile, restarts ES. It does not overwrite state files (settings/goodlines/favorites/recents/resume).
- `deploy/INSTALL.txt` documents SD/SSH install: extract zip to `/storage/roms`, chmod launcher, add gamelist entry only on a clean install (the installed device already has it).
- `docs/backlog.md` updated: modern-theme visual chrome = **wanted, not dropped, not currently forced next** per user clarification.

## Verification
- Build: 26 payload files, 28 zip entries, 3,084,043 bytes; `zipfile.testzip()` None.
- Final build after docs: see manifest/sha in verification/phase4a-release-notes.md.
- `deploy_to_device.py` executed end-to-end: TV_SYNTAX_OK, BITMAP_OK, ES=active. It uploaded the same current src/assets; state files untouched.
- Device hashes after deploy were compared with manifest for tv.lua / bitmap.lua / tern-tv.sh.

## Remaining (not done)
- Retro tail: completed in Phase 6 (2026-12-16) — mono Fusion atlas, scanlines, splash, lazy glyph fallback.
- Wanted backlog: modern-theme visual chrome (see `docs/backlog.md`).
- Optional parity candidates: add-source dialog, hidden groups, start mode/auto-play.

## Phase 4b — consolidated regression + bitmap soak
- `spike/p4b_regression.sh`: on-device consolidated UI/settings/source/failover regression against temp TERN_HOME; 16 PASS / 0 FAIL (`verification/p4b_regression_run.txt`, screens `p4b_01…05`).
- `spike/p4b_bitmap_soak.lua`: 360 full bitmap frames: CPU 13.04 s, VmRSS 94,608→94,656 KB (+48 KB), Lua heap 4191→4193 KB → stable. See `verification/phase4b-regression-notes.md`.
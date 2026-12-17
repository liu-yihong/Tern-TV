# Tern TV — Phase 14: IPTV sources, optional extras, in-app updater (2026-12-17)

**Status: done.** Added 8 curated IPTV playlists to `/storage/roms/TV` from Guovin IPTV-API, YueChan/Live and iptv-org/iptv, plus a safe updater reachable as **节目源 → Y 更新** and `/storage/roms/ports/tern-tv/update_sources.sh`.

## Sources deployed
See the full table/survey in `docs/iptv-sources.md`. Summary:
- `guovin_api.m3u` — Guovin official Pages result, 803 ch / 38 tabs (newest Guovin, 2026-10-12).
- `guovin_full.m3u` — Guovin raw `gd` full snapshot, 1584 ch (optional extra, 2026-08-27).
- `yuechan_gntv.m3u` — YueChan/Live GNTV, 90 ch; `yuechan_hunan.m3u` — YueChan Hunan.txt as TXT-in-.m3u, 90 ch (optional extra).
- `iptvorg_zho.m3u` — iptv-org Chinese-language, 238 ch; `iptvorg_hk.m3u` 18, `iptvorg_tw.m3u` 32, `iptvorg_us.m3u` **1538 ch / 78 tabs** (US channels exist and were deployed; many may be US-geo-restricted).
- Existing `guovin2.m3u` + `live.m3u` unchanged; current selected source stays `guovin2.m3u`.
- Not deployed: YueChan `IPTV.m3u`/`CUTV.txt` (all rtp:// multicast), iptv-org `countries/cn` (covered by zho), global `index.m3u` (too large).

## Updater
- `deploy/update_sources.sh` → installed `/storage/roms/ports/tern-tv/update_sources.sh` (mode 755, sha256 `389777e4…`); included in release + deploy tooling.
- **Keep existing on failure:** each download goes to `/storage/roms/TV/.update.<pid>/<name>`, validated (non-empty ≥300 B, not HTML/error, ≥10 URLs), then atomically `mv`ed over the destination. Any failure deletes only the temp file and leaves existing files untouched.
- **In-app:** source picker **Y 更新** runs the updater, shows a message, refreshes the list, and if the current source was updated OK reparses it (logs `loaded playlist` + `source switched`). Hints in modern + bitmap themes updated.
- Output for SSH: per-source `OK`/`FAIL`, `SUMMARY ok=N fail=M`, exit code = failures.
- Tests: success 8/8; all-URLs-broken fallback 0/8 exit 8, `sha256sum -c` all 10 files OK, no temp left; in-app Y update 8/8, message `已更新 8 个节目源`, current `guovin_api` reloaded to 803 ch; in-app Y failure path shows `更新失败：不可用或网络错误（原节目源已保留）` and all 10 hashes unchanged. Transcript: `verification/p14_updater_test.txt`; screenshots `p14_sources_updated_msg.png`, `p14_update_fail_msg.png`, `p14_sources_picker_10.png`.
- Bug caught while testing: reload check compared display basename (`guovin_api`, extension stripped) to updater name (`guovin_api.m3u`), so first Y test didn't reload current source. Fixed (strip extension from OK name too); second run logs reload + source switched.

## Compatibility / regressions
- About screen now **Phase 14**. Added `Y` handling only in source picker; no existing key semantics changed.
- Source picker bitmap limits: 10 rows + message at y=328 fit inside 512×384 panel; hints include Y 更新 (verified amber screenshot).
- Updater handles per-source failures independently; only 8 managed files are touched.
- Feature regression **23/23**, baseline p4b **16/16** (`verification/p14_feature_regression_run.txt`, `p14_full_regression_run.txt`).
- Baseline test update after adding sources: p4b assumed `live.m3u` was the 2nd source in the picker; with 10 sources the first run gave 13/16. Changed the source-switch step to locate `live.m3u`'s index dynamically from `/storage/roms/TV/*.m3u`; kept the menu-based 刷新当前源 step unchanged. Final run 16/16. The temporary mistake changing the refresh step to picker navigation was reverted.
- Release archive and hashes: `verification/phase14-release.txt`. Installed hashes verified; user state files unchanged; TV folder has 10 files, ES active, no app processes.

## Notes / limits
- Third-party lists can be offline/geo-blocked; US channels are often US-only; `[Geo-blocked]`/`[Not 24/7]` markers stay in channel names for transparency.
- `yuechan_hunan` first sampled stream timed out; kept as optional extra per request; if it proves unusable in practice it can be removed or excluded from updater.
- Guovin upstream is not currently refreshing (latest official output 2026-10-12); guovin_full is older (2026-08-27).

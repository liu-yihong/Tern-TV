# uiux21 — LAUNCH-ABOUT-MUTE release record (prepared awaiting publication)

**Status: release prepared — awaiting publication (not yet published; no uiux21 CI run or device verification claimed).** Final artifacts are built in `release/` and verified locally. `uiux20` (published 2026-12-19T07:09:38Z, tag `uiux20` = `a52f332`) remains the latest published release. **No `uiux21` tag or GitHub release exists yet.**

**Build:** `tern-tv-beta-20261223-uiux21` — `Tern TV 2026.12.23 (uiux21)`, `Config.APP_SEQ = 21`, `min_seq` stays 18, version `2026.12.23`, label `uiux21`, bundle `e02791f8e6bf`. **Final build commit:** `28683bc`; **target tag:** `uiux21` (not created yet). `VERSION` in both zips: `build=tern-tv-beta-20261223-uiux21`, `seq=21`, `version=2026.12.23`, `label=uiux21`, `commit=28683bc`. The hardware bundle and the old-name uiux16 source archive are unchanged; this is the LAUNCH-ABOUT-MUTE feature release on the published uiux20 self-update service.

## Final artifacts

| Asset | Payload | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20261223-uiux21-full.zip` | 288 payload files | **27,707,643 B** | `4b58828b9700fec59e51d5b79769f16a4211bada22f7ce9fc60eb9756578b23a` |
| `tern-tv-beta-20261223-uiux21-lean.zip` | 118 payload files | **3,857,245 B** | `0dafcecef2ea6f2131cbc8ea9ac221c924cb22cc973adaf90498246599bc78f0` |
| `tern-update.json` | metadata | **1,011 B** | `8d4c6b037331ecd77a5b8293980696916b85574a71a0be704a141ccf4f25be79` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips: `--verify` OK (288 full / 118 lean payload files); `tern-update.json`: `--verify-update-json` OK. Full zip 290 / lean zip 120 entries including `manifest.json` + `manifest.sha256`; manifest created `2026-12-19T08:09:55Z`, VERSION commit `28683bc`.
- `tern-update.json`: schema 1, seq 21, version 2026.12.23, label uiux21, min_seq 18, `published=2026-12-19T08:10:01Z` (build/generation time), `bundle_id=e02791f8e6bf`, tag-pinned uiux21 URLs; `notes_zh` = `新增主题开机动画与开关机音效（设置 → 外观可调）；播放时 L2+R2 同按静音；关于页改为概览/系统/许可/致谢四页。` / `退出前显示今日观看时长与主题告别画面；启动/退出动画与音效可分别关闭。`.
- `release/SHA256SUMS` now **1,870 B, sha256 `f8e5298ca9198f63d0602707b848d2adb1c9c105b0e2f19063c41710acb1cb46`**: all old lines kept; appends uiux21 full/lean/`tern-update.json`. **`tern-update.json` appears four times:** `1b16e638…` uiux18, `33b75f5c…` uiux19, `091dd0c6…` uiux20, **`8d4c6b03…` uiux21 current**. Old lines/historical source line unchanged; the old duplicate `tern-update.json` lines naturally differ from the current local JSON.
- Two zip `.sha256` sidecars are 104 B each (full sidecar sha256 `874fb4462e679768c380c72f46a056519cc8ee71cf40a98a8836c9c42e712bb6`; lean sidecar sha256 `7d247c5510b846cf8133e9c44955f92229e340c9cf5b2431220e4a43d009d04d`).
- Release set: **9 assets = 7 uploaded + 2 auto-generated source archives** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 1,870 B, reused old-name source archive, and `tern-update.json` uploaded last while draft. Source archive is the identical uiux16 bytes under its original filename; hardware bundle unchanged (`bundle_id` e02791f8e6bf).

## Features (LAUNCH-ABOUT-MUTE, design guide [LAUNCH-ABOUT-MUTE.md](../LAUNCH-ABOUT-MUTE.md))

- **Mute (§3):** L2+R2 within 200 ms toggles mpv mute while restoring the pre-chord volume step; a single R2 remains a volume step; a single volume press while muted unmutes then changes the level. 静音 OSD, crossed-speaker badge (list/playback/volume OSD), ` · 静音` channel-banner suffix, `L2/R2 音量 · 同按 静音` hints. Mute is never persisted; restart starts unmuted; volume debounce persists only the restored level.
- **Boot animation (§1):** five themes (modern + dos386/amber/green/mono) with real startup sequences; speed 快/标准/怀旧 = 1.5/3/6 s; frequency 每次/每天第一次; fresh installs default to animation (standard/always); `TERN_SPLASH_MS=0`/FAST disables it; auto-play can start behind the animation (muted until reveal; connection wait capped at 6 s); any key skips; DOS 386 SELECT opens settings; About 概览 X replay. Legacy migration: `splash=0`→off, `splash=1`+`detail=0`→simple, `splash=1`→animation, duration-only fixtures→simple; legacy card remains 简洁. Update-restart still skips splash.
- **Boot/quit sounds:** on-device synthesised clips (`bootsound.lua`); modes 关/仅开机/仅退出/开机和退出; default off; no sound when muted or volume 0; skip aborts the player; deterministic generator/cache.
- **About tabs (§2):** 概览/系统/许可/致谢 with L1/R1. 概览 retains version/edition/slot/update hint, start-up time, counts, mascot; X replays boot animation. 系统 lists bootinfo facts and Y exports `/storage/roms/TV/tern-diagnostics-<date>.txt` (settings + last 200 `tern.log`/`launcher.log` lines, URL queries/userinfo redacted). 许可 shows GPL notice, QR (segno 29×29 v3/M, 4-module quiet zone), X opens `LICENSE`; full edition adds `SOURCE.txt` line + Y. 致谢 shows generated credits (base; full adds hardware-decode components + 63 runtime packages from `LIBRARIES.tsv`). uiux19/20 About A check-in-place and update-dialog return preserved.
- **Quit flow (§4):** quit dialog shows real today's watch time and last channel; `quit_anim` controls themed goodbye (≤1 s, any key, sign-off by hour); sleep/dark exits silent; save-failure line kept. Launcher exports `TERN_MPV_BIN`, `TERN_GPTOKEYB`, `TERN_LAST_RUN`.
- **Settings/migration:** 启动画面 (开机动画/简洁/关), 开机动画速度, 开机动画频率, 退出动画, 开关机音效; legacy splash keys migrated by `src/bootconfig.lua`.

## Verification

- **510 tests, OK (13 skipped on Windows)** = prior 461 + 49 new: `test_uiux21_about.py` 12 (bootinfo, QR/credits generator, four tabs, license/source viewer, diagnostics redaction, replay, watch helpers), `test_uiux21_boot.py` 19 (migration, speeds/frequency/themes, skip/auto-play/6 s cap/replay, sounds, quit dialog/goodbye/silent paths/watch persistence), `test_uiux21_mute.py` 18 (chord cases, OSD/badge/banner/hints, persistence, wired keys).
- 21 application source modules; `src/tv.lua` **2,400 lines** (cap 2,400; 65 extra top-level local slots, first failure at 66); glyph atlases **974/974/6588**; SPDX **96 covered / 74 public** (`tools/add_spdx_headers.py --check` OK); `requirements-dev.txt` adds `segno==1.6.6` (dev/build only); `tools/gen_about_data.py --check` OK; `tests/run_baseline.py` 4 pass / 56 fail / 4 errors (unchanged).
- **65-capture snapshot matrix (5 themes × 13 states):** not claimed unchanged for uiux21 — the boot, About, mute and quit screens intentionally changed; the new 510-test suite adds targeted UI coverage for them. No new snapshot-parity result is claimed.
- **No uiux21 device verification, CI run, publication, anonymous-URL/digest check or GitHub asset-digest check is claimed yet.**

## Publish checklist (do not mark published until verified)

1. Create tag `uiux21` at the release commit and a **draft** GitHub release; title `Tern TV beta 2026-12-23 — uiux21: boot animation, About tabs, mute and calm quit (full + lean)`; paste [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md).
2. Upload the 7 assets: full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` (1,870 B), reused old-name source archive, and **`tern-update.json` last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux21 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON build/seq/label/bundle match; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. Do not add published/CI/device claims before then.

## Device validation plan (pending; not claimed)

On NGP45HT with state backup + five state-hash restore: (a) uiux20→uiux21 update from About A (available dialog → 下载并安装 → ready → 立即重启 → `app/b` seq21, splash skipped for update restart, toast `已更新到 Tern TV 2026.12.23 (uiux21)`, list resumed, About latest in place, rollback row uiux20, state restored); (b) five boot themes, speed/frequency, skip, auto-play behind animation, replay, `TERN_SPLASH_MS=0`; (c) boot/quit sound modes, default off, mute/volume zero; (d) mute chord in list/playback, OSD/badge/banner/hints, single volume behavior; (e) About tabs: QR scan, LICENSE viewer X, full SOURCE.txt Y, diagnostics path and redaction, credits full vs lean; (f) quit dialog watch time/last channel, quit_anim on/off, any-key goodbye, sleep/dark silent; verify ES active/no stray processes. Planned evidence path: `verification/uiux21-update-20261219/` (git-ignored). **Plan only — no device PASS is claimed.**

## Limits / history

Update JSON is not signed (HTTPS to GitHub plus sha256 over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only. `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. uiux19/uiux18/uiux17 history and final hashes remain in their release records and `release/SHA256SUMS`; uiux20 is the previous published release. Design guide: [LAUNCH-ABOUT-MUTE.md](../LAUNCH-ABOUT-MUTE.md); release notes: [release/tern-tv-beta-20261223-uiux21.release-notes.md](../release/tern-tv-beta-20261223-uiux21.release-notes.md); prepublish state in [release/README.md](../release/README.md) and [README.md](../README.md).

# Tern TV uiux18 — in-app updates release (2026-12-20)

**Build:** `tern-tv-beta-20261220-uiux18` — `Tern TV 2026.12.20 (uiux18)`, `Config.APP_SEQ = 18`, supersedes uiux17. **Commit:** `cb4ec27` (tag `uiux18`).
**Status: release prepared — not yet published.** All final artifacts exist and are verified; publication (draft → upload → `--draft=false --latest`) and the uiux18 `Tests` run are to be verified after this docs commit is pushed. No published status or CI run ID is claimed here.
**Feature reference:** [docs/selfupdate.md](selfupdate.md); design record: [APP-UPDATE-GUIDE.md](../APP-UPDATE-GUIDE.md); release body: [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md); notes: [release/tern-tv-beta-20261220-uiux18.release-notes.md](../release/tern-tv-beta-20261220-uiux18.release-notes.md).

## Release artifacts (final)

| Asset | Payload / contents | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20261220-uiux18-full.zip` | full build, **274 payload files**, with hardware-decode bundle + runtime licence texts | **27,632,145 B** | `80b058a29a458766410ffaf4bfe39c944927ad3d6fad9d3e7b3dec990df4b12a` |
| `tern-tv-beta-20261220-uiux18-lean.zip` | lean build, **104 payload files**, no `gate3a-mpv` | **3,781,777 B** | `efa978ad017aa18b813d6c9385863c6bfb2cc3f466bff64c12133a88216430bf` |
| `tern-update.json` | fixed-name update metadata (schema 1, seq 18, min_seq 18, bundle_id `e02791f8e6bf`, tag-pinned lean/full URLs) | **942 B** | `1b16e6386196cbf0aa313193a3932695410421c0d31850b9ea91172f48b52607` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused source archive — identical uiux16 bytes under the original uiux16 filename | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

`SHA256SUMS` (997 B) lists the eight zip entries plus the source archive and `tern-update.json`; the two uiux18 zip `.sha256` sidecars (104 B each) are attached. The source archive keeps the old filename; no new-named source tar or sidecar exists. The final build is verified: `--verify` OK for both zips (274/104 payload files), `--verify-update-json` OK for `tern-update.json`; `release/SHA256SUMS` entries all match. Payload grew from 269/99 to 274/104 (+`VERSION`, `run.sh`, `selfupdate.sh`, `src/selfupdate.lua`, plus the updated docs).

The release set is **9 assets: 7 uploaded + 2 auto-generated source archives** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS`, the reused source archive, and `tern-update.json`. Upload `tern-update.json` **last** while the release is a draft; then publish `--draft=false --latest`. (`tern-update.json`'s `published` field `2026-12-19T06:01:48Z` is the build/generation time, not a publication claim.)

## What changed vs uiux17

- **In-app app update:** 设置 → 维护 → `检查新版本` / `自动检查新版本` (default on; at most once per 24 h; only while idle) / `回退到上一版本` (only if an older usable copy exists), appended after the original maintenance rows so existing indices stay stable. About shows `程序: <base|app/a|app/b> · uiux18` and `检查新版本：A`; the main menu gets `设置 ●` only while an update is available or ready. Dialogs show `notes_zh` + size, `BYTES`/`STEP` progress with `B 取消`, then `下次启动时` / `立即重启`; restart skips the splash and reopens the playing channel. See [docs/selfupdate.md](selfupdate.md).
- **Slots/stub:** stable stub `ports_scripts/tern-tv.sh` (`deploy/stub.sh`) runs the highest non-bad `seq` among base, `app/a`, `app/b`; trial starts, `app/bad`, `app/rolled_back`, rc=75 restart, and `gate3a-mpv.new/.ready` bundle swap. Slot-aware `run.sh` (`deploy/tern-tv.sh`) uses `TERN_APP_DIR` for script/input-conf/tern.gptk, generates a per-run fontconfig, exports `TERN_BUNDLE_ID`, and exits 75 before crash/fallback logic. `selfupdate.sh` (`deploy/selfupdate.sh`) implements `check`/`fetch`/`stage-app`/`stage-bundle` with curl HTTPS allowlist + wget fallback, size/sha256 verification, `manifest.sha256` checking, path safety and exFAT-safe renames. State, settings, logs and sources remain in `ports/tern-tv/`; app copies share one `gate3a-mpv`.
- **Release/verify:** generated `ports/tern-tv/VERSION` (`build`, `seq`, `version`, `label`, `commit`) in both zips; `--update-json` produced `tern-update.json` with filtered-shipped `bundle_id=e02791f8e6bf`, real sizes/sha256, `seq=18`, `min_seq=18`, `published`, `notes_zh`. `--verify` accepts pre-uiux18 legacy zips and parameterised config/previous-seq checks; `--verify-update-json` verifies URL/size/hash/bundle/previous seq. Hardware bundle and source inputs are unchanged: identical uiux16 source archive reused under its old filename, attached to uiux18 as well.

## Verification record

- **Off-device:** `tests/run_tests.py`: **458 tests, OK (13 skipped on Windows)** — existing 407 + `test_selfupdate_lua.py` 28 + `test_selfupdate_release.py` 23 (7 bash/unzip-gated on Windows). Baseline `4 pass / 56 fail / 4 errors` unchanged. `tools/add_spdx_headers.py --check`: OK, 81 covered files (59 public). `src/tv.lua` 2,379 lines (cap 2,400), 10 source modules, 74 extra local headroom; glyphs regenerated 938/938/6624. 65-capture 5-theme × 13-state snapshot parity unchanged from the uiux17 split (see [docs/renderer-split.md](renderer-split.md)).
- **Device §12 readiness (read-only snapshot, NGP45HT):** BusyBox `unzip -l` has exactly 3 header lines and `awk 'NR>3 {print $4}'` yields complete paths; curl 7.86 supports `--proto`/`--proto-redir` and GitHub HTTPS redirects (lean 3.75 MB in 1.91 s); BusyBox `sha256sum -c -` works on the selfupdate app/bundle subsets; `df -kP` + `awk 'NR==2 {print $4}'` works; GNU bash 5.2/sed/grep/awk/date are compatible; installed bundle id is `e02791f8e6bf`. See `verification/in-app-update-20261219/section12-readiness.md` (git-ignored).
- **Device §12/selfupdate sandbox + candidate smoke (NGP45HT, final report: PASS):** exFAT replace-a-running-script by rename, replace-an-open-file, and directory swap with open file PASS; `check`/`fetch` via local HTTP, `stage-app` into slot a, stub higher-seq pick, `rc=75` passthrough through `run.sh` (6 loops, 0 hw fallback, 0 base picks) PASS. The **candidate** uiux18 full zip (`1ceacd98…`, 273 manifest files, `commit=99fbb54`) was clean-installed via the stub and booted `Tern TV 2026.12.20 (uiux18)` in `mode=hw`/rkmpp-copy: amber splash/list, 1584 channels, startup 440 ms / render 50 ms, resumed 湖南卫视, `lua_errors=0`, `gptokeyb_exited=0`; graceful exit rc=0; five state hashes restored, ES active, brightness 204, no processes; uiux18 full left installed. The candidate differs from the final full zip by **docs only** (`1ceacd98…` → `80b058a2…`): final 274 payload files vs 273. Evidence: `verification/in-app-update-20261219/device-report.md` and `device-*.txt` (git-ignored).
- **Expected final behaviour:** uiux18 final full/lean are `--verify` OK and carry the same app code as the smoke-tested candidate; the final zips were not installed again after the docs-only rebuild. The candidate's boot-time auto-check logged a graceful `FAIL network rc=22` (no public uiux18 `tern-update.json` yet); `.selfupdate` was cleaned so the 24 h gate will not suppress a retry. **Not yet exercised on device:** `stage-bundle` (bundle unchanged), trial/rollback, and the full prerelease `TERN_UPDATE_URL` UI download→restart→rollback rehearsal — do these before relying on the next update-bearing release.

## How to update from uiux17 (manual, once)

1. Stop EmulationStation/Tern TV; back up `/storage/roms/ports/tern-tv/` state and keep a previous zip for rollback.
2. Install the uiux18 full or lean zip with `deploy/INSTALL.txt` over `/storage/roms`. `ports_scripts/tern-tv.sh` becomes the stub; `ports/tern-tv/` gains `VERSION`, `run.sh`, `selfupdate.sh`. Keep `gate3a-mpv` for the full edition; remove it for lean.
3. Boot once: About shows `程序: base · uiux18`; `设置 → 维护 → 检查新版本` (or About → A) can then check GitHub. uiux17 has no self-update code, so this first step cannot be done in-app.
4. Future releases use `seq > 18` with `min_seq = 18` and `tern-update.json` at the latest-release URL. To undo the manual install, restore the backup/reinstall uiux17 and remove `ports/tern-tv/app/` if it exists.

## Limits (phase 3 deferred)

- No signature on `tern-update.json` — trust is HTTPS to GitHub plus a sha256 fetched over the same channel (corruption protection, not a compromised account); no mirrors.
- No lean→full hardware-bundle download (`硬件解码（实验）` stays `不可用` on lean); no restart-free hot reload. Full editions fetch the full zip only when `bundle_id` differs from `TERN_BUNDLE_ID`.
- First self-updating release is uiux18 (`min_seq=18`); state formats must remain readable by the previous release or `min_seq` must be raised and noted.
- Update is GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Checks never interrupt playback; auto-check max once per 24 h.

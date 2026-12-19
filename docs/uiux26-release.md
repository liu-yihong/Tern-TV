# uiux26 — AUDIT-6 remediation release record (PUBLISHED 2026-12-19T21:53:49Z)

**Status: PUBLISHED 2026-12-19T21:53:49Z** — release 489481455; tag `uiux26` = `0af5f3c`; build commit `3d95d9a`; not draft/prerelease; latest; 9 assets = 7 uploaded + 2 auto. Anonymous latest/download URLs for full/lean/update returned 200 with matching SHA-256; `SHA256SUMS` 200; source HEAD 200 (281,842,225 B); GitHub asset digests and JSON seq 26/label/bundle match. GitHub Actions `Tests` green at `0af5f3c`: uiux26 branch run [50544459491](https://github.com/liu-yihong/Tern-TV/actions/runs/50544459491), main run [50544457082](https://github.com/liu-yihong/Tern-TV/actions/runs/50544457082) (both success 2026-12-19T21:53Z); `ef43812` run 50544074550 also success. **uiux26 device validation (Task-75) is partial:** update PASS; T1/T3/T7/UX-W/UX-Z PASS; T4 cleanup FAIL (app.zip remains; old uiux25 updater) and T5 SOURCE FAIL (SOURCE.txt old uiux18; SOURCE-full.txt correct) — both fixed in uiux27 boot migration; no full uiux26 device PASS claimed.** uiux25 is the previous published release; its device validation PASS (Task-65) remains history. §6 Beyond IPTV/radio deferred; §5 not implemented except UX-Z rollback toast.

**Build:** `tern-tv-beta-20261228-uiux26` — `Tern TV 2026.12.28 (uiux26)`, `Config.APP_SEQ = 26`, `min_seq` stays 18, version `2026.12.28`, label `uiux26`, bundle `e02791f8e6bf`. **Final build commit:** `3d95d9a`; **tag:** `uiux26` = `0af5f3c` (published 2026-12-19T21:53:49Z). `VERSION` in both zips: `build=tern-tv-beta-20261228-uiux26`, `seq=26`, `version=2026.12.28`, `label=uiux26`, `commit=3d95d9a`. Content: **AUDIT-6 remediation — T1–T7, UX-W–Z, hygiene** — plus the audit report/evidence (`AUDIT-6.md`, `audit6-evidence/`, `audit6-ui-evidence.png`), docs and tests; no other product code changes. Hardware bundle and old-name uiux16 source archive unchanged.

**Rebuild history (final):** initial uiux26 build (`82db13e`) failed Linux CI on T5 (real `stage-app` bug copied `SOURCE-full.txt` from a removed temp dir). Fixed in `ef43812` (T5 full-edition lean SOURCE-full path + Linux CI bundle guards); rebuilt from snapshot `3d95d9a`; old release 489476167 removed/replaced. Final tag/main `0af5f3c` (2026-12-19T21:53:49Z): CI green — uiux26 run 50544459491, main run 50544457082 (both success 2026-12-19T21:53Z); `ef43812` run 50544074550 success. Old assets were replaced. **Device validation partial (Task-75): update PASS; T1/T3/T7/UX-W/UX-Z PASS; T4/T5 FAIL — fixed in uiux27 boot migration; no full uiux26 device PASS.**

## Final artifacts

| Asset | Payload | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20261228-uiux26-full.zip` | 296 payload files | **27,796,979 B** | `7f4bd6ab9d2d691108b4a9d94fe30f2e8e4da89c3942053c584ea0ae0546a23b` |
| `tern-tv-beta-20261228-uiux26-lean.zip` | 126 payload files | **3,946,669 B** | `c1fabb594e05941c6dacff4b5c5ec5b73f6c51601403faa65bd98a09939bc51c` |
| `tern-update.json` | metadata | **986 B** | `1f06b3c72f2e6def3d1f0b605981c2b3bb91a96222df4715fe76c51486c45009` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips: `--verify` OK (296 full / 126 lean payload files); `tern-update.json`: `--verify-update-json` OK. Full zip 298 / lean zip 128 entries including `manifest.json` + `manifest.sha256`; manifest created `2026-12-19T21:51:21Z`; VERSION commit `3d95d9a`.
- `tern-update.json`: schema 1, seq 26, version 2026.12.28, label uiux26, min_seq 18, `published=2026-12-19T21:51:29Z` (build time), `bundle_id=e02791f8e6bf`, tag-pinned uiux26 URLs; `notes_zh` = `修复 AUDIT-6 发现：告别动画重绘、更新失败一致性、诊断导出隐私、更新清理与 SOURCE 版本、自动检查触发、R2 音量键与界面细节。` / `修复多项稳定性、隐私与界面问题（AUDIT-6）。`.
- `release/SHA256SUMS` now **3,325 B, sha256 `64652d9aea9424633bee06bb290ee1d9651853553df1413c0261872ddd46ef41`**: 34 lines; all old lines kept; appends uiux26 full/lean/`tern-update.json`. **`tern-update.json` appears nine times:** uiux18 `1b16e638…`, uiux19 `33b75f5c…`, uiux20 `091dd0c6…`, uiux21 `98519f17…`, uiux22 `3df7e05e…`, uiux23 `51b1eba6…`, uiux24 `9caa27ef…`, uiux25 `13590e5f…`, **uiux26 `1f06b3c7…` current** (use the uiux26 line). Prior copies: 997 / 1,288 / 1,579 / 1,870 / 2,161 / 2,452 B (uiux18–uiux23), 2,743 B (uiux24), 3,034 B (uiux25); current is 3,325 B. Old duplicate `tern-update.json` lines mismatch the overwritten local JSON as expected; the uiux26 lines hash-match locally.
- Sidecars 104 B each: full sidecar sha256 `3b162014edcb6c35b5fa672662caf7df94ab55c37ff4290f0b7ba7242795cd04`; lean sidecar sha256 `6006f873879e29fcc97785df8e957c9ab69a60c87ba90a55ee079e22c5d1a714`.
- Release set: **9 assets = 7 uploaded + 2 auto-generated source archives** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 3,325 B, reused old-name source archive, and `tern-update.json` uploaded last while draft. Source archive is identical uiux16 bytes under its original filename; hardware bundle unchanged (`bundle_id e02791f8e6bf`).

## Fix list — AUDIT-6 remediation

- **T1 goodbye animation:** `goodbye_tick` calls `api.draw_goodbye()` every 80 ms tick (stops if drawing ended the goodbye); per-theme frames differ at 0.1 s vs 0.6 s; any-key still aborts.
- **T2 commit-last updater:** fetch app → if bundle needed fetch full → `stage-bundle` → `stage-app`; bundle fetch/stage failure commits no slot/trial; `stage-app` failure after bundle removes `gate3a-mpv.new` + `SOURCE-full.staged`.
- **T3 diagnostics privacy:** `Util.redact_url_path` / `redact_diagnostics_text` reduce every diagnostics URL to scheme+host+port+extension (`http://line.example.tv:8080/…/*.ts`), so Xtream `/live|movie|series/<user>/<pass>/…` credentials are gone; `redact_url`/`redact_text` stay unchanged for logs.
- **T4 cleanup:** `app.zip`/`full.zip` deleted after stage; per-SHA `.part` names; legacy fixed parts cleaned; `gate3a-mpv.old` removed only on the first start of a matching trial (not rollback/other builds).
- **T5 SOURCE:** `SOURCE-full.txt` (full-variant text) ships in both zips; `stage-bundle` stashes full `SOURCE.txt`; `stage-app` installs matching full SOURCE for full-edition updates; `build_release --verify` checks Build/Variant/placeholders/GPL text.
- **T6 auto-check:** `finish_stop()` and failed-play list returns call `auto_check_on_list()` (env gate `TERN_SELFUPDATE_AUTOCHECK≠0`); 24 h stamp still suppresses repeats; initial idle still waits 15 s.
- **T7 R2:** `b`/`B` no longer close About/licence viewer; `v`/`b` route to `Volume.volume_key`; only B/START/SELECT close.
- **UX-W/X/Y/Z:** mute badge right-anchored `\an6` + 20 px inside its box; two-line credit rows (name+licence first, version/file dimmed second; modern 12 / retro 8 rows); mascot inside borders in quit dialog; overview copy `许可：GPL-3.0-or-later · 见“许可”`; quit last-channel fallback from `resume.txt`; manual rollback toast `已回退到 <label>` once.
- **Hygiene (all in uiux26):** `bootinfo` uses LuaJIT FFI `statvfs` on Linux, with the **df fallback regex fixed** (captures total/avail when FFI is unavailable/off Linux); `bootsound` prunes old generator-version WAVs and uses `capture=false` for detached players; **watch-time midnight split implemented in `src/quit.lua`** (`test_audit6_hygiene.py` 7 tests: post-midnight split, stop directly after midnight, add after midnight, seconds accrual, day change while idle, multi-midnight, day flip without reaching boundary); `tv.lua` 2,400 lines; 21 application source modules.
- **§6 Beyond IPTV/radio — DEFERRED (not in uiux26):** no radio source or other new source type is implemented; **`radio-stations.m3u` is not committed** (left untracked; the audit's suggested station list). Do not treat it as part of the build or a shipped source.
- **§5 suggested new functions — NOT IMPLEMENTED**, except the UX-Z manual rollback toast. No What's new, no issue QR, no 7-day watch stats.

## Verification

- **576 tests, OK (18 skipped on Windows)** = 562 pre-build snapshot + **`tests/test_audit6_hygiene.py` 14** (watch split 7; boot-sound capture 2; cache prune 1; statvfs/df fallback 4); new AUDIT-6 files: `test_audit6_ui.py` 23, `test_audit6_privacy.py` 7, `test_audit6_updater.py` 15, `test_audit6_hygiene.py` 14; release/selfupdate/about/etc. assertions updated.
- 21 application source modules; `src/tv.lua` **2,400 lines** (cap 2,400); **SPDX check OK — all 100 covered files carry SPDX-License-Identifier** (`python tools/add_spdx_headers.py --check`); glyph atlases **974/974/6588**; `deploy/selfupdate.sh` `bash -n`; `tools/build_release.py` SOURCE-full verification.
- **Anonymous latest/download URLs/hashes, `SHA256SUMS`, source HEAD and GitHub asset digests verified; CI green at `0af5f3c` (uiux26 run 50544459491, main run 50544457082; both success 2026-12-19T21:53Z); `ef43812` run 50544074550 also success. **uiux26 device validation (Task-75) is partial:** update PASS; T1/T3/T7/UX-W/UX-Z PASS; T4 cleanup FAIL (app.zip remains; old uiux25 updater) and T5 SOURCE FAIL (SOURCE.txt old uiux18; SOURCE-full.txt correct) — both fixed in uiux27 boot migration; no full uiux26 device PASS claimed.** The 65-capture snapshot matrix is not claimed unchanged for uiux26. uiux25's published facts and device PASS remain as recorded.

## Publication verification (completed)

- Published 2026-12-19T21:53:49Z: release 489481455; tag `uiux26` = `0af5f3c`; build commit `3d95d9a`; not draft/prerelease; latest; 9 assets = 7 uploaded + 2 auto; `tern-update.json` last.
- Anonymous latest/download URLs (full/lean/update) HTTP 200 + SHA match; `SHA256SUMS` 200; source HEAD 200 (281,842,225 B); GitHub asset digests + JSON match (see Verification).
- CI green at `0af5f3c`: uiux26 run 50544459491, main run 50544457082 (both success 2026-12-19T21:53Z); `ef43812` run 50544074550 also success.
- Rebuild history: initial 82db13e build failed Linux CI on T5; fixed `ef43812`; rebuilt from snapshot `3d95d9a`; old release 489476167 removed/replaced.
- These post-release docs edits are a follow-up commit; no CI run for them is claimed.
- **uiux26 device validation (Task-75) is partial — update PASS; T1/T3/T7/UX-W/UX-Z PASS; T4 cleanup FAIL (app.zip remains) and T5 SOURCE FAIL (SOURCE.txt old uiux18) — both fixed in uiux27 boot migration; no full uiux26 device PASS is claimed.** See the device record below.


## Device validation record (Task-75, 2026-12-19) — partial: update PASS; T1/T3/T7/UX-W/UX-Z PASS; T4/T5 FAIL (transitional, fixed in uiux27)

Report: `verification/uiux26-update-20261219/report.md`; raw `01-protect.txt`–`09-t7-retest2.txt`, monitors, shots, `uiux26-update-evidence/` (git-ignored).

- **Update PASS:** uiux25 app/a → uiux26 app/b (seq 26, commit `3d95d9a`); toast `已更新到 Tern TV 2026.12.28 (uiux26)`; About `app/b · uiux26`; app/a uiux25; base uiux18; resume/trial consumed; no fallback; state restored; ES active; brightness 204; no processes.
- **T1 goodbye animation PASS (mono):** timed frames differ — t+0.2 s `35_goodbye_t020.png` 8,405 B dither vs t+0.6 s `35_goodbye_t060.png` 2,388 B black; natural c→all 2.03 s (SND/PCM closed c+1.46 s); any-key +0.53 s → `SND=0` c+0.75 s, all gone c+1.21 s; clean rc0. Other themes are harness-covered.
- **T3 diagnostics privacy PASS:** injected `http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts` (+ `?token=TOKEN9` in log); diagnostics 18,796 B; `alice`=0, `S3cr3tPw`=0, `TOKEN9`=0; `http://line.example.tv:8080/…/*.ts` count 2; diagnostics deleted; 节目源 10 before/after.
- **T7 R2/L2 PASS:** About and licence viewer stay open; volume 90→95→90; B closes both. Earlier invalid attempts (playback/ES active) discarded; valid retest with ES stopped.
- **UX-W PASS:** mute badge fully inside its box at x≈945–1015; L2+R2 chord `静音`; single R2 unmute, volume 95→90; stop to list.
- **UX-Z PASS:** overview `许可：GPL-3.0-or-later · 见“许可”`; fresh quit `今天看了 2 分钟 · 最后：笑傲江湖` from resume.txt.
- **T4 cleanup FAIL:** `.selfupdate/app.zip` 3,946,669 B remains after update; no `.part`, `full.zip`, `gate3a-mpv.old` or `SOURCE-full.staged`. Cause: the running uiux25 updater predates uiux26 cleanup; fixed for future transitions by **uiux27 boot migration**.
- **T5 SOURCE FAIL:** `app/b/SOURCE-full.txt` is correct uiux26 full, but `app/b/SOURCE.txt` = old `Build: tern-tv-beta-20261220-uiux18 Variant: full`; the viewer shows uiux18 (159 lines). Cause: staging done by the old uiux25 updater copied the base SOURCE; uiux26's stage-app fix cannot apply to the update that installs it; the About fallback only covers `Variant: lean`. **Fixed in uiux27 boot migration.**
- **State:** five hashes restored; uiux26 app/b, uiux25 app/a, base uiux18; ES active; brightness 204; no processes; `.selfupdate/app.zip` remains (T4 finding).

## Limits / history

Update JSON is not signed (HTTPS to GitHub plus sha256 over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. **uiux25 is the previous published release (release 489350496; 2026-12-19T18:46:04Z; tag `uiux25` = `57f167f`; build `e52555f`); its device validation PASS (update, any-key skip abort SND=0, natural hold with timing note, boot spot, state restored) remains history.** **§6 Beyond IPTV/radio is deferred; `radio-stations.m3u` is not committed. §5 new functions are not implemented except the UX-Z rollback toast.** `AUDIT-6.md`, `audit6-evidence/`, `audit6-ui-evidence.png` are committed in `3d95d9a` (lead-owned; not edited by docs). Design guide: [LAUNCH-ABOUT-MUTE.md](../LAUNCH-ABOUT-MUTE.md); release notes: [release/tern-tv-beta-20261228-uiux26.release-notes.md](../release/tern-tv-beta-20261228-uiux26.release-notes.md); remediation map: [docs/audit6-remediation.md](audit6-remediation.md); published state: [release/README.md](../release/README.md) and [README.md](../README.md).

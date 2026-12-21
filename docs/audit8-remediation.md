# AUDIT-8 remediation — uiux36 (radio polish + hygiene) — historical record; first flight 26.12.20 PUBLISHED

**Current flight:** **26.12.21 is PUBLISHED 2026-12-21T02:14:18Z (release 490611535; tag/main `7e08ac4`; build `eed65a7`; CI 50712683979/50712680084; 7 uploaded assets; anonymous verification PASSED)** (2026-12-21T01:51:57Z; seq 26122101; build `tern-tv-26.12.21`, commit `eed65a7`; **AUDIT-10 X1/X2/X4**, X3 device absent/no guard — [audit10-remediation.md](audit10-remediation.md); no `v26.12.21` tag/release/live/CI/device claim; **device validation pending (Task-170) — no 26.12.21 PASS claimed**). **Previous published:** **26.12.20c is PUBLISHED 2026-12-20T23:46:08Z (release 490515773; tag/main `9969790`; CI green at `9969790`: tag 50696451646, main 50696448810; 7 uploaded assets; anonymous verification PASSED)** (2026-12-20T23:31:31Z; seq 26122003; build `tern-tv-26.12.20c`, commit `6126b6e`; **AUDIT-9 W1/W3/W4** — [audit9-remediation.md](audit9-remediation.md); W2 accepted, W4 audio-only detection deferred; **device validation Task-163 is PASS with limits (2026-12-20) — update PASS (actual slots app/b 26.12.20c + app/a 26.12.20b); W3 PASS; W4 PASS with limits; W1 real classical/& positive NOT obtained (limitation; harness proves filter); terminal fail_list PASS; real Wi-Fi radio-off not tested; no 2h soak**). **Previous published:** **26.12.20b is PUBLISHED 2026-12-20T20:19:45Z (release 490372713; tag/main `44ec880`; CI green at `44ec880`: tag 50674913745, main 50674892184; 7 uploaded assets; anonymous verification PASSED)** (cut 2026-12-20T19:59:15Z; seq 26122002; build `tern-tv-26.12.20b`, commit `d472f65`; memory-efficiency P0/P1 — [memory-efficiency.md](memory-efficiency.md); **device validation Task-156 is PASS with limits (2026-12-20) — real update, P0 production trim timer, P1 SW-only thread cap, radio/listen-only/sleep smoke and 2h10 soak/7×12 s PASS; limits noted; [record](../reports/memory-efficiency/device-validation-26.12.20b.md)**. **Previous published:** 26.12.20 first flight, PUBLISHED 2026-12-20T08:20:34Z (release 489830051; tag/main `v26.12.20` = `7557cf2`)** — release **489830051**, tag/main `v26.12.20` = `7557cf2`, build `e59d472`; **7 uploaded assets** (no auto source archives); CI green at `7557cf2` (tag 50601227332, main 50601058734); **device validation Task-142 PASS — update/What's New/About/diagnostics/rollback/start log/radio/TV spots PASS; actual baseline restored; limits noted; no open failures.** See [versioning.md](versioning.md), [uiux36 record is historical](uiux36-release.md) — previous published, Task-136 PASS with limits.

**Status: uiux36 PUBLISHED 2026-12-20T06:55:43Z (release 489780871; tag/main `5f7e1d0`; build `6456121`).** Final build commit **`6456121`**; final artifacts verified: full **27,489,889 B / `17054b3c…`** (236 payload); lean **3,639,607 B / `807dc9bf…`** (66 payload); update **999 B / `d02ad1c1…`**; SHA256SUMS **6,235 B / `a9a51b37…`** (64 lines; 19 update lines ending `d02ad1c1`). **CI green at `5f7e1d0`: uiux36 run 50593653821, main run 50593651219 (both success 2026-12-20T06:56Z).** **Device validation Task-136 is PASS — in-scope V3/V4/V5/V6/V8 PASS, with limits: V7 harness-only (no GBK station), buffering harness-only, V6 one wipe frame sampled; state restored; uiux36 left in app/a.** The audit [AUDIT-8.md](../reports/AUDIT-8.md) audited **uiux33** (`a6940f4`; re-checked at `e0bb093`), when uiux32 was the latest release. This record maps every V1–V8 finding and hygiene item to its disposition in **uiux36** (target `Tern TV 2027.01.07 (uiux36)`, `Config.APP_SEQ = 36`, `min_seq` stays 18, build id `tern-tv-beta-20270107-uiux36`, bundle `e02791f8e6bf`). V2 was fixed earlier in uiux34/uiux35; **V3–V7 are fixed in uiux36, V8's low-risk items are fixed and the four design items are explicitly deferred**; hygiene items are fixed. See the release record [uiux36-release.md](uiux36-release.md), [CHANGELOG](../CHANGELOG.md), [radio-mode.md](radio-mode.md), [radio-acceptance.md](radio-acceptance.md), [selfupdate.md](selfupdate.md).

**Current state — uiux36 is PUBLISHED 2026-12-20T06:55:43Z** (release **489780871**; tag/main `5f7e1d0`; build `6456121`; CI green at `5f7e1d0`: uiux36 run 50593653821, main run 50593651219); **device validation Task-136 PASS — in-scope V3/V4/V5/V6/V8 PASS, with limits (V7 harness-only, buffering harness-only, V6 one wipe frame sampled); state restored.** **uiux35 is the previous published release:** release **489750480**, PUBLISHED **2026-12-20T05:58:25Z**, tag/main `fd1c144`, build `064b1ac`; CI green at `fd1c144` (uiux35 run 50588601369, main run 50588599278); 9 assets; device validation **Task-128 ALL PASS** (23-entry metadata/UA/controls/TV acceptance; state restored). uiux34 previous published (historical device PARTIAL Task-124), uiux33 previous (historical PARTIAL Task-120).

**Audit evidence (untracked; not edited):** [AUDIT-8.md](../reports/AUDIT-8.md), `audit8-ui-evidence.png`, `audit8-evidence/`. The README boot/About image now lives at [docs/img/sheet-boot-about.png](img/sheet-boot-about.png) (copied from `audit6-evidence/` so audit folders can be pruned); `AUDIT-8.md`/`audit8-evidence/`/`audit8-ui-evidence.png` remain untracked. `radio-stations.m3u` stays untracked.

## Disposition summary

| ID | Audit finding (uiux33) | uiux36 disposition | Tests / evidence |
|---|---|---|---|
| V1 | CI failed on fresh clone (LF fixtures vs CRLF hashes) | **Resolved earlier** (`feac252`, `e0bb093` LF fixture hashes); **CRLF-in-test follow-up added** | `test_audit8_regressions.py::TestAudit8V1CrlfFixture`; 7 radio fixture tests |
| V2 | File names shown as song title via `media-title` | **Resolved in uiux34/uiux35** | `test_audit8_regressions.py::TestAudit8V2FilenameTitles`; radio UI 21 |
| V3 | Leftover `.staged` bundle; app-only update can promote stale bundle | **Fixed** in uiux36 (bundle id in `.staged`, guarded `stage-app`, startup async cleanup) | `test_audit8_updater.py` 11 (4 shell tests skip on Windows, run on Linux CI) |
| V4 | Radio pause card covers station; ON AIR/bars lit while paused | **Fixed** in uiux36 (in-place status, flat/dim bars, card removed, info card moved) | `test_radio_wording.py::TestRadioPauseBuffering` (6) |
| V5 | Radio wording stops at the list (`线路/测线/看了/继续看/观看`) | **Fixed** in uiux36 across list, picker, quit, About, settings/hidden-address flow | `test_radio_wording.py::TestRadioWordingV5` (12) |
| V6 | DOS 386 goodbye wipes a hard-coded fake list | **Fixed** in uiux36 (capture real 512×384 retro list canvas; wipe it; fake fallback only with no capture) | `test_radio_wording.py::TestDosRealListWipe` (2) |
| V7 | ICY titles may be GBK/non-UTF-8 → mojibake | **Fixed** in uiux36 (strict `Util.is_valid_utf8`; invalid metadata/media-title → waiting; log once per station) | `test_radio_wording.py::TestUtf8Guards` (4); `test_audit8_regressions.py::TestAudit8V7Utf8` (2) |
| V8 | Radio stays lit/decodes video; detection only from filename; sleep/hints ideas | **Easy items fixed; 4 design items deferred** (below) | `test_radio_wording.py::TestWhatsNewCacheAndVid`; `test_audit8_regressions.py::TestAudit8V8RadioVideo` |
| Hygiene | Python repr in production, About re-reads What's New, README gaps, stale doc counts, notes scope | **Fixed** (README image moved, heading cleaned, radio bullet + filename rule, counts corrected) | README; tests below |

## V1 — resolved (earlier) + CRLF-in-test follow-up

- `feac252` and `e0bb093` re-recorded the LF fixture bytes/hashes; clean-clone tests pass (695 OK, 22 skipped at audit re-check; now 740 OK, 26 skipped).
- `tests/test_audit8_regressions.py::TestAudit8V1CrlfFixture` converts a stored LF fixture to CRLF **inside the test** (`replace("\n", "\r\n")`) and confirms the parser still sees 3 entries — Windows-style playlists stay covered without committing CRLF bytes.

## V2 — resolved in uiux34/uiux35

- uiux34: `media-title` fallback only accepts a clean `Artist - Title`; junk/file names/URLs/`Unknown` are rejected; uiux35 applies the same junk guard + station base-name guard to metadata `icy-title`/`StreamTitle`/`title`.
- `test_audit8_regressions.py::TestAudit8V2FilenameTitles` sets media-title/filename to `index.m3u8`, `play.php`, `Service01` etc. and requires `等待曲目信息…` + `电台直播`; `tests/test_radio_mode_ui.py` 21 tests cover clean ICY, clean fallback, junk metadata and station-base names. Device uiux35 Task-128 ALL PASS confirmed waiting for `dancewave-ogg`/`lazaradio-ogg` and real ICY `Tom Waits - Alice` on `rp-aac320`.

## V3 — fixed: stale `.staged` cleanup + bundle-id promotion guard

- **`deploy/selfupdate.sh`:** `stage-bundle` writes the bundle id (not an empty marker) to `gate3a-mpv.new/.staged`; `stage-app` takes an optional 5th `expect_bundle` argument. It promotes `.staged` → `.ready` **only when the expected id exactly matches**; otherwise it removes the stale `gate3a-mpv.new` tree and `SOURCE-full.staged`. App-only updates and old callers that omit the 5th arg **never promote** a stale bundle, even if its marker matches.
- **`src/selfupdate.lua`:** passes the expected bundle id (`info.bundle_id`) to `stage-app` for bundle updates; `on_started` runs `cleanup_leftover_staged_async()` — at start no update is in flight, so a leftover `gate3a-mpv.new/.staged` and/or `SOURCE-full.staged` is removed asynchronously and logged. A valid `.ready` tree is left for the stub; startup never deletes `.ready`.
- **Tests (`tests/test_audit8_updater.py` 11, 4 shell tests skipped on Windows and run on Linux CI):** static contract (bundle id written, guarded promotion, Lua passes expected id); async cleanup (leftover staged + SOURCE removed/logged; `.ready` untouched; source-only cleanup; failure logs and leaves files); shell cases (matching id promotes; mismatch removes and does not promote; app-only update with stale staged cleans; old caller missing expected id never promotes).

## V4 — fixed: pause/buffering in place, bars, info-card position

- **Radio pause in place:** `● ON AIR` is replaced by dim `Ⅱ 已暂停`; bars flatten and dim; the centred TV pause card is **not drawn in radio** (TV pause card unchanged). A hint already reads `继续`.
- **Radio buffering:** `● 缓冲中` in place with dim/flat bars. Single-address radio buffering draws **no card**; multi-address buffering keeps the swap-address card (it offers 换地址) while showing the buffering status.
- **Level bars:** four bar patterns step at 1 Hz while audio is on air; paused/buffering use flat bars (dim), so they no longer imply a live level.
- **信息卡 position:** radio `电台信息` card moved lower-left to **x=24, y=518** (y=480 when the sleep-timer hint is present), clear of `● ON AIR`; modern and retro both adjusted. TV cards unchanged.
- **Tests:** `test_radio_wording.py::TestRadioPauseBuffering` (6) — modern/retro paused in-place status + flat/dim bars; modern/retro single-address buffering in place; multi-address keeps swap card + buffering status; information-card position clear of ON AIR.

## V5 — fixed: radio wording everywhere

- **List footer:** `X 地址` (TV: `X 线路`).
- **Line picker:** `播放地址 — …`, `N 个地址`, `地址 N`, `Y 测速`, `SELECT 隐藏地址`, `A 收听此地址` (TV: 线路选择/线路/测线/隐藏线路/播放此线路).
- **Quit dialog:** `今天听了 …`, `继续听` (TV: 看了/继续看).
- **About overview:** `收听：…` in radio (TV: `观看：…`).
- **Settings maintenance + hidden-address flow:** `已隐藏地址`, `清除记忆地址`, hidden-address screen title/empty state (`没有已隐藏的地址`), confirm/toasts/switch-address/empty-state copy use 地址 language; TV unchanged.
- **Tests:** `test_radio_wording.py::TestRadioWordingV5` (12) covers list footer, modern/retro picker, TV picker unchanged, quit, About, maintenance/hidden screen modern+retro, hide/restore toast + confirm, empty state, switch-address messages. One `radio`/`env.is_radio()` term pattern is used in renderers.

## V6 — fixed: DOS 386 goodbye wipes the real list

- `src/retroview.lua` captures the real 512×384 retro list canvas into `env.last_list_pix` via FFI (`ffi.copy`) right before `c:present(...)` for both the normal list and its menu/modal list states; `env.last_list_theme` tracks the theme. Modal screens do not overwrite it, so the captured frame is the list the user actually quit from, including the current scroll position.
- `src/bootseq.lua` uses the captured real-list bitmap for the DOS 386 goodbye wipe; the hard-coded 频道 01–15 fake list remains only as a fallback when there is no capture.
- **Tests (`test_radio_wording.py::TestDosRealListWipe`, 2):** t=0 frame is byte-equal to the real radio list (top black by 0.1 s; lower rows match; selection follows the real row); a scrolled capture tracks the latest list, not the boot frame.

## V7 — fixed: strict UTF-8 guard for radio metadata

- `src/util.lua` adds `Util.is_valid_utf8(s)` (LuaJIT has no utf8 library): rejects lone continuation bytes, truncated sequences, overlong forms, UTF-16 surrogates (`ED A0..BF`), leading bytes `F5..FF` and code points above U+10FFFF (`F4 90..BF`); accepts valid ASCII/CJK/emoji.
- `src/overlays.lua` `radio_meta_candidate()` rejects invalid UTF-8 from metadata keys and `media-title`; `radio_now_playing()` then shows `等待曲目信息…` + `电台直播`. The invalid value never reaches libass. Invalid UTF-8 is logged once per station (`radio metadata: invalid UTF-8 ignored for station …`) and a later valid title can still appear.
- **Tests:** `test_radio_wording.py::TestUtf8Guards` (4) — validator matrix, invalid ICY waits + logs once + valid title later, invalid media-title + once-per-station logging, Python-repr metadata branch gone; `test_audit8_regressions.py::TestAudit8V7Utf8` (2) — audit sequences + CJK/emoji accepted; invalid metadata/media-title waits. GBK decoding itself is deferred (waiting state avoids mojibake).

## V8 — easy items fixed; four design items deferred

**Fixed in uiux36:**
- `vid=no` for **radio** playback and for **listen-only** mode; normal TV stays auto (`vid=auto`). This stops stations with cover art/video tracks decoding pictures nobody sees. Tests: `test_audit8_regressions.py::TestAudit8V8RadioVideo` + `test_radio_wording.py::TestWhatsNewCacheAndVid`.

**Deferred (not implemented in uiux36):**
1. **Auto-dim / screen-off** for radio after inactivity (e.g. 60 s; any key wakes, B stops). The screen still stays lit; existing 只听模式 remains the way to turn video/screen off.
2. **One-press sleep timer** from the radio info card (`SELECT → 睡眠定时`).
3. **Per-playback auto-detection** of audio-only streams via mpv `track-list` after `file-loaded` (radio mode remains the filename convention `radio` / `电台` / `广播`; see [radio-mode.md](radio-mode.md) §1).
4. **20 px retro radio hint shortening** (`L2/R2 音量 · 同按 静音` → shorter to keep 20 px). The retro radio hint remains 18 px.

These are explicitly out of uiux36; the audit's V8 row is partially addressed. Evidence: `AUDIT-8.md` §V8; no device battery measurement was made.

## Hygiene

- **Harness repr removed:** `src/overlays.lua` no longer regex-parses the Python repr of a metadata object; metadata is read from a real Lua table (the harness passes `h._to_lua` for `set_meta`). `test_radio_wording.py::TestUtf8Guards::test_python_dict_metadata_repr_branch_is_gone` + `test_audit8_regressions.py::TestAudit8Hygiene::test_python_repr_metadata_string_is_not_parsed_as_a_title` guard it.
- **About What's New cache:** `src/about.lua` adds `M.whats_new(ctx)`, cached once per About visit (`state.about._whats_new_loaded`); overview and both modern/retro renderers use it instead of calling `SelfUpdate.whats_new()` on every redraw. Tests: `test_radio_wording.py::TestWhatsNewCacheAndVid` modern+retro + `test_audit8_regressions.py::TestAudit8Hygiene::test_about_whats_new_cached_per_about_visit`.
- **README:** adds a radio bullet and the filename rule (`radio` / `电台` / `广播` → radio mode); boot/About image points to [docs/img/sheet-boot-about.png](img/sheet-boot-about.png) (copied from `audit6-evidence/`); the visible heading is now `## Third-party licence notices` (the internal `(AUDIT-5 L)` tag dropped). **README 57 lines / 5,018 B** (<=16,384; prior 56 L / 4,772 B; 5,018 B is the final README size with the icon/hygiene changes); **INSTALL unchanged 56 lines / 3,476 B**; both caps hold; no release logs/hashes in README.
- **Docs counts corrected:** historical `SPDX … all 111 covered files` claims in older release notes are superseded by this note. **Clean tracked basis: 92** (89 previously tracked covered files + 3 new test files) **after commit**; **local working tree: 114** (includes 22 untracked `github-build/` scripts). `python tools/add_spdx_headers.py --check` reports **OK: all 114 covered files carry an SPDX-License-Identifier** locally. Any older 111 count was a dirty-working-tree measurement and is not used going forward.
- **Current counts:** **740 tests, OK (26 skipped on Windows; four shell-updater tests skipped here run on Linux CI)**; new tests: `test_radio_wording.py` **27**, `test_audit8_regressions.py` **7**, `test_audit8_updater.py` **11** (4 shell skipped on Windows), `test_radio_mode_ui.py` **21**; **SPDX clean tracked 92 / local 114**; glyphs **976 / 976 / 6587** (new U+2161 `Ⅱ` added to unifont + fusion); `src/tv.lua` **2,400** lines; **21 application source modules**; no new third-party component, licence text, hardware bundle or source archive.

## Device validation — Task-136 (PASS; limits noted)

**Evidence `verification/uiux36-update-20261220/report.md` (git-ignored). Overall: Update PASS; in-scope V3, V4, V5, V6 and V8 PASS; spot ICY + SomaFM PASS; state restored; uiux36 left in app/a.**

- **Update PASS:** uiux35 app/b → uiux36 app/a; app/a seq36 commit `6456121`; app/b uiux35; base uiux18; What's New `已更新到 Tern TV 2027.01.07 (uiux36)` 3 notes incl. scoped old-updater line; update.json / app/a WHATS_NEW **999 B `d02ad1c1…`**; no app.zip; SOURCE uiux36 full; lua_errors=0 hw_fallback=0 new_cmp=0.
- **V3 PASS:** dummy `gate3a-mpv.new/.staged` + `SOURCE-full.staged` before launch; boot log `selfupdate: leftover staged bundle cleanup OK: removed gate3a-mpv.new and SOURCE-full.staged`; both gone; real bundle SHA `e02791f8…` / 15 files intact, no `.ready`; app boots TV list.
- **V4 PASS (retro dos386 + modern):** info card lower-left, 3 rows (`AAC 321k/40 KB/s/9.9 秒`; modern `AAC 320k/40 KB/s/10.9 秒`), does not cover top-right ON AIR; pause → `Ⅱ 已暂停` dim in place, no centred card, station+track visible, bars flat, `pause true`; resume → `● ON AIR`, bars restored, `pause false`. **Buffering harness-only**: single-address buffering is device-hard, not device-tested (not a failure; harness tests cover it).
- **V5 PASS (radio vs TV unchanged):** radio list `A 收听 X 地址` / `1 个播放地址`; picker `播放地址 — REPLAY NEWS 中文 · MP3` / `1 个地址` / `地址 1` / `A 收听此地址 Y 测速 SELECT 隐藏地址`; quit `今天听了不到 1 分钟` / `继续听`; About `收听:`; maintenance `清除记忆地址` / `已隐藏地址 0 个`; hidden `已隐藏地址` / `没有已隐藏的地址`. TV: `A 播放 X 线路` / `5 条线路`; picker `线路选择 — CCTV-1` / `线路 5` / `A 播放此线路 Y 测线 SELECT 隐藏线路`; About `观看:`; quit `今天看了 1 分钟` / `继续看`; CCTV-1 video normal.
- **V6 PASS (sampling limit):** 34 recorded quit frames; wipe frame `f_005` (sha `c06e5cb4…`) shows the real radio footer `A 收听 X 地址 Y 收藏 …` + radios mascot, **no fake `频道 04…15` / `A 播放`**; rows already black in the sampled frame. Next unique frame `f_015` (sha `240a26ee…`) is terminal `Saving settings … OK`; EXIT rc=0. **One distinct intermediate wipe state sampled**; real-list identity proven by radio footer + absence of fake rows; exact 100/200 ms progressive heights not sampled; no fake-list frame seen.
- **V7 — harness-only:** no real GBK station in the acceptance corpus → invalid-UTF-8 waiting/logging is **not device-tested** (unit/harness coverage: `TestUtf8Guards` 4 + `TestAudit8V7Utf8` 2). Not a failure; noted as a limit.
- **V8 PASS:** radio launcher `vid="no"` (01:04:48 etc.), audio + ICY `Queens of the Stone Age - Insignificant Other`; TV `vid="auto"` then `● Video --vid=1 (h264 [High] 1280x720 30 fps)`; CCTV-1 video `42`. **The four V8 deferred items remain deferred** (auto-dim/screen-off, one-press sleep timer, per-playback audio-only detection, 20 px retro hint) — not in uiux36.
- **Spot ICY / SomaFM PASS:** RP-AAC320 real ICY `Queens of the Stone Age - Insignificant Other` on retro + modern; `soma-groove-mp3` + `soma-pls` still play with `custom_ua=true`, `user-agent="TernTV/1.0"` (PLS `play-to-loaded 1050 ms`); both show waiting.
- **Final state PASS:** hashes `8bdcece1…f0e0`, `7b768e16…2b2e`, `e3b0c442…`, `50e1af56…c00d`, `9e225af2…e4a5`; dos386, volume 70, source `iptv4_2.m3u`, app_update_check=0, watch 3590 s, favorites empty; WAV unchanged; ES active, brightness 204, no Tern/mpv/gptokeyb; app/a uiux36, app/b uiux35, base uiux18; update.json/WHATS_NEW 999 B `d02ad1c1…`; marker uiux36; SOURCE uiux36 full; `radio-acceptance.m3u` 6,793 B `5a2520f5…`; real bundle `e02791f8…` / 15 files; backup `65668fad…3ac2`; no repo/git edits.

**Disposition:** in-scope **V3/V4/V5/V6/V8 PASS**; **V7 harness-only** (no GBK station); buffering harness-only; V6 one-frame sampling limit; **no open fixed-item failures**; V8's four design items remain explicitly deferred. Full evidence: `verification/uiux36-update-20261220/report.md` (git-ignored).

## Scope / limits

- **uiux36 device validation Task-136 PASS — in-scope V3/V4/V5/V6/V8 PASS, with limits (V7 harness-only, buffering harness-only, V6 one wipe frame); no open fixed-item failures.** Final build `6456121`; hashes above; release **489780871**, PUBLISHED **2026-12-20T06:55:43Z**, tag/main `5f7e1d0`; **CI green at `5f7e1d0`: uiux36 run 50593653821, main run 50593651219**. Target: `Tern TV 2027.01.07 (uiux36)`, seq 36, min_seq 18, `tern-tv-beta-20270107-uiux36`. No code/tests/tools/deploy/SHA/sidecars/JSON/zips changes beyond the implementation already in the working tree for uiux36; docs only on top.
- No new radio corpus data: `radio-acceptance.m3u` 6,793 B / `5a2520f5…`, JSON 16,818 B / `2465ff8e…` unchanged. `radio-stations.m3u` untracked. Docs/fixtures repo-only and not shipped. `AUDIT-8.md` / `audit8-evidence/` / `audit8-ui-evidence.png` untracked and not modified (README image copy to `docs/img/` is the only file operation on audit imagery).
- **uiux36 device validation Task-136 PASS** (evidence `verification/uiux36-update-20261220/report.md`, git-ignored) — in-scope V3/V4/V5/V6/V8 PASS; V7 harness-only (no GBK station), buffering harness-only (device-hard), V6 one intermediate wipe frame sampled; state restored; uiux36 left in app/a.

## Related

[AUDIT-8.md](../reports/AUDIT-8.md) · [uiux36-release.md](uiux36-release.md) · [radio-mode.md](radio-mode.md) · [radio-acceptance.md](radio-acceptance.md) · [selfupdate.md](selfupdate.md) · [audit7-remediation.md](audit7-remediation.md) · [releases index](releases/README.md) · [CHANGELOG](../CHANGELOG.md)

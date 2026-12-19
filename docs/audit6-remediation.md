# Tern TV — AUDIT-6 remediation map (uiux26 release prepared — awaiting publication)

**Audit:** [AUDIT-6.md](../AUDIT-6.md) — audit V6, audited git `d47293e`, `uiux23` (`Config.APP_SEQ = 23`, 2026.12.25), 2026-12-19. The audit report and evidence (`AUDIT-6.md`, `audit6-evidence/`, `audit6-ui-evidence.png`) are committed in `3d95d9a` (lead-owned; not edited by this docs task); this page is the remediation record.
**Remediation build (release prepared — awaiting publication):** `Tern TV 2026.12.28 (uiux26)`, `Config.APP_SEQ = 26`, `min_seq = 18`, final build commit `3d95d9a`, build id `tern-tv-beta-20261228-uiux26`; target tag `uiux26` (not created yet). Final artifacts/hashes are prepared locally (full 296 payload files / 27,796,979 B / `7f4bd6ab…a23b`; lean 126 / 3,946,669 B / `c1fabb59…bc51`; `tern-update.json` 986 B / `1f06b3c7…5009`; `SHA256SUMS` 3,325 B / `64652d9a…ef41`). **No uiux26 release/tag/published URL/CI/device claim yet; uiux25 remains the latest published release.**

**Disposition:** **T1–T7 fixed; UX-W, UX-X, UX-Y, UX-Z fixed; hygiene — statvfs FFI + fixed df fallback, boot-sound cache prune, detached capture=false, and watch-time midnight split (implemented in `src/quit.lua`) all done.** **§6 Beyond IPTV / radio is deferred: no radio source implemented, `radio-stations.m3u` is not committed** (left untracked). **§5 suggested new functions are not implemented**, except the UX-Z rollback toast as directed. Tests: **576 tests, OK (18 skipped on Windows)** = 562 + `test_audit6_hygiene.py` 14; `T1–T7/UX-W–Z/hygiene` covered off-device. **No uiux26 device validation yet.**

**Rebuild note:** the initial uiux26 build failed CI on T5 Linux tests; the real `stage-app` bug copied `SOURCE-full.txt` from a removed temp dir. Fixed in `ef43812` (T5 full-edition lean SOURCE-full path + Linux CI bundle guards); rebuilt from snapshot `3d95d9a` (final build commit). See [docs/uiux26-release.md](uiux26-release.md).

## Code and behaviour

| ID | Disposition | Verification |
|---|---|---|
| T1 | **Fixed — goodbye now paints every frame.** `goodbye_tick` calls `api.draw_goodbye()` each 80 ms tick (and stops if drawing ended the goodbye); no more frozen t=0 frame. | `tests/test_audit6_ui.py` `TestGoodbyeAnimation` (3): frames at 0.1 s and 0.6 s differ in every theme; retro content still animates; goodbye still animates while the quit sound holds and any-key aborts. |
| T2 | **Fixed — commit last.** App zip fetched; if a bundle is needed the full zip is fetched and `stage-bundle` runs **before** `stage-app` commits the slot/trial. Bundle fetch/stage failure leaves the old build in charge; `stage-app` failure after `stage-bundle` removes `gate3a-mpv.new` and the stashed `SOURCE-full.staged`. | `tests/test_audit6_updater.py` `TestAudit6T2CommitLast` (4): bundle fetch failure before any slot commit; stage-bundle failure never calls stage-app; stage-app failure after bundle removes `.new`; no-bundle stage-app failure leaves no tree. |
| T3 | **Fixed — diagnostics URLs reduced to scheme+host+port+extension.** New `Util.redact_url_path` / `Util.redact_diagnostics_text` (e.g. `http://line.example.tv:8080/…/*.ts`), used by About diagnostics export and its inline fallback; `redact_url`/`redact_text` stay unchanged for the live log. | `tests/test_audit6_privacy.py` (7): four audit rows; `/movie/` and `/series/` Xtream forms; no-extension/IPv6/port/punctuation/uppercase; text helper keeps non-URL text; log redactors unchanged; export wiring from settings+logs. |
| T4 | **Fixed — update temp files cleaned and named safely.** `app.zip` deleted after `stage-app`, `full.zip` after `stage-bundle`; part files are per-SHA (`app-<sha12>.zip.part`, `full-<sha12>.zip.part`), legacy fixed-name parts are cleaned; `gate3a-mpv.old` is removed only on the first start of a matching trial, never on rollback/other builds. | `tests/test_audit6_updater.py` `TestAudit6T4Cleanup` (3) + `TestAudit6StaticContracts` (part names, shell cleanup, commit-last order/old-bundle gate); `test_selfupdate_release.py`. |
| T5 | **Fixed — SOURCE describes the new build.** `SOURCE-full.txt` (full-variant text for the same build) ships in **both** zips; `stage-bundle` stashes its `SOURCE.txt` as `SOURCE-full.staged`; `stage-app` installs the matching full SOURCE for full-edition updates (new `SOURCE-full.txt` when app-only, legacy base fallback for old zips). `build_release --verify` checks Build/Variant, placeholders and the full/lean GPL text. | `TestAudit6T5BuildSource` (2) + static contracts: `SOURCE-full.txt` in both payloads, rendered as `Variant: full` in lean and full. |
| T6 | **Fixed — auto-check triggers on list return.** `finish_stop()` and failed-play returns call `auto_check_on_list()` (env gate `TERN_SELFUPDATE_AUTOCHECK≠0`); the once-per-24 h stamp still suppresses repeats; the initial idle list still waits for the 15 s timer. | `TestAutoCheckAfterPlayback` (5): auto-play stop; failure-dialog return; 24 h stamp suppresses; env opt-out; initial idle unchanged; `tv.lua` line-cap/local test. |
| T7 | **Fixed — R2 no longer closes About.** `b`/`B` removed from About/viewer close handling; `v`/`b` route to `Volume.volume_key` as elsewhere; only `x`/`q`/`z` (B/START/SELECT) close. | `TestAboutVolumeKeys` (2): R2 keeps About and licence viewer open, uses volume module; retro R2 same. |

## UI and UX

| ID | Disposition | Verification |
|---|---|---|
| UX-W | **Fixed — mute badge right-anchored inside its box.** `\an5` → `\an6` at `x+w−8`, font 20 px (`\fs20`) on the 24 px badge; no clipping in any theme. | `TestMuteBadgeLayout` (2): badge inside its box in every theme on list and playback. |
| UX-X | **Fixed — two-line retro credit rows.** Line 1 is name + licence (licence kept whole; name fitted with `…` if needed); line 2 is the dimmed version/file fitted with `…`. Modern uses 12 rows, retro 8. `About.credit_line` / `credit_show`; credits tab scroll uses the right count. | `TestCreditsTwoLineRows` (4): rows put name+licence first then version/file; fit shortens name not licence; modern and retro render two lines with full licences. |
| UX-Y | **Fixed — mascot fully inside borders.** Modern mascot is below the card border (also when the quit line is present); retro mascot sits below the title rule and inside the shell. | `TestQuitDialogMascot` (3). |
| UX-Z | **Fixed — copy leftovers.** About overview: `许可：GPL-3.0-or-later · 见“许可”`; quit dialog falls back to the channel in `resume.txt` right after launch (session channel still preferred); manual rollback writes `app/rolled_back_manual` and shows `已回退到 <label>` once on next start (automatic rollback message unchanged; both markers consumed). | `TestQuitAndAboutCopy` (3); `TestAudit6UXZToast` (3); `TestQuitDialogMascot` covers the quit line present. |

## Hygiene

| Item | Disposition | Verification / note |
|---|---|---|
| `bootinfo.lua` `df -kP` fork | **Fixed.** On Linux, `statvfs` via LuaJIT FFI (`opts.statvfs` hook kept); **df fallback regex fixed** to capture total/avail when non-Linux/FFI fallback is used. | `tests/test_audit6_hygiene.py` `TestBootInfoStatvfsHygiene` (4): hook precedence, hook error → df, fake FFI Linux free+total, FFI skipped off Linux; `tests/test_audit2_low.py`; `src/bootinfo.lua`. |
| Boot/quit sound cache pruning | **Fixed.** `bootsound.ensure_clip` prunes old generator-version `boot-*-g<N>.wav` / `quit-*-g<N>.wav` from `.cache` and HOME fallback (current VERSION kept; Linux only). | `tests/test_audit6_hygiene.py` `TestBootSoundCachePrune` (1); `src/bootsound.lua`. |
| Detached players keep capturing stdio | **Fixed.** quit sound uses `capture=false` (`Util.run_subprocess_async` opts / `command_native_async` `capture_stdout=false`, `capture_stderr=false`). | `tests/test_audit6_hygiene.py` `TestBootSoundHygiene` (2); `tests/test_uiux21_boot.py`. |
| Watch time past midnight | **Fixed — midnight split implemented in `src/quit.lua`.** A session crossing midnight attributes pre-midnight time to the old day and the remainder to the new day; stop directly after midnight, add-after-midnight, seconds accrual, idle day change, multi-midnight and day-flip-without-boundary cases covered. | `tests/test_audit6_hygiene.py` `TestWatchMidnightSplit` (7). |
| `tv.lua` local headroom | 65 spare locals at AUDIT-6; `tv.lua` **2,400 lines** (cap 2,400) after remediation; no new T6 locals crowding (`TestAutoCheckAfterPlayback`). | `TestAutoCheckAfterPlayback` line-cap test. |

## Verification summary

- **Full suite: 576 tests, OK (18 skipped on Windows)** = 562 + **`tests/test_audit6_hygiene.py` 14** (watch split 7; capture 2; cache prune 1; statvfs/df fallback 4). New files: **`tests/test_audit6_ui.py` 23**, **`tests/test_audit6_privacy.py` 7**, **`tests/test_audit6_updater.py` 15**, **`tests/test_audit6_hygiene.py` 14** (59 new); the rest are added/updated assertions in existing files (`test_selfupdate_release.py`, `test_selfupdate_lua.py`, `test_uiux21_about.py`, `test_audit2_low.py`, `test_extras.py`, `test_mascot.py`, `mp_stub.lua`).
- **Code/static:** 21 application source modules; `src/tv.lua` **2,400 lines** (cap 2,400); **SPDX check OK — all 100 covered files carry SPDX-License-Identifier** (`python tools/add_spdx_headers.py --check`); glyph atlases **974/974/6588**; `deploy/selfupdate.sh` `bash -n` (per audit static checks); `tools/build_release.py` source-full verification.
- **AUDIT-6 evidence (committed in `3d95d9a`; lead-owned, not edited by docs):** `AUDIT-6.md`, `audit6-ui-evidence.png`, `audit6-evidence/` (`quit-dialog-tops.png`, `sheet-boot-about.png`, `sheet-quit-mute-settings.png`). Audit's 35 screenshots/evidence were produced from the pre-fix uiux23 tree; remediation verification is the harness tests above.
- **uiux26 is release prepared — awaiting publication, not yet published; no tag, release, published URL, CI run or device validation is claimed.** Target version `2026.12.28` / `uiux26` / seq `26` / `min_seq = 18` / final build commit `3d95d9a` / build id `tern-tv-beta-20261228-uiux26`; final artifacts/hashes prepared (see [docs/uiux26-release.md](uiux26-release.md)). uiux25 remains the latest published release (release 489350496; PUBLISHED 2026-12-19T18:46:04Z; tag `uiux25` = `57f167f`; build `e52555f`).

## Deferred / not implemented

- **§6 Beyond IPTV — deferred.** No radio source or other new source type is implemented in uiux26. **`radio-stations.m3u` is not committed** (left untracked; the audit's suggested station list). Do not treat it as part of the build or as a source shipped in the zips. Radio Browser/API, Jellyfin, podcasts, VoD, local files, network shares and phone-link ideas remain future work.
- **§5 suggested new functions — not implemented.** No 'What's new' after update, no issue QR, no 7-day watch stats. The **manual rollback confirmation toast (UX-Z)** was done; that is the only §5-adjacent item.
- **Watch-time midnight split — implemented** (hygiene; `src/quit.lua`, 7 tests in `test_audit6_hygiene.py`). Not deferred.

## Device checks to run on uiux26 build (pending; not claimed — release is prepared awaiting publication)

1. **T1:** goodbye visibly animates in all five themes; any key still quits at once (and now aborts the quit sound per uiux25).
2. **T2:** with a broken/missing full asset, a full-device update fails and the **old build** runs at next launch, with no new slot/trial and no `gate3a-mpv.new`.
3. **T3:** export diagnostics with a link source containing `/live/<user>/<pass>/…`; confirm only `scheme://host:port/…/*.ext` remains.
4. **T4:** after a successful update, `app.zip`/`full.zip`/per-SHA `.part`/`gate3a-mpv.old` are gone; a failure leaves old build runnable.
5. **T5:** full-edition update: About → 许可 → SOURCE shows the new build's full SOURCE; both zips ship SOURCE-full.txt.
6. **UX-W:** mute badge over a bright picture at 100% brightness, all themes; **UX-X/Y/Z** visible in modern and retro; **T7** R2 on About/licence keeps them open.
7. **§6 radio is not part of this build**; do not run the radio-stations.m3u device check until a radio feature is implemented.

## History links

[AUDIT-6.md](../AUDIT-6.md); [docs/uiux26-release.md](uiux26-release.md); [docs/audit5-remediation.md](audit5-remediation.md); [docs/uiux25-release.md](uiux25-release.md); [docs/uiux23-hardening.md](uiux23-hardening.md); [README.md](../README.md); [CHANGELOG.md](../CHANGELOG.md).

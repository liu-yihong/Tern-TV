# AUDIT-9 remediation — 26.12.20c: radio title filter, retro hint size, START radio screen-off

**Status: implemented in flight `26.12.20c` — **PUBLISHED 2026-12-20T23:46:08Z** (release **490515773**; tag/main `v26.12.20c` = `9969790`; build commit `6126b6e`; seq 26122003; build id `tern-tv-26.12.20c`; CI green at `9969790`: tag 50696451646, main 50696448810; 7 uploaded assets; anonymous verification PASSED). Device validation Task-163 is PENDING/in progress — no 26.12.20c PASS claimed.** Previous published flight: **26.12.20b** (release 490372713; PUBLISHED 2026-12-20T20:19:45Z; tag/main `v26.12.20b` = `44ec880`; Task-156 device PASS with limits). Audit report: [reports/AUDIT-9.md](../reports/AUDIT-9.md); UI evidence: [reports/audit9-ui-evidence.png](../reports/audit9-ui-evidence.png) + [reports/audit9-evidence/](../reports/audit9-evidence/). Flight record: [docs/versioning.md](versioning.md); radio behavior: [docs/radio-mode.md](radio-mode.md) · [docs/radio-acceptance.md](radio-acceptance.md).

## Disposition

| Finding | Severity | 26.12.20c disposition |
|---|---|---|
| **W1** real radio song titles hidden by over-broad junk filter | Medium (radio) | **FIXED** — filter narrowed for real metadata; strict `Artist - Title` only for `media-title` fallback |
| **W2** memory growth during one long playback | Low (memory) | **ACCEPTED / deferred** — not a leak; plateau `RssAnon` 184.5 MiB, `MemAvailable` min 1282.4 MiB; no mid-play trim experiment this flight |
| **W3** retro radio hints 18 px (TV 20 px) | Polish | **FIXED** — radio retro hints at 20 px, `START 熄屏` added, radio-only `L2/R2 音量`; all 7 single-address / 8 multi-address hints fit |
| **W4** radio screen-off | Improvement | **FIXED (screen-off)** — `START 熄屏` reuses the listen-only warning/dark/dim-peek state machine; **audio-only detection DEFERRED** (filename rule unchanged) |

## W1 — radio metadata title filter — FIXED

- **File:** `src/overlays.lua` — `radio_meta_candidate()` / `looks_like_file_or_url()`; callers `radio_now_playing()` for `icy-title` / `StreamTitle` / `title` and the `media-title` fallback.
- **Before:** the junk rules rejected any title containing `?`, `#`, `&` or `=`, or ending in `.` + word (`.9`, `.331`, `.3`, `.X`…), even for genuine ICY metadata. 10 of 14 real titles in AUDIT-9 were hidden (classical titles hit hardest).
- **Now (metadata — `icy-title`, `StreamTitle`/`streamtitle`, `title`):** accept real titles containing **`&`, `?`, `#`, `=`** and dot-ending names such as `Op.9 No.2`, `K.331`, `No.1`, `Vol.3`, `ft.X`. All **14 AUDIT-9 titles** show. Reject only what cannot be a song: empty, invalid UTF-8, equals the station name (or base name), generic `unknown`/`n/a`/`none`/`undefined`, and no-space filename/URL/query shapes (`play.mp3`, `index.m3u8`, `;listen.mp3`, `stream.opus?sid=1`, `http://x/y`) via `looks_like_file_or_url`.
- **`media-title` fallback stays strict:** all the above **and** it must contain `' - '` (a clean `Artist - Title`). `aac-320` / `opus` remain hidden; no relaxation of the fallback.
- **Unchanged:** invalid UTF-8 still waits (`等待曲目信息…` + `电台直播`) and logs once per station; junk filenames/URLs/`Unknown`/station names still hidden for every key; GBK decoding still deferred.
- **Tests:** new `test_audit9_regressions.py` **26** + independent `test_audit9_acceptance.py` **16**; `test_radio_mode_ui.py` **21** updated. Coverage includes all 14 real titles via `icy-title`, `title` and `StreamTitle` wrappers (modern + retro), metadata symbols/dot endings, junk file/URL/Unknown/station/invalid UTF-8 still hidden, strict `media-title` fallback, and the real-title title-table cases. Evidence: `reports/audit9-ui-evidence.png`, `reports/audit9-evidence/sheet-modern.png` / `sheet-dos386.png` (source: `reports/AUDIT-9.md` §W1 + §6).

## W3 — retro radio hints at 20 px + radio-only label — FIXED

- **File:** `src/overlays.lua` — `play_hint_items()` / `play_help_text()` / `radio_modern_hints()`.
- **Retro radio hint row:** now **20 px** in the same bitmap hint row as TV (was 18 px). Radio-only label **`L2/R2 音量`** (the mute badge already shows mute); TV keeps **`音量 · 同按 静音`** unchanged.
- **`START 熄屏`** added to radio hints; radio **`上一台` chip is hidden**, and START no longer calls `play_previous` in radio (see W4 trade-off). TV keeps `START` previous-channel behavior and its hints.
- **Fit PASS at the audited widths:** modern radio **7 single-address / 8 multi-address** hints shown; needed **828.9 / 980.1 ≤ 1000** units. Retro radio **7 / 8** hints shown; needed **814 / 936 ≤ 945** units. All modern 7 single/8 multi and retro 7/8 shown/fit; TV hints unchanged (20 px, mute chord, no screen-off).
- **Tests:** `test_audit9_regressions.py` `test_modern_radio_single_and_multi_show_all_hints_with_short_mute_label`, `test_retro_radio_hints_20px_all_items_all_multi_and_single_themes`, `test_tv_hints_unchanged_keep_mute_chord_and_no_screen_off`; `test_audit9_acceptance.py` modern/retro hint + TV hint tests; `test_radio_mode_ui.py` 21 updated. Evidence: AUDIT-9 UI sheets in `reports/audit9-evidence/`.

## W4 — START radio screen-off — FIXED; audio-only detection DEFERRED

- **Files:** `src/power.lua` (state machine, `api.radio_screen_off`, `listen_leave`, `screen_off_enabled`), `src/tv.lua` (START key routing / state reset / wake paths), `src/config.lua` (`Config.RADIO_SCREEN_OFF_TEXT`).
- **Armed only on the radio playing screen:** **START** arms a one-shot `state.radioDark` using the **same warning/dark/dim-peek state machine as 只听模式** (listen-only), with radio-specific text **`熄屏 · 屏幕将在 3 秒后关闭 · B 停止`** (`RADIO_SCREEN_OFF_TEXT`; listen-only keeps its original `LISTEN_WARN_TEXT`). After the **3 s warning**, backlight goes **0** (screen off).
- **Wake:** any key during the dark screen wakes a **5 s, 30% dim peek** and is consumed (no accidental action). **START during peek** re-darks immediately with **no second warning/timer**. **B** stops immediately from dark and restores full brightness; **START while warning-pending or dark** is a consumed no-op (never play_previous; no second warning).
- **Edges handled:** auto EOF reconnect / failover preserves dark; user zap / `switch_line` wakes and restores; terminal `fail_list`, sleep stop, exit/quit and `settings.listen_only` stop restore/clear radioDark. `listen_only` keeps its existing warning/peek behavior; START is a consumed no-op there (listen-only owns its state machine).
- **Trade-off (intentional):** in radio mode **START is now 熄屏**, so it no longer calls `play_previous`; the radio **`上一台` chip is hidden**. TV `START` still switches to the previous channel and TV has no radioDark. This is the chosen W4 design (AUDIT-9 suggested `START 熄屏` or auto-dim; one-press screen-off was chosen).
- **Tests:** state-machine tests in `test_audit9_regressions.py` (warning→dark→dim-peek / any-key wake / B restore / START pending no-op / START during peek re-dark / no play_previous / TV start unchanged / zap+switch_line wake / EOF reconnect+failover preserve dark / terminal fail_list, quit, sleep warning and sleep-exit restore / listen-only unchanged / stop clears + rearm next play) + independent `test_audit9_acceptance.py` equivalents; `test_audit9_regressions.py` also asserts tv.lua stays 2,400 lines and W4 wiring.
- **W4 audio-only detection — DEFERRED:** radio mode still uses the **filename convention** (`radio` / `电台` / `广播` in basename) for both list and playback; per-playback no-video detection from `track-list` is **not implemented** this flight. Mixed TV/radio lists and `rai-radiotelevisione.m3u` remain future work. No new UI for the detection rule.

## W2 — memory growth during one long playback — ACCEPTED / deferred

- **Accepted:** the 2h10 soak (Task-156, 26.12.20b) shows growth levels off — `RssAnon` plateau **184.4–184.5 MiB** from +5400 s, `VmRSS` peak 276.8 MiB, `MemAvailable` min **1282.4 MiB** — and the post-stop trim returns **93.8 MiB RssAnon / 1432.2 MiB MemAvailable**. It is **not a leak** and not urgent.
- **No mid-play trim this flight:** the optional trim-after-stable-reconnect experiment (log trim ms, 20 zaps, 0 extra drops, sub-10 ms) was **not run**. No change to MemTrim timing (still only after stop/terminal fail). No new allocator/GC/cache tuning. Revisit only if a real long-play memory issue is reported; no user-facing change.
- **Evidence:** [reports/memory-efficiency/device-validation-26.12.20b.md](../reports/memory-efficiency/device-validation-26.12.20b.md) + [reports/AUDIT-9.md](../reports/AUDIT-9.md) §W2. [docs/memory-efficiency.md](memory-efficiency.md) remains the implementation record.

## Tests / counts (post-cut, 26.12.20c)

- **Full suite: 854 OK / 30 skipped** (post-cut; previous 811 + new `test_audit9_regressions.py` **26** + independent `test_audit9_acceptance.py` **16**). `test_radio_mode_ui.py` **21** updated; `test_audit8_regressions.py` 7, `test_audit3_power.py` 22 (1 skip), `test_audit2` 12 unchanged.
- **SPDX local 121** covered files (tool OK; tracked clean **99 after commit**; includes 22 untracked `github-build/` scripts); **22 application modules**; `src/tv.lua` **2,400 lines**; glyphs **978/978/6585** unchanged. No new third-party component, licence text, hardware bundle or source archive. Reports/fixtures/docs remain repo-only.

## Device validation — PENDING (Task-163; no 26.12.20c PASS claimed)

1. **W1:** play Rondo Classic and Radio Paradise Mellow from `radio-acceptance.m3u` for a few tracks; classical titles (`Op.`, `No.`, `K.`) and `&` titles must appear; junk titles still hidden; 14-title matrix in modern + retro; invalid UTF-8 still waits.
2. **W3:** retro radio hints at 20 px readable at arm's length in DOS 386 and mono; all 7/8 shown/fit; TV hints unchanged; `START 熄屏` shown; `L2/R2 音量` radio-only.
3. **W4:** START on radio playing → 3 s warning `熄屏 · 屏幕将在 3 秒后关闭 · B 停止` → backlight 0; any key → 5 s dim peek (consumed); START during peek re-darks immediately (no second warning); B from dark stops + full brightness; START pending/dark no-op; radio previous chip hidden/START no play_previous; TV START previous unchanged; auto EOF reconnect/failover preserves dark; user zap/switch_line wakes; terminal fail_list/sleep stop/quit/listen_only restore; state restored. **Audio-only detection is deferred, so filename rule remains.**
4. **W2:** accepted — no device experiment required this flight; optional future trim-after-stable experiment only if desired.

## Limits / notes

- **W4 detection deferred**, W2 accepted; START radio screen-off is one-shot per playback and owned by the radio playing screen only. The radio START trade-off (no previous-channel switch / no `上一台` chip) is intentional; TV behavior is unchanged.
- **Sleep/quit/listen-only:** radioDark is cleared/restored on all stop paths; listen-only keeps its own warning text `只听模式 · 屏幕将在 3 秒后关闭 · B 停止` and peek behavior. `settings.listen_only` still applies to radio as before; START is a no-op while listen-only owns the screen-off state.
- **Device validation Task-163 is PENDING/in progress** — no 26.12.20c device/UX PASS claimed; UI evidence in this report is pre-device harness/screenshot evidence from `reports/audit9-*`. 26.12.20b previous published remains release 490372713 / tag/main `v26.12.20b` = `44ec880` / Task-156 device PASS with limits.

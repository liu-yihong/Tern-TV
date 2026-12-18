# Tern TV

Tern TV is a **standalone TV app for the XIFAN NGP45HT** (RK3562 / EmuELEC 4.7 / 1024×768).
It puts the channel list, settings and playback UI inside **one long-lived mpv process** — stock mpv 0.34 hosts a Lua UI — so there is no screen handoff and no player restart when zapping.

**Status: AUDIT-2 remediation + follow-up + mascot build — `tern-tv-beta-20261218-uiux8` (2026-12-18).** The second external audit ([AUDIT-2.md](AUDIT-2.md)) is worked through in [docs/audit2-remediation.md](docs/audit2-remediation.md) (`uiux6`): **N1–N7, N9–N15 and UX1–UX12 are fixed and verified off-device; N8 is partial** (old pre-redesign screens removed, retro renderer failure falls back to modern; the `tv.lua` module split is deferred) and **N16 remains an open third-party licence gap**. The `uiux7` follow-up fixed the settings-tab underline overlap, the confusing `end-file reason=stop` log line and added a configurable 1–5 s splash with a staged loading checklist ([docs/followup-20261218-uiux7.md](docs/followup-20261218-uiux7.md)). **`uiux8` adopts the mascot art from [mascot/](mascot/README.md)**: sleek in the list header/splash/About, dim glide in the side panel, cute on first-run/empty lists, animated loader on the connecting card (with the card grown to 620×212), and the mascot EmulationStation image + icons ([docs/mascot-adoption.md](docs/mascot-adoption.md)). **168 off-device tests pass.** Device evidence: `uiux5` → [docs/device-uiux-20261217.md](docs/device-uiux-20261217.md), `uiux6` → [docs/audit2-remediation.md](docs/audit2-remediation.md#device-checks-audit-2), `uiux7` → [docs/followup-20261218-uiux7.md](docs/followup-20261218-uiux7.md), `uiux8` → [docs/mascot-adoption.md](docs/mascot-adoption.md). Hardware decode remains opt-in and default OFF; the stock `/usr/bin/mpv --hwdec=no` route stays the safe fallback.

## What changed in the AUDIT-2 pass

- **Playback:** stable-playback line-memory reset so a long evening does not end in a false can't-play screen (N1); a 60 s waiting card for single-line channels, extended while the cache still grows (N4); a 0.4 s quiet window for zapping so a held D-pad opens one stream, not one every 0.5 s (N5); info-only SELECT now cycles to both then hidden (N10); the info card is shorter and shows `-` until the codec is known (N12); an opaque panel behind the playback hint bar (N3); short codec names `H.264` / `AAC` (UX2); the old channel's picture is covered while connecting (UX3); `B 返回列表` wording on connecting/buffering cards (UX12).
- **Channels, sources and UI:** one row per (group, channel) pair, with every line of the channel available for failover — `guovin_full` 体育频道 is back to 17 channels (N2); group counts show channels, not streams (N9); source-list counts come from the cache header without parsing on the UI thread and show `—` until a source has been opened (N6); humanised group labels with a resolution tag (UX9); `显示中`/`已隐藏` hidden-group list with hidden rows last (UX10); hint bars that no longer drop items (UX1); retro first-run / empty lists and shared hint content (UX5, UX6); content-sized cards (UX8); About rewritten for viewers (UX7); add-source 26 px chips and 84 px key column (UX11).
- **Reliability and cost:** fsync before rename for every state file (N7 — `/storage/roms` is exfat, no journal); one append handle for `tern.log` and no rewriting of unchanged goodlines/resume/recents (N13); retro frames reuse one pair of bitmap buffers (N11); both glyph atlases regenerated so no UI character falls back to a different font (UX4).
- **Engineering and docs:** old pre-redesign ASS screens, dead helpers and the old playback-settings page removed; a retro renderer failure now falls back to the modern renderer (N8, partial — module split still deferred); `requirements-dev.txt` (`lupa==2.9`), pre-audit snapshots in `tests/baseline/`, a clean-clone-capable `tests/run_baseline.py` and a GitHub Actions test workflow (N14); stale status text fixed in code, README and docs (N15); [CHANGELOG.md](CHANGELOG.md) added. N16 is unchanged and open — see [Third-party licence gaps](#third-party-licence-gaps-n16-open).

The per-finding evidence, what was and was not tested, and the open device checks are in [docs/audit2-remediation.md](docs/audit2-remediation.md); the three follow-up fixes (underline, stop-log wording, splash) are in [docs/followup-20261218-uiux7.md](docs/followup-20261218-uiux7.md); the mascot adoption (art rules, placements, renderer, tests and device evidence) is in [docs/mascot-adoption.md](docs/mascot-adoption.md).

## What changed in the mascot pass (`uiux8`)

- **[mascot/](mascot/README.md) art adopted:** `src/mascot.lua` is the runtime copy of the sprite rows/timelines/palettes plus ASS-vector and retro-bitmap renderers; `src/bitmap.lua` gained `Canvas:fill_hex`. Integer scaling only; outline in modern/amber/green/mono (never DOS 386); `_dim` palette for the side-panel glide; **no mascot over playing video** — the connecting loader is the only playback use.
- **Placements:** list header `sleek` ×2 (retro header 52 → 59 virtual px so it clears the tabs; panels shift to y59 and rows to y64); side-panel `glide_up` dim ×4 when content leaves room; splash `idle_sleek` ×4/×5; About `idle_sleek` ×4 with a 0.16 s idle ticker; connecting `loader` ×3 animated at 10 fps on the grown 620×212 card; first-run `perch_cute` ×4; empty 收藏/最近 `idle_cute` ×4. Green/DOS386/mono dim palettes are derived at runtime (62 % toward background, no outline).
- **Brand assets:** `deploy/tern-tv.png` is now `mascot/tern-tv.png`; `deploy/icons/tern-tv-icon-{64,128,256,512}.png` are shipped under `ports/tern-tv/icons/`; `deploy/make_icon.py` copies them from `mascot/` instead of drawing the old placeholder.
- **Tests/evidence:** 8 new `tests/test_mascot.py` tests (168 total). Device: `verification/mascot-device-20261218/INDEX.md` — shots 100–112 and loader frames 11/12/modern_connect_07. The first device attempt showed the retro header mascot overlapping `♦收藏` (shot 101); the taller header fixed it (102).

## Earlier changes (Phase 16 and the UI/UX revision, 2026-12-17)

- Playlist caches compare mtime **and** size; malformed UTF-8 and parse errors no longer lock the UI. Live streams recover from EOF (one same-line reconnect, then failover) and stall (`网络较慢，正在缓冲`, a countdown card, then a line switch — now 60 s when there is no other line to try, N4).
- Network downloads for adding/updating sources run through mpv subprocesses with progress and cancel; state files are written atomically (now fsynced, N7), volume is debounced and `tern.log` is trimmed.
- Event identity uses `playlist_entry_id`; `playback-restart` is the first-frame signal; stale events can no longer touch a new channel.
- Modern UI follows [UI-UX.md](UI-UX.md): one shared `src/ui.lua` layout component, one deliberate RGB palette, a yellow focus bar with dark text, mixed Liberation Sans + Droid Sans Fallback (CJK at 1.2×), 13 rows of 44 px, scrolling lists, 4-tab settings, 0.3 s connecting / 1 s buffering cards, fast zapping and the revised wording. Retro bitmap themes keep their own renderer and shared palettes.
- Hardware decode is opt-in (`设置 → 播放 → 硬件解码（实验）`, default OFF) via the bundled `gate3a-mpv` (rkmpp-copy) and requires a restart; Gate 0–4 passed on 2026-12-17 ([docs/hardware-decode-gate4.md](docs/hardware-decode-gate4.md)). Stock mpv 0.34 stays the default and the automatic fallback.
- The off-device harness had **118 tests at the end of that pass**; AUDIT-2 adds 34 (152), the uiux7 follow-up adds 8 (160), and the mascot uiux8 pass adds 8 (168 today). Device pass: [docs/device-uiux-20261217.md](docs/device-uiux-20261217.md) (2026-12-17, on `uiux5`).

## Folders

| Path | Contents |
|---|---|
| `AUDIT-2.md` | Second external audit (2026-12-18) of the `uiux5` build: N1–N16 code findings, UX1–UX12 UI/UX findings, suggested fixes and device checks. |
| `AUDIT.md`, `UI-UX.md` | First audit report and the UI/UX design spec (the earlier inputs). |
| `CHANGELOG.md` | Change history by pass/release. |
| `docs/audit2-remediation.md` | Finding-by-finding AUDIT-2 disposition (N1–N16, UX1–UX12), verification and open device checks. |
| `docs/followup-20261218-uiux7.md` | Follow-up fixes for uiux7: settings-tab underline clearance, clarified stop log, configurable splash with loading detail; verification and device evidence. |
| `docs/mascot-adoption.md` | Mascot art adoption (uiux8): art rules, runtime renderer, placements, tests and device evidence. |
| `mascot/` | Supplied mascot art package: source rows/palettes, sprite sheets, GIFs, icon set and EmulationStation image. |
| `deploy/icons/` | Mascot app icons 64/128/256/512 shipped under `ports/tern-tv/icons/`. |
| `docs/audit-remediation.md` | First-audit finding-by-finding disposition, verification and device evidence. |
| `docs/ui-ux-remediation.md` | How the UI/UX revision maps to `UI-UX.md` (controls, screens, wording, retro changes, checks). |
| `docs/device-uiux-20261217.md` | NGP45HT device pass over the UI/UX build: screenshots index, found/fixed bugs, regression results, remaining checks. |
| `docs/phase-16.md` | What changed for first-audit remediation and how it was verified off-device. |
| `docs/architecture.md` | The historical Phase 0 design record (single-process mpv, Lua UI); see README for the current state. |
| `src/` | Tern TV Lua source (`tv.lua`, `data.lua`, `library.lua`, `ui.lua`, `bitmap.lua`, glyph atlases). |
| `deploy/` | Launcher, fallback input bindings, gamepad map, updater, install notes and port image. |
| `tests/` | Off-device LuaJIT harness: 64 audit tests, 36 UI/UX & extra tests, 18 module tests, 34 AUDIT-2 tests (`test_audit2.py` 12 + `test_audit2_low.py` 22), 8 follow-up tests (`test_audit3.py`) and 8 mascot tests (`test_mascot.py`); baseline comparison. |
| `tests/baseline/` | Four immutable pre-audit snapshots (`tv/data/library/bitmap.orig.lua`) with provenance and SHA-256, used by `run_baseline.py`. |
| `requirements-dev.txt` | The one test dependency (`lupa==2.9`, which bundles LuaJIT 2.1). |
| `.github/workflows/tests.yml` | GitHub Actions: runs the test suite and the baseline check on every push, pull request and manual dispatch. |
| `assets/` | Bundled fonts (Liberation Sans + Droid Sans Fallback for modern; Unifont/Fusion Pixel for retro), patched gptokeyb, licence texts. |
| `tools/` | Release builder (unique build IDs, excludes test probes/samples) and dev deploy helper. |
| `THIRD_PARTY.md` | Third-party notices, modifications and source availability (see §2.6 gaps — N16). |
| `verification/` | Device evidence from earlier phases (retained; untracked large captures). |
| `spike/` | Probe scripts from Phase 0, atlas generator and device regression helpers. |

## Current facts

- The display is 1024×768 over KMSDRM; the app runs as root; `/` is read-only squashfs and `/storage` is writable. `/storage/roms` is exfat (confirmed by `mount` on the device; no journal).
- Stock mpv 0.34.0 (LuaJIT, libass, SDL VO) remains the default; hardware decode via the bundled `gate3a-mpv` (rkmpp-copy) is opt-in and requires a restart. Gate 0–4 passed earlier; see `docs/hardware-decode-gate4.md`.
- `设置 → 播放 → 硬件解码（实验）` is default OFF (explanation below the list names the decoder in use). The launcher reads `hwdec=1` at startup and automatically falls back to stock mpv if the bundle is missing or exits non-zero.
- Tern TV reads `/storage/roms/TV/*.m3u`, `*.m3u8` and `*.txt`. The updater manages its eight remote sources; `更新` is asynchronous and can be cancelled.
- Launcher: `--network-timeout=15`, `--input-conf=fallback.conf` (`q quit` for a dead Lua UI), 15–30 s gptokeyb restart back-off, D-pad key repeat, and separate analog-stick keys (`i/k/j/m`, one-shot and ignored during playback so drift cannot change channel).
- Fonts: modern draws Latin in Liberation Sans and Chinese in Droid Sans Fallback at 1.2× via `src/ui.lua` (no new font file); retro themes use Unifont / Fusion Pixel via the bitmap renderer (atlases regenerated for all UI strings, UX4).
- App/build identity: `Tern TV 2026.12.18 (uiux8)` in About and the startup log; release build `tern-tv-beta-20261218-uiux8`.

## Verification

Off-device, from the repository root (a clean clone needs only the one dev dependency):

```sh
python -m pip install -r requirements-dev.txt
python tests/run_tests.py          # 168 tests
python tests/run_baseline.py       # 64 audit tests vs the pre-audit snapshots: 4 pass / 55 fail / 5 errors
```

- `tests/run_tests.py` — **168 / 168 pass**: 64 audit (`test_audit.py`) + 36 UI/UX & extras (`test_extras.py`) + 18 modules (`test_modules.py`) + 12 AUDIT-2 regression tests (`test_audit2.py`: N1, N2, N3, UX1, UX4) + 22 AUDIT-2 low/UX regression tests (`test_audit2_low.py`: N6, N9, N10, N12, N13, UX2, UX3, UX5–UX12) + 8 follow-up tests (`test_audit3.py`: settings-tab underline, stop log, splash duration/detail/skip/settings rows) + 8 mascot tests (`test_mascot.py`: sprite renderer/palettes/timelines, placements in modern + retro, loader animation, no-mascot-over-video, deploy image/icons).
- `tests/run_baseline.py` — runs `test_audit.py` against the four pre-audit snapshots in `tests/baseline/` (moved into the repo from the old out-of-tree `.tools/*.orig.lua`, N14): **4 pass / 55 fail / 5 errors** of 64. The failures are expected — they show the suite catches the audited regressions. `--expect-regressions` exits 0 only for that expected outcome and is what CI uses.
- CI: `.github/workflows/tests.yml` runs both on `ubuntu-latest` for Python 3.11 and 3.13 on every push, pull request and manual dispatch. The workflow has not yet run on GitHub; a local clean-clone check was done instead.
- Clean-clone check: a file set built only from git-tracked plus new non-ignored files (no `.tools/`), with lupa 2.9 installed from the pinned requirement, gave **152/152** for the uiux6 tree (then 160/160 after uiux7) and baseline **4/55/5** (`--expect-regressions` exit 0). `tests/README.md` covers the harness API, files and coverage; `tests/baseline/README.md` records snapshot provenance and SHA-256.
- The tests run the real `src/*.lua` under LuaJIT with a deterministic mpv stub: F1 cache invalidation, F2 EOF/stall recovery (12 s multi-line countdown; 60 s single-line wait), F3 malformed input, F4 async add/update, F5/F6 event identity and first frame, F7/F8 feedback and recents, F10 durability, F11 resume fallback, F13 URL allowlist, F16/F17 grouping/failover, the UI/UX controls/screens/wording, and the AUDIT-2 regressions (N1 long session, N2 cross-group rows, N3 hint panel, UX1 hint truncation, UX4 atlases; plus N6/N9/N10/N12/N13, UX2/UX3 and UX5–UX12 in `test_audit2_low.py`).
- The original dev layout with lupa at `<workspace>/.tools/lupa` still works as a fallback; it is no longer required.

## Device checks (completed 2026-12-17)

These were run on the `uiux5` build.

The first device pass, the follow-up over SSH and the user's physical checks are recorded in [device-uiux-20261217.md](docs/device-uiux-20261217.md). In short:

1. **U1 hold / analog safety** — user's physical controller pass matched; isolated gptokeyb probe gave 23 D-pad key repeats during a 1.8 s hold and one axis key for a held stick.
2. **F2 Wi-Fi-off stall** — user's physical pass matched (buffering card/countdown); our controlled host blackhole produced EOF reconnect/failover, not a stall, so the user's check is the hardware evidence for the card.
3. **F12 soak** — 10-minute 1080p hardware-decode playback: same PID, no errors/failover, RSS 231.5 → 236.5 MB (+5.0 MB), CPU 66.5% of one core, block temp 58.5–60.2 °C. A longer soak is still optional.
4. **F3 broken playlist** — malformed UTF-8 playlist parsed without error; dead-script START fallback exited cleanly (`mpv exit rc=0`).
5. **UI/UX §9** — user judged Small text readable and HDMI edges not cropped; bench startup 130–280 ms, render 10–80 ms, stop-to-list 10 ms.
6. **First-time button map** — user's first-time-user pass completed and matched.
7. **First run / sources / settings / failure / fast zap** — exercised on hardware; see the device report.

Not re-run on hardware in that pass: first-run cancel/partial-failure variants (covered off-device), a real add-source network download (draft and local-copy flows were exercised), and the gptokeyb supervisor restart back-off (F20).

## Device checks for AUDIT-2 (`uiux6`)

The `uiux6` device pass ran on the NGP45HT on 2026-12-18. Local evidence (gitignored): `verification/audit2-device-20261218/INDEX.md` and `shots/` (19 shots 70–88; shot 77 is a superseded pre-`—` capture). State was snapshotted and restored; 0 Lua errors; EmulationStation active.

The **`uiux7` follow-up checks** (2026-12-18, same device): shot 90 = detailed splash mid-animation (3 s setting, `正在读取节目源…`, 42%); 91 = list after the splash; 92 = 外观 settings with 启动画面 / 启动画面时长 / 启动画面详情; 93 = fixed settings-tab underline with a clear row; startup log `splash: duration=1000ms detail=on` for the default; `end-file reason=stop error=none (stop requested; normal)` after B in playback. Evidence: `verification/followup-device-20261218/INDEX.md` (local, gitignored) and [docs/followup-20261218-uiux7.md](docs/followup-20261218-uiux7.md).

The **`uiux8` mascot checks** (2026-12-18, same device): shots in `verification/mascot-device-20261218/INDEX.md` — 100 splash, 102 amber list (after fixing 101's header/tab overlap), 103 amber About, 104 amber empty, loader frames 11/12, 107 modern list, 108 modern About, 109 modern empty, modern_connect_07, 111 modern first run, 112 amber first run; normal playback shows no mascot. Device state restored; 0 Lua errors; final uiux8 archive installed and hash-verified.

Observed on the device:

- **N2 / N9** — `guovin_full` 体育频道 lists CCTV‑5, CCTV‑5+, 广东体育, 风云足球 (shot 81); `全部分组` shows `体育频道 17 个` (83).
- **N3, N12, UX1, UX2** — the playback hint bar has its opaque panel and all 7 actions incl. `L2/R2 音量`; info card `H.264 硬解`, `AAC 132k`, 296 px (79). Hint lists fit on the list (76), add-source (78) and retro add-source (72); add-source chips are 26 px with 84 px keys (78).
- **N5** — 20 fast DOWN repeats produced exactly one new load (play count 1→2).
- **N6** — uncached sources show `—`, then the count after opening in the same session (`guovin_full 1584`, `iptvorg_us` 1538; 82/84/86). First-open timing was not measured.
- **N7** — `/storage/roms` is **exfat** (no journal; the audit called it FAT); on-device FFI probe `open`→fd 3, `fsync`→0. A power-cut persistence test was not done.
- **N15** — startup log `Tern TV 2026.12.17 (uiux6) start — …`, exactly one `[bench] startup` per launch; About has no `Phase 16` (70).
- **UX3** — connecting CETV-4 is drawn over a full-screen canvas cover; no old picture or logo (80).
- **UX6** — retro empty 收藏 uses the full pane with footer `A 去看 央视频道 ←→ 分组 SELECT 全部分组 START 菜单`; pressing A jumped to 央视频道 (73).
- **UX7** — amber About: app build, `播放器 mpv 0.42`, decoder, data dir, `节目源 10 个 · 频道 803 个`, `开源许可见 THIRD_PARTY.md` (70).
- **UX9 (partly)** — tabs `Animation · Kids · Religious`, `Music · Religious`, `未分类` (85); the resolution tag was harness-only.
- **UX10** — 隐藏分组 `显示中` → after hiding Movies `已隐藏 1 组`, Movies moved last and focused with value `已隐藏` (87/88).
- **UX11** — add-source `快捷词`/chips 26 px, 84 px keys with right padding (78).
- **UX12 (partly)** — `B 返回列表` (80); `卡顿时降低画质` and contextual `A 切换` / no-A hints (74/75); the log-viewer Y label was harness-only.

Not separately device-observed (off-device tests only): N1 (2-hour flaky-Wi-Fi session), N4 (real Wi-Fi-off 60 s wait), N8's retro-failure→modern fallback, N10's info-only→both SELECT step, N11 (amber hold timing), N13 (write counts), UX4 (mono character sizes), UX5 (retro first-run card), UX8 (card heights), UX9's resolution tag, UX12's log Y label. The per-check table is in [docs/audit2-remediation.md](docs/audit2-remediation.md#device-checks-audit-2).

## Third-party licence gaps (N16, open)

[THIRD_PARTY.md](THIRD_PARTY.md) documents the third-party components, modifications and source availability, and ships in the release. Its §2.6 gaps remain **open**: licence texts for Rockchip MPP, libdrm and libdisplay-info and not all of the copied runtime libraries are in `gate3a-mpv/licenses/`, and the modified gptokeyb contains vendor code (`ArcadeExit`) whose complete source tree is not available. This is fine for private use. Before wider publication, add the missing licence texts and either ship the matching vendor source, rebuild from source with the same button-index check, or switch to an unmodified upstream gptokeyb — or obtain legal advice. This build does not change that status.

## Next step

Install the `uiux8` build with `deploy/INSTALL.txt`. The remaining device checks are the ones listed as not separately device-observed above (N1, N4, N10, N11, UX4, UX5, UX8 and the partial UX9/UX12 items; uiux7's any-key skip/1 s capture/new-setting cycling; uiux8's green/dos386/mono variants and full idle blink cycles, all covered off-device). Publish more widely only after the N16 licence work in [THIRD_PARTY.md](THIRD_PARTY.md) §2.6.

# uiux36 — radio polish + AUDIT-8 fixes (AUDIT-8 remediation follow-up) — release record (pre-build)

**Status: uiux36 pre-build — not yet built or published; no uiux36 zips, hashes, `tern-update.json`, `SHA256SUMS` lines, tag, GitHub release, published URL, CI run or device/UX validation exists yet.** **uiux35 is the latest published release** — [uiux35](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux35): release **489750480**, PUBLISHED **2026-12-20T05:58:25Z**, tag/main `fd1c144`, build commit `064b1ac`; CI green at `fd1c144` (uiux35 run 50588601369, main run 50588599278); 9 assets; **device validation Task-128 ALL PASS** (update, metadata waiting/ICY, SomaFM UA, controls/TV, state restored). uiux34 previous published (historical PARTIAL Task-124); uiux33 previous (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL.

**Release title (prepared):** `Tern TV beta 2027-01-07 — uiux36: radio polish + AUDIT-8 fixes (full + lean)`.

**Target:** `Tern TV 2027.01.07 (uiux36)` — `Config.APP_VERSION = 2027.01.07`, `APP_BUILD = uiux36`, `Config.APP_SEQ = 36`, **`min_seq` stays 18**, build id **`tern-tv-beta-20270107-uiux36`**, bundle `e02791f8e6bf` (unchanged). Config bump is in the working tree; final build commit/tag `uiux36` are not created yet. **No uiux36 hashes/tag/CI/device claim.** Feature/audit docs: [AUDIT-8 remediation](audit8-remediation.md) · [radio-mode.md](radio-mode.md) · [radio-acceptance.md](radio-acceptance.md) · [selfupdate.md](selfupdate.md) · [releases index](releases/README.md).

**User-facing notes (`notes_zh`, 3 lines — prepared; exact):**

1. `电台暂停和缓冲时不再遮挡台名，状态与电平更准确。`
2. `电台的地址、收听和退出提示更统一，乱码与退出闪烁已修复。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

Notes follow [release-notes-style.md](release-notes-style.md): ≤3 lines, user-visible, scoped old-updater reassurance (only uiux28-and-older; `min_seq` 18 still lets those versions jump to uiux36). `tern-update.json` will carry exactly these three strings.

## What changed in uiux36 — AUDIT-8 remediation + radio polish

- **V3 updater (fixed):** `stage-bundle` writes the bundle id to `gate3a-mpv.new/.staged`; `stage-app` takes an optional 5th expected bundle id and promotes `.staged`→`.ready` only on an exact match; mismatches, stale trees, app-only updates and old callers without the 5th arg never promote and remove the stale tree + `SOURCE-full.staged`. `on_started` asynchronously removes a leftover `.staged` tree/SOURCE (never a valid `.ready`). Tests: `test_audit8_updater.py` 11 (4 shell tests skipped on Windows; run on Linux CI).
- **V4 radio pause/buffering (fixed):** pause swaps `● ON AIR` for dim `Ⅱ 已暂停` in place, bars flatten/dim; buffering shows `● 缓冲中` in place and dims bars; the TV pause card is not drawn in radio; single-address radio buffering has no card (multi-address keeps the swap-address card with buffering status); level bars step at 1 Hz while on air; radio `电台信息` card moved lower-left to x=24 y=518 (y=480 with sleep timer), clear of ON AIR; modern + retro.
- **V5 radio wording (fixed):** list footer `X 地址`; picker `播放地址 — …` / `N 个地址` / `地址 N` / `Y 测速` / `SELECT 隐藏地址` / `A 收听此地址`; quit `今天听了 …` / `继续听`; About `收听：…`; settings maintenance `已隐藏地址` / `清除记忆地址`, hidden-address screen/toasts/confirm/switch-address/empty state use 地址 language; TV wording unchanged. New `test_radio_wording.py` 27 tests (V4 6, V5 12, V6 2, V7 4, V8/cache 3).
- **V6 DOS 386 goodbye wipe (fixed):** `src/retroview.lua` captures the real 512×384 retro list canvas into `env.last_list_pix` via FFI before `present` (latest scroll position; modal screens do not overwrite it); `src/bootseq.lua` wipes that captured real list, not the fake 频道 01–15 fallback (fake only when there is no capture).
- **V7 UTF-8 guard (fixed):** `Util.is_valid_utf8()` strict validator (rejects lone/truncated/overlong/surrogates/>U+10FFFF; accepts ASCII/CJK/emoji); invalid UTF-8 metadata or media-title → `等待曲目信息…` + `电台直播`, logged once per station; a valid title later still shows. GBK decoding deferred; waiting avoids mojibake.
- **V8 easy items fixed, four design items deferred:** `vid=no` for radio playback and listen-only; TV stays auto (`vid=auto`). **Deferred:** auto-dim/screen-off, one-press sleep timer, per-playback audio-only auto-detection (radio mode remains filename convention `radio` / `电台` / `广播`), and 20 px retro hint shortening (retro radio hint remains 18 px).
- **Hygiene (fixed):** removed the Python-repr metadata parsing branch (Lua table only); About `whats_new()` cached once per About open (modern + retro + overview); README adds a radio bullet and the filename rule, moves the boot/About image to [docs/img/sheet-boot-about.png](../docs/img/sheet-boot-about.png), drops the `(AUDIT-5 L)` heading tag (the README has no hidden legacy token; the licensing test assertion was updated cleanly); docs counts corrected.

## Tests / verification (uiux36 pre-build)

- **740 tests, OK (26 skipped on Windows; four shell-updater tests skipped here run on Linux CI)** — full local suite. New/changed: `test_radio_wording.py` **27**, `test_audit8_regressions.py` **7**, `test_audit8_updater.py` **11** (4 shell skipped Win), `test_radio_mode_ui.py` **21**; version-expectation tests updated for uiux36.
- **SPDX:** clean tracked basis **92** (89 previously tracked covered files + 3 new test files) **after commit**; local working tree **114** (includes 22 untracked `github-build/` scripts). Local `add_spdx_headers.py --check`: **OK — all 114 covered files carry an SPDX-License-Identifier**. Historical `111` counts were dirty-working-tree measurements and are superseded by [audit8-remediation.md](audit8-remediation.md).
- **Glyphs:** **976 / 976 / 6587** (new U+2161 `Ⅱ` added to unifont + fusion); `src/tv.lua` **2,400** lines; **21 application source modules**. No new third-party component, runtime licence text, hardware bundle or source archive; corpus unchanged (`radio-acceptance.m3u` 6,793 B `5a2520f5…`; JSON 16,818 B `2465ff8e…`).
- **README:** **57 lines / 5,018 B** (was 56 L / 4,772 B; ≤16,384 cap; adds one radio bullet + filename rule, image path change, pointer); **INSTALL untouched 56 lines / 3,476 B**. New image file [docs/img/sheet-boot-about.png](../docs/img/sheet-boot-about.png) (536,108 B copy of the audit6 sheet); no release logs/hashes in README. `docs/` is repo-only/not shipped.
- **No uiux36 tag, GitHub release, published URL, CI run or device/UX validation is claimed yet.** uiux35 latest-published facts/hashes unchanged above (Task-128 ALL PASS); uiux34 historical PARTIAL; uiux33 historical PARTIAL. No CI run for these docs edits is claimed.

## Device validation plan — pending (no uiux36 PASS claimed)

1. **Update:** real uiux35 app/a → uiux36 app/b via fixed updater; What's New 3 notes/marker; About Y; update.json matches; state restore. Evidence `verification/uiux36-update-20261220/` or later dated dir (git-ignored).
2. **V4:** pause and buffering in place (no card over station); `Ⅱ 已暂停`/`● 缓冲中`; flat/dim bars; 1 Hz active bars; single-address no card, multi-address swap card; radio `电台信息` clear of ON AIR; modern + retro.
3. **V5:** list footer `X 地址`; picker 播放地址/个地址/地址 N/测速/隐藏地址/收听此地址; quit 今天听了/继续听; About 收听; settings maintenance/hidden-address flow; TV wording unchanged.
4. **V6:** quit from a scrolled radio list in DOS 386 → real list wipes (no fake 频道 rows); selection follows.
5. **V7:** CN/GBK invalid UTF-8 title → waiting + 电台直播, log once; valid CJK/emoji works; 23-entry audio regression incl. SomaFM UA.
6. **V8 easy:** radio/listen-only `vid=no` (no video decode), TV auto; final state restore.

## Limits / history

- **uiux35 is the latest published release** — release 489750480; PUBLISHED 2026-12-20T05:58:25Z; tag/main `fd1c144`; build `064b1ac`; 9 assets; CI green at `fd1c144`; **device validation Task-128 ALL PASS** (metadata waiting/ICY, SomaFM UA, controls/TV, state restored). uiux34 previous published with **historical PARTIAL Task-124** (23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values; fixed in uiux35); uiux33 previous with historical PARTIAL Task-120; uiux32 ALL PASS; uiux31 PARTIAL.
- **No uiux36 hashes/tag/release/published URL/CI/device/UX claim.** `AUDIT-8.md`, `audit8-evidence/`, `audit8-ui-evidence.png` and `radio-stations.m3u` remain untracked (not modified; README image copy to docs/img is the only imagery operation). Docs/fixtures repo-only; README/INSTALL short shipped pages with no release logs; no streams/logos copied; optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. **V8 deferred items are explicitly not in uiux36** (auto-dim/screen-off, one-press sleep timer, per-playback track-list detection, 20 px retro hint).
- Related records: [AUDIT-8.md](../AUDIT-8.md) · [AUDIT-8 remediation](audit8-remediation.md) · [uiux35-release.md](uiux35-release.md) (PUBLISHED, Task-128 ALL PASS) · [uiux34-release.md](uiux34-release.md) (historical PARTIAL) · [uiux33-release.md](uiux33-release.md) · [radio-mode.md](radio-mode.md) · [radio-acceptance.md](radio-acceptance.md) · [selfupdate.md](selfupdate.md) · [audit7-remediation.md](audit7-remediation.md) · [tests/README.md](../tests/README.md) · [release/README.md](../release/README.md).

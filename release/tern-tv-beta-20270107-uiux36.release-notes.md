# Tern TV beta 2027-01-07 — uiux36: radio polish + AUDIT-8 fixes (full + lean)

**Status: uiux36 pre-build — not yet built or published.** No uiux36 zips, hashes, tag, GitHub release, CI run or device/UX validation exists yet. **uiux35 is the latest published release** — [uiux35](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux35): release **489750480**, PUBLISHED **2026-12-20T05:58:25Z**, tag/main `fd1c144`, build commit `064b1ac`; CI green at `fd1c144` (uiux35 run 50588601369, main run 50588599278); 9 assets; **device validation Task-128 ALL PASS**. uiux34 previous published (historical PARTIAL Task-124); uiux33 previous (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL.

**Build (target):** `uiux36` — `Tern TV 2027.01.07 (uiux36)`; `Config.APP_SEQ = 36`; `min_seq` stays 18; build id `tern-tv-beta-20270107-uiux36`; bundle `e02791f8e6bf`; final build commit/tag `uiux36` not created yet. Docs: [AUDIT-8 remediation](../docs/audit8-remediation.md) · [radio-mode.md](../docs/radio-mode.md) · [radio-acceptance.md](../docs/radio-acceptance.md) · [uiux36 release record](../docs/uiux36-release.md) · [uiux35 record](../docs/uiux35-release.md).

## Update notes (exact `notes_zh`, also shown in the app)

1. `电台暂停和缓冲时不再遮挡台名，状态与电平更准确。`
2. `电台的地址、收听和退出提示更统一，乱码与退出闪烁已修复。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

Short, user-facing, per the [release-notes style](../docs/release-notes-style.md): at most 3 lines, user-visible, with a scoped old-updater reassurance (only uiux28-and-older; `min_seq` 18 still lets those versions jump to uiux36). `tern-update.json` will carry exactly these three strings.

## What's fixed in uiux36 — AUDIT-8 remediation + radio polish

- **V3 — stale `.staged` guard:** `stage-bundle` writes the bundle id to `gate3a-mpv.new/.staged`; `stage-app` takes an optional 5th expected bundle id and promotes `.staged`→`.ready` only on an exact match. A mismatch, stale tree, app-only update or old caller never promotes; the stale `gate3a-mpv.new`/`SOURCE-full.staged` is removed. `on_started` asynchronously cleans leftover `.staged`/SOURCE at boot (never a valid `.ready`). Tests: `test_audit8_updater.py` 11 (4 shell tests skipped on Windows; run on Linux CI).
- **V4 — pause/buffering in place:** in radio, pause swaps `● ON AIR` for dim `Ⅱ 已暂停`; buffering shows `● 缓冲中`; bars flatten/dim while paused/buffering and step at 1 Hz while on air. The TV pause card is not drawn in radio; single-address radio buffering has no card (multi-address keeps the swap card with buffering status). Radio `电台信息` moves lower-left to x=24 y=518 (y=480 with sleep timer), clear of ON AIR; modern + retro.
- **V5 — radio wording:** list footer `X 地址`; line picker `播放地址 — …` / `N 个地址` / `地址 N` / `Y 测速` / `SELECT 隐藏地址` / `A 收听此地址`; quit `今天听了 …` / `继续听`; About `收听：…`; settings maintenance `已隐藏地址` / `清除记忆地址`, hidden-address screen/toasts/confirm/switch-address/empty state. TV wording unchanged.
- **V6 — DOS 386 goodbye wipes the real list:** `retroview.lua` captures the real 512×384 retro list canvas (including scroll position) into `env.last_list_pix` via FFI before present; `bootseq.lua` wipes that frame. The hard-coded fake list is fallback only when there is no capture.
- **V7 — UTF-8 guard:** `Util.is_valid_utf8()` strict validator (rejects lone/truncated/overlong/surrogates/>U+10FFFF; accepts ASCII/CJK/emoji). Invalid UTF-8 metadata or media-title → `等待曲目信息…` + `电台直播`; logged once per station; a later valid title still shows. GBK decoding itself is deferred.
- **V8 — easy part fixed; four design items deferred:** `vid=no` for radio playback and listen-only; TV stays auto. **Deferred:** auto-dim/screen-off, one-press sleep timer, per-playback audio-only detection (radio mode remains the filename convention `radio` / `电台` / `广播`), 20 px retro hint shortening (retro radio hint remains 18 px).
- **Hygiene:** Python-repr metadata parsing removed (Lua table only); About `whats_new()` cached once per About open; README adds a radio bullet + filename rule, moves the boot/About image to [docs/img/sheet-boot-about.png](../docs/img/sheet-boot-about.png), drops the visible `(AUDIT-5 L)` heading tag; doc counts corrected (clean tracked SPDX 92 after commit / local 114 incl. untracked github-build scripts).

## Tests / verification (uiux36 pre-build)

- **740 tests, OK (26 skipped on Windows; four shell-updater tests skipped here run on Linux CI)** — full local suite. New: `test_radio_wording.py` 27, `test_audit8_regressions.py` 7, `test_audit8_updater.py` 11 (4 shell skipped Win); `test_radio_mode_ui.py` 21; version expectations updated for uiux36.
- **SPDX:** clean tracked basis **92** (89 + 3 new test files) after commit; local **114** (includes 22 untracked `github-build/` scripts); local check reports all 114 covered files OK. Historical `111` claims were dirty-working-tree measurements — corrected in [AUDIT-8 remediation](../docs/audit8-remediation.md).
- **Glyphs 976 / 976 / 6587** (new U+2161 `Ⅱ` added to unifont + fusion); `src/tv.lua` 2,400 lines; 21 application source modules. No new third-party component, licence text, hardware bundle or source archive; corpus unchanged (`radio-acceptance.m3u` 6,793 B `5a2520f5…`; JSON 16,818 B `2465ff8e…`).
- **README 57 lines / 5,018 B** (≤16,384 cap; adds radio bullet + filename rule, image path, pointer); **INSTALL untouched 56 lines / 3,476 B**. No release logs/hashes in README. `docs/` is repo-only and not shipped.
- **No uiux36 hashes/tag/CI/device/UX claim yet.** uiux35 latest-published facts/hashes unchanged (release 489750480; 2026-12-20T05:58:25Z; tag/main `fd1c144`; build `064b1ac`; CI green at `fd1c144`: uiux35 run 50588601369, main run 50588599278; 9 assets; Task-128 ALL PASS); uiux34 previous historical PARTIAL; uiux33 previous historical PARTIAL. No CI run for these docs edits is claimed.

## Device validation plan — pending; no uiux36 PASS claimed

1. **Update:** real uiux35 → uiux36 via the fixed updater; What's New 3 notes/marker; About Y; update.json match; state restore. Evidence `verification/uiux36-update-20261220/` or later dated dir (git-ignored).
2. **V4/V5:** pause/buffering in place + flat bars + info card clear of ON AIR (modern + retro); address wording across list/picker/quit/About/settings, TV unchanged.
3. **V6/V7:** DOS quit from a scrolled radio list wipes the real list; invalid UTF-8 (GBK) title waits + logs once, valid CJK/emoji shows; 23-entry audio regression incl. SomaFM UA.
4. **V8 easy:** radio/listen-only `vid=no`, TV auto; final state restore.

## Limits / history

Update JSON is not signed; no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in/default OFF. Radio mode is filename-convention only (auto-detection deferred); no logo/art pipeline; no new playlist adapters; no recording/seek; GBK decoding deferred; metadata depends on stream ICY/title; docs/fixtures repo-only. **V8 deferred items are explicitly not in uiux36:** auto-dim/screen-off, one-press sleep timer, per-playback track-list detection, 20 px retro hint. `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied. Optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. README/INSTALL are short shipped pages — release history belongs in CHANGELOG/docs, not there. **AUDIT-8.md / audit8-evidence/ / audit8-ui-evidence.png are untracked and not modified** (README image copy to `docs/img/` is the only imagery operation). **uiux35 is the latest published release** (release 489750480; 2026-12-20T05:58:25Z; tag/main `fd1c144`; build `064b1ac`; 9 assets; CI green at `fd1c144`; **Task-128 ALL PASS**); uiux34 previous published (historical PARTIAL Task-124); uiux33 previous (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL. Previous release: [docs/uiux35-release.md](../docs/uiux35-release.md).

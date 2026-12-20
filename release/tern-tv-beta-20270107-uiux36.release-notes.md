# Tern TV beta 2027-01-07 — uiux36: radio polish + AUDIT-8 fixes (full + lean)

**Status: release prepared — awaiting publication.** Final artifacts are built in `release/` and verified locally; **no uiux36 tag, GitHub release, published URL, CI run for a tag/release, anonymous-URL/digest check or device/UX validation is claimed yet.** **CI green at the final build commit `6456121`:** main **Tests** run **50593234884**, success 2026-12-20T06:51:56Z (Linux, includes the new shell updater tests). **uiux35 remains the latest published release** — [uiux35](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux35): release **489750480**, PUBLISHED **2026-12-20T05:58:25Z**, tag/main `fd1c144`, build commit `064b1ac`; CI green at `fd1c144` (uiux35 run 50588601369, main run 50588599278); 9 assets; **device validation Task-128 ALL PASS**. uiux34 previous published (historical PARTIAL Task-124); uiux33 previous (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL.

**Build:** `tern-tv-beta-20270107-uiux36` — `Tern TV 2027.01.07 (uiux36)`; `Config.APP_SEQ = 36`; `min_seq` stays 18; bundle `e02791f8e6bf`; **final build commit `6456121`**; **target tag `uiux36` not created yet**; manifest `created_utc=2026-12-20T06:52:11Z`; `tern-update.json` `published=2026-12-20T06:52:20Z` (build time). VERSION in both zips `commit=6456121`. Docs: [AUDIT-8 remediation](../docs/audit8-remediation.md) · [radio-mode.md](../docs/radio-mode.md) · [radio-acceptance.md](../docs/radio-acceptance.md) · [uiux36 release record](../docs/uiux36-release.md) · [uiux35 record](../docs/uiux35-release.md).

## Update notes (exact `notes_zh`, also shown in the app)

1. `电台暂停和缓冲时不再遮挡台名，状态与电平更准确。`
2. `电台的地址、收听和退出提示更统一，乱码与退出闪烁已修复。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

Short, user-facing, per the [release-notes style](../docs/release-notes-style.md): at most 3 lines, user-visible, with a scoped old-updater reassurance (only uiux28-and-older; `min_seq` 18 still lets those versions jump to uiux36). `tern-update.json` carries exactly these three strings.

## What's fixed in uiux36 — AUDIT-8 remediation + radio polish

- **V3 — stale `.staged` guard:** `stage-bundle` writes the bundle id to `gate3a-mpv.new/.staged`; `stage-app` takes an optional 5th expected bundle id and promotes `.staged`→`.ready` only on an exact match. A mismatch, stale tree, app-only update or old caller never promotes; the stale `gate3a-mpv.new`/`SOURCE-full.staged` is removed. `on_started` asynchronously cleans leftover `.staged`/SOURCE at boot (never a valid `.ready`). Tests: `test_audit8_updater.py` 11 (4 shell tests skipped on Windows; run on Linux CI).
- **V4 — pause/buffering in place:** in radio, pause swaps `● ON AIR` for dim `Ⅱ 已暂停`; buffering shows `● 缓冲中`; bars flatten/dim while paused/buffering and step at 1 Hz while on air. The TV pause card is not drawn in radio; single-address radio buffering has no card (multi-address keeps the swap card with buffering status). Radio `电台信息` moves lower-left to x=24 y=518 (y=480 with sleep timer), clear of ON AIR; modern + retro.
- **V5 — radio wording:** list footer `X 地址`; line picker `播放地址 — …` / `N 个地址` / `地址 N` / `Y 测速` / `SELECT 隐藏地址` / `A 收听此地址`; quit `今天听了 …` / `继续听`; About `收听：…`; settings maintenance `已隐藏地址` / `清除记忆地址`, hidden-address screen/toasts/confirm/switch-address/empty state. TV wording unchanged.
- **V6 — DOS 386 goodbye wipes the real list:** `retroview.lua` captures the real 512×384 retro list canvas (including scroll position) into `env.last_list_pix` via FFI before present; `bootseq.lua` wipes that frame. The hard-coded fake list is fallback only when there is no capture.
- **V7 — UTF-8 guard:** `Util.is_valid_utf8()` strict validator (rejects lone/truncated/overlong/surrogates/>U+10FFFF; accepts ASCII/CJK/emoji). Invalid UTF-8 metadata or media-title → `等待曲目信息…` + `电台直播`; logged once per station; a later valid title still shows. GBK decoding itself is deferred.
- **V8 — easy part fixed; four design items deferred:** `vid=no` for radio playback and listen-only; TV stays auto. **Deferred:** auto-dim/screen-off, one-press sleep timer, per-playback audio-only detection (radio mode remains the filename convention `radio` / `电台` / `广播`), 20 px retro hint shortening (retro radio hint remains 18 px).
- **Hygiene:** Python-repr metadata parsing removed (Lua table only); About `whats_new()` cached once per About open; README adds a radio bullet + filename rule, moves the boot/About image to [docs/img/sheet-boot-about.png](../docs/img/sheet-boot-about.png), drops the visible `(AUDIT-5 L)` heading tag; doc counts corrected (clean tracked SPDX 92 after commit / local 114 incl. untracked github-build scripts).

## Final artifacts (release prepared — awaiting publication; verified locally)

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-beta-20270107-uiux36-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux36/tern-tv-beta-20270107-uiux36-full.zip) | full build, **236 payload files**, hardware-decode bundle + runtime licence texts | **27,489,889 B** | `17054b3c396c4b2cacf19e0dd2b542f4d7af0a491bed274a6b2fcc395b326bb4` |
| [`tern-tv-beta-20270107-uiux36-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux36/tern-tv-beta-20270107-uiux36-lean.zip) | lean build, **66 payload files**, no `gate3a-mpv`; hardware decode shows 不可用 | **3,639,607 B** | `807dc9bf94d2186434a45e0606ff6011aec34be2b17296be35a699f950313098` |
| [`tern-update.json`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux36/tern-update.json) | update metadata | **999 B** | `d02ad1c1abc80909939a39eb0785112dc46ba08650dfcc4d577fc3c3537827dc` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive (uiux16, unchanged bytes) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips `--verify` OK (**236 full / 66 lean payload files**); full zip **238** / lean zip **68** entries incl. `manifest.json` + `manifest.sha256`; manifest `created_utc` `2026-12-20T06:52:11Z`; `VERSION` `commit=6456121`; **0 `docs/` entries**; README **5,018 B / 57 lines**, INSTALL **3,476 B / 56 lines** ship.
- `tern-update.json`: schema 1, seq 36, version 2027.01.07, label uiux36, min_seq 18, `published=2026-12-20T06:52:20Z` (build time), `bundle_id=e02791f8e6bf`; tag-pinned uiux36 URLs; notes exact 3 lines. **`--verify-update-json` OK.**
- **`SHA256SUMS` now 6,235 B, sha256 `a9a51b37d31e6f18e92eb89493efd5d320c84d5a58d31121ba97294b033e70d5`**: **64 lines**; old lines kept; appends uiux36 full / lean / `tern-update.json`; **`tern-update.json` appears nineteen times** (18 historical uiux18–uiux35 lines plus the new line ending `d02ad1c1`).
- Sidecars 104 B each: full `5dfef35920ad12a5f38e8c6bad4734939abdfd5ba04b8c448474a32401cd4a7d`; lean `f91d883261ce3e6b79009c5b45edab2850a2d5d3f5e1b7a13a0b9ea640757fff`. Reused source archive unchanged uiux16 bytes (281,842,225 B / `0fee7eee…a3d2`); hardware bundle unchanged.
- **Release set (target): 9 assets = 7 uploaded + 2 auto** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 6,235 B, reused source archive, and `tern-update.json` **uploaded last**; GitHub auto-adds 2 source archives. Target tag: `https://github.com/liu-yihong/Tern-TV/releases/tag/uiux36` (**not live yet**).

## Tests / verification (uiux36 release prepared)

- **740 tests, OK (26 skipped on Windows; four shell-updater tests skipped here run on Linux CI)** — full local suite. New: `test_radio_wording.py` 27, `test_audit8_regressions.py` 7, `test_audit8_updater.py` 11 (4 shell skipped Win); `test_radio_mode_ui.py` 21; version expectations updated for uiux36.
- **SPDX:** clean tracked basis **92** (89 + 3 new test files) after commit; local **114** (includes 22 untracked `github-build/` scripts); local check reports all 114 covered files OK. Historical `111` claims were dirty-working-tree measurements — corrected in [AUDIT-8 remediation](../docs/audit8-remediation.md).
- **Glyphs 976 / 976 / 6587** (new U+2161 `Ⅱ` added to unifont + fusion); `src/tv.lua` 2,400 lines; 21 application source modules. No new third-party component, licence text, hardware bundle or source archive; corpus unchanged (`radio-acceptance.m3u` 6,793 B `5a2520f5…`; JSON 16,818 B `2465ff8e…`).
- **README 57 lines / 5,018 B** (≤16,384 cap; adds radio bullet + filename rule, image path, pointer); **INSTALL untouched 56 lines / 3,476 B**. No release logs/hashes in README. `docs/` is repo-only and not shipped.
- **No uiux36 tag, GitHub release, published URL, anonymous-URL/digest check or device/UX validation is claimed yet.** CI is green at the final build commit `6456121` (run 50593234884); no CI run for these docs edits is claimed. uiux35 latest-published facts/hashes unchanged (release 489750480; 2026-12-20T05:58:25Z; tag/main `fd1c144`; build `064b1ac`; CI green at `fd1c144`: uiux35 run 50588601369, main run 50588599278; 9 assets; Task-128 ALL PASS); uiux34 previous historical PARTIAL; uiux33 previous historical PARTIAL.

## Publication checklist (pending)

1. Create tag `uiux36` at the release commit (`6456121`) and a **draft** GitHub release; title **`Tern TV beta 2027-01-07 — uiux36: radio polish + AUDIT-8 fixes (full + lean)`**; paste this description.
2. Upload the 7 assets: full zip (27,489,889 B, `17054b3c…6bb4`), full `.sha256` (104 B), lean zip (3,639,607 B, `807dc9bf…3098`), lean `.sha256` (104 B), `SHA256SUMS` (6,235 B, `a9a51b37…e70d5`), reused old-name source archive (281,842,225 B, `0fee7eee…a3d2`), and **`tern-update.json` (999 B, `d02ad1c1…27dc`) last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux36 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON seq 36/label uiux36/bundle `e02791f8e6bf`; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No docs-commit CI claim until then.

## Device validation plan — pending; no uiux36 PASS claimed

1. **Update:** real uiux35 → uiux36 via the fixed updater; What's New 3 notes/marker; About Y; update.json match; state restore. Evidence `verification/uiux36-update-20261220/` or later dated dir (git-ignored).
2. **V4/V5:** pause/buffering in place + flat bars + info card clear of ON AIR (modern + retro); address wording across list/picker/quit/About/settings, TV unchanged.
3. **V6/V7:** DOS quit from a scrolled radio list wipes the real list; invalid UTF-8 (GBK) title waits + logs once, valid CJK/emoji shows; 23-entry audio regression incl. SomaFM UA.
4. **V8 easy:** radio/listen-only `vid=no`, TV auto; final state restore.

## Limits / history

Update JSON is not signed; no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in/default OFF. Radio mode is filename-convention only (auto-detection deferred); no logo/art pipeline; no new playlist adapters; no recording/seek; GBK decoding deferred; metadata depends on stream ICY/title; docs/fixtures repo-only. **V8 deferred items are explicitly not in uiux36:** auto-dim/screen-off, one-press sleep timer, per-playback track-list detection, 20 px retro hint. `radio-stations.m3u` untracked; radio acceptance list link-only; no streams/logos copied. Optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. README/INSTALL are short shipped pages — release history belongs in CHANGELOG/docs, not there. **AUDIT-8.md / audit8-evidence/ / audit8-ui-evidence.png are untracked and not modified** (README image copy to `docs/img/` is the only imagery operation). **uiux35 is the latest published release** (release 489750480; 2026-12-20T05:58:25Z; tag/main `fd1c144`; build `064b1ac`; 9 assets; CI green at `fd1c144`; **Task-128 ALL PASS**); uiux34 previous published (historical PARTIAL Task-124); uiux33 previous (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL. Previous release: [docs/uiux35-release.md](../docs/uiux35-release.md).

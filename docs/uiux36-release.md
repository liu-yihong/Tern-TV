# uiux36 — radio polish + AUDIT-8 fixes (AUDIT-8 remediation follow-up) — release record (release prepared — awaiting publication)

**Status: release prepared — awaiting publication.** Final artifacts are built in `release/` and verified locally; **no uiux36 tag, GitHub release, published URL, CI run for a tag/release or device/UX validation is claimed yet.** **CI green at the final build commit `6456121`:** main **Tests** run **50593234884**, success 2026-12-20T06:51:56Z (Linux, includes the new shell updater tests). **uiux35 remains the latest published release** — [uiux35](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux35): release **489750480**, PUBLISHED **2026-12-20T05:58:25Z**, tag/main `fd1c144`, build commit `064b1ac`; CI green at `fd1c144` (uiux35 run 50588601369, main run 50588599278); 9 assets; **device validation Task-128 ALL PASS** (update, metadata waiting/ICY, SomaFM UA, controls/TV, state restored). uiux34 previous published (historical PARTIAL Task-124); uiux33 previous (historical PARTIAL Task-120); uiux32 previous ALL PASS; uiux31 historical PARTIAL.

**Release title:** `Tern TV beta 2027-01-07 — uiux36: radio polish + AUDIT-8 fixes (full + lean)`.

**Build:** `tern-tv-beta-20270107-uiux36` — `Tern TV 2027.01.07 (uiux36)`, `Config.APP_VERSION = 2027.01.07`, `APP_BUILD = uiux36`, `Config.APP_SEQ = 36`, **`min_seq` stays 18**, bundle **`e02791f8e6bf`**. **Final build commit: `6456121`**; **target tag `uiux36` not created yet**. `VERSION` in both zips: `build=tern-tv-beta-20270107-uiux36`, `seq=36`, `version=2027.01.07`, `label=uiux36`, `commit=6456121`. Manifest `created_utc` = `2026-12-20T06:52:11Z`. `tern-update.json` carries `published=2026-12-20T06:52:20Z` (build time; not a GitHub publication claim).

**User-facing notes (`notes_zh`, 3 lines — prepared; exact):**

1. `电台暂停和缓冲时不再遮挡台名，状态与电平更准确。`
2. `电台的地址、收听和退出提示更统一，乱码与退出闪烁已修复。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

Notes follow [release-notes-style.md](release-notes-style.md): ≤3 lines, user-visible, with a **scoped old-updater reassurance** (only uiux28-and-older; `min_seq` 18 still lets those versions jump to uiux36). `tern-update.json` carries exactly these three strings.

## What changed in uiux36 — AUDIT-8 remediation + radio polish

- **V3 updater (fixed):** `stage-bundle` writes the bundle id to `gate3a-mpv.new/.staged`; `stage-app` takes an optional 5th expected bundle id and promotes `.staged`→`.ready` only on an exact match; mismatches, stale trees, app-only updates and old callers without the 5th arg never promote and remove the stale tree + `SOURCE-full.staged`. `on_started` asynchronously removes a leftover `.staged` tree/SOURCE (never a valid `.ready`). Tests: `test_audit8_updater.py` 11 (4 shell tests skipped on Windows; run on Linux CI).
- **V4 radio pause/buffering (fixed):** pause swaps `● ON AIR` for dim `Ⅱ 已暂停` in place, bars flatten/dim; buffering shows `● 缓冲中` in place and dims bars; the TV pause card is not drawn in radio; single-address radio buffering has no card (multi-address keeps the swap-address card with buffering status); level bars step at 1 Hz while on air; radio `电台信息` card moved lower-left to x=24 y=518 (y=480 with sleep timer), clear of ON AIR; modern + retro.
- **V5 radio wording (fixed):** list footer `X 地址`; picker `播放地址 — …` / `N 个地址` / `地址 N` / `Y 测速` / `SELECT 隐藏地址` / `A 收听此地址`; quit `今天听了 …` / `继续听`; About `收听：…`; settings maintenance `已隐藏地址` / `清除记忆地址`, hidden-address screen/toasts/confirm/switch-address/empty state use 地址 language; TV wording unchanged. New `test_radio_wording.py` 27 tests (V4 6, V5 12, V6 2, V7 4, V8/cache 3).
- **V6 DOS 386 goodbye wipe (fixed):** `src/retroview.lua` captures the real 512×384 retro list canvas into `env.last_list_pix` via FFI before `present` (latest scroll position; modal screens do not overwrite it); `src/bootseq.lua` wipes that captured real list, not the fake 频道 01–15 fallback (fake only when there is no capture).
- **V7 UTF-8 guard (fixed):** `Util.is_valid_utf8()` strict validator (rejects lone/truncated/overlong/surrogates/>U+10FFFF; accepts ASCII/CJK/emoji); invalid UTF-8 metadata or media-title → `等待曲目信息…` + `电台直播`, logged once per station; a valid title later still shows. GBK decoding deferred; waiting avoids mojibake.
- **V8 easy items fixed, four design items deferred:** `vid=no` for radio playback and listen-only; TV stays auto (`vid=auto`). **Deferred:** auto-dim/screen-off, one-press sleep timer, per-playback audio-only auto-detection (radio mode remains filename convention `radio` / `电台` / `广播`), and 20 px retro hint shortening (retro radio hint remains 18 px).
- **Hygiene (fixed):** removed the Python-repr metadata parsing branch (Lua table only); About `whats_new()` cached once per About open (modern + retro + overview); README radio bullet + filename rule; boot/About image moved to [docs/img/sheet-boot-about.png](../docs/img/sheet-boot-about.png) (536,108 B, identical copy); `(AUDIT-5 L)` heading tag dropped with no hidden legacy comment; docs counts corrected.

## Final artifacts (release prepared — awaiting publication; verified locally)

| Asset | Payload / contents | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20270107-uiux36-full.zip` | full build, **236 payload files**, hardware-decode bundle + runtime licence texts | **27,489,889 B** | `17054b3c396c4b2cacf19e0dd2b542f4d7af0a491bed274a6b2fcc395b326bb4` |
| `tern-tv-beta-20270107-uiux36-lean.zip` | lean build, **66 payload files**, no `gate3a-mpv`; hardware decode shows 不可用 | **3,639,607 B** | `807dc9bf94d2186434a45e0606ff6011aec34be2b17296be35a699f950313098` |
| `tern-update.json` | update metadata | **999 B** | `d02ad1c1abc80909939a39eb0785112dc46ba08650dfcc4d577fc3c3537827dc` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive (uiux16, unchanged bytes) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips `--verify` OK (**236 full / 66 lean payload files**); full zip **238** / lean zip **68** entries incl. `manifest.json` + `manifest.sha256`; manifest `created_utc` `2026-12-20T06:52:11Z`; `VERSION` `commit=6456121`; **0 `docs/` entries**; `README.md` **5,018 B** and `INSTALL.txt` **3,476 B / 56 lines** ship; 57 README lines. Payload counts unchanged (236 / 66).
- `tern-update.json`: schema 1, seq **36**, version **2027.01.07**, label **uiux36**, min_seq **18**, `published=2026-12-20T06:52:20Z` (build time), `bundle_id=e02791f8e6bf`; tag-pinned target URLs under `https://github.com/liu-yihong/Tern-TV/releases/download/uiux36/…`; `notes_zh` = the three lines above. **`--verify-update-json` OK** (`build tern-tv-beta-20270107-uiux36 seq 36`).
- **`SHA256SUMS` now 6,235 B, sha256 `a9a51b37d31e6f18e92eb89493efd5d320c84d5a58d31121ba97294b033e70d5`**: **64 lines**; all old lines kept; appends uiux36 full / lean / `tern-update.json`. **`tern-update.json` appears nineteen times** — the 18 historical uiux18–uiux35 lines are kept and the new last line ends `d02ad1c1`.
- Sidecars are 104 B each: full sidecar sha256 `5dfef35920ad12a5f38e8c6bad4734939abdfd5ba04b8c448474a32401cd4a7d`; lean sidecar sha256 `f91d883261ce3e6b79009c5b45edab2850a2d5d3f5e1b7a13a0b9ea640757fff`. **Reused source archive** unchanged uiux16 bytes: 281,842,225 B / `0fee7eee…a3d2`; hardware bundle unchanged (`e02791f8e6bf`).
- **Release set (target): 9 assets = 7 uploaded + 2 auto** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 6,235 B, reused old-name source archive, and `tern-update.json` **uploaded last**; GitHub auto-adds 2 source archives. Target links (not live yet): [tag `uiux36`](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux36) · [full zip](https://github.com/liu-yihong/Tern-TV/releases/download/uiux36/tern-tv-beta-20270107-uiux36-full.zip) · [lean zip](https://github.com/liu-yihong/Tern-TV/releases/download/uiux36/tern-tv-beta-20270107-uiux36-lean.zip) · [update JSON](https://github.com/liu-yihong/Tern-TV/releases/download/uiux36/tern-update.json).

## Tests / verification (uiux36 release prepared)

- **740 tests, OK (26 skipped on Windows; four shell-updater tests skipped here run on Linux CI)** — full local suite; **CI green at `6456121`: run 50593234884** (main Tests; success 2026-12-20T06:51:56Z — Linux includes the new shell updater tests). New/changed: `test_radio_wording.py` **27**, `test_audit8_regressions.py` **7**, `test_audit8_updater.py` **11** (4 shell skipped Win), `test_radio_mode_ui.py` **21**; version expectations updated for uiux36.
- **SPDX:** clean tracked basis **92** (89 previously tracked covered files + 3 new test files) after commit; local working tree **114** (includes 22 untracked `github-build/` scripts). Local `add_spdx_headers.py --check`: **OK — all 114 covered files carry an SPDX-License-Identifier**. Historical `111` counts were dirty-working-tree measurements and are superseded by [audit8-remediation.md](audit8-remediation.md).
- **Glyphs:** **976 / 976 / 6587** (new U+2161 `Ⅱ` added to unifont + fusion); `src/tv.lua` **2,400** lines; **21 application source modules**. No new third-party component, runtime licence text, hardware bundle or source archive; corpus unchanged (`radio-acceptance.m3u` 6,793 B `5a2520f5…`; JSON 16,818 B `2465ff8e…`).
- **README:** **57 lines / 5,018 B** (≤16,384 cap; was 56 L / 4,772 B; radio bullet + filename rule, image path, pointer); **INSTALL untouched 56 lines / 3,476 B**; no release logs/hashes; image [docs/img/sheet-boot-about.png](../docs/img/sheet-boot-about.png) (536,108 B, same sha as `audit6-evidence/sheet-boot-about.png`); `docs/` repo-only/not shipped.
- **No uiux36 tag, GitHub release, published URL, anonymous-URL/digest check or device/UX validation is claimed yet.** CI is green at the final build commit `6456121` (run 50593234884); no CI run for docs edits is claimed. uiux35 latest-published facts/hashes unchanged above (Task-128 ALL PASS); uiux34 historical PARTIAL; uiux33 historical PARTIAL.

## Publication checklist (pending)

1. Create tag `uiux36` at the release commit (`6456121`) and a **draft** GitHub release; title **`Tern TV beta 2027-01-07 — uiux36: radio polish + AUDIT-8 fixes (full + lean)`**; paste [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md).
2. Upload the 7 assets: full zip (27,489,889 B, `17054b3c…6bb4`), full `.sha256` (104 B), lean zip (3,639,607 B, `807dc9bf…3098`), lean `.sha256` (104 B), `SHA256SUMS` (6,235 B, `a9a51b37…e70d5`), reused old-name source archive (281,842,225 B, `0fee7eee…a3d2`), and **`tern-update.json` (999 B, `d02ad1c1…27dc`) last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux36 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON seq 36/label uiux36/bundle `e02791f8e6bf`; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No docs-commit CI claim until then.

## Device validation plan — pending (no uiux36 PASS claimed)

1. **Update:** real uiux35 app/a → uiux36 app/b via fixed updater; What's New 3 notes/marker; About Y; update.json matches; state restore. Evidence `verification/uiux36-update-20261220/` or later dated dir (git-ignored).
2. **V4:** pause and buffering in place (no card over station); `Ⅱ 已暂停`/`● 缓冲中`; flat/dim bars; 1 Hz active bars; single-address no card, multi-address swap card; radio `电台信息` clear of ON AIR; modern + retro.
3. **V5:** list footer `X 地址`; picker 播放地址/个地址/地址 N/测速/隐藏地址/收听此地址; quit 今天听了/继续听; About 收听; settings maintenance/hidden-address flow; TV wording unchanged.
4. **V6/V7:** quit from a scrolled radio list in DOS 386 → real list wipes; CN/GBK invalid UTF-8 → waiting + 电台直播, log once; valid CJK/emoji works; 23-entry audio regression incl. SomaFM UA.
5. **V8 easy:** radio/listen-only `vid=no` (no video decode), TV auto; final state restore.

## Limits / history

- **uiux35 is the latest published release** — release 489750480; PUBLISHED 2026-12-20T05:58:25Z; tag/main `fd1c144`; build `064b1ac`; 9 assets; CI green at `fd1c144`: uiux35 run 50588601369, main run 50588599278; **device validation Task-128 ALL PASS**. uiux34 previous published with **historical PARTIAL Task-124** (23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values; fixed in uiux35); uiux33 previous with historical PARTIAL Task-120; uiux32 ALL PASS; uiux31 PARTIAL.
- **No uiux36 tag/release/published URL/device/UX claim.** `AUDIT-8.md`, `audit8-evidence/`, `audit8-ui-evidence.png` and `radio-stations.m3u` remain untracked (not modified; README image copy to docs/img is the only imagery operation). Docs/fixtures repo-only; README/INSTALL short shipped pages with no release logs; no streams/logos copied; optional issue QR not implemented; AUDIT-6 §5.2/§5.4 not requested/not implemented. **V8 deferred items are explicitly not in uiux36** (auto-dim/screen-off, one-press sleep timer, per-playback track-list detection, 20 px retro hint).
- Related records: [AUDIT-8.md](../AUDIT-8.md) · [AUDIT-8 remediation](audit8-remediation.md) · [uiux35-release.md](uiux35-release.md) (PUBLISHED, Task-128 ALL PASS) · [uiux34-release.md](uiux34-release.md) (historical PARTIAL) · [uiux33-release.md](uiux33-release.md) · [radio-mode.md](radio-mode.md) · [radio-acceptance.md](radio-acceptance.md) · [selfupdate.md](selfupdate.md) · [audit7-remediation.md](audit7-remediation.md) · [tests/README.md](../tests/README.md) · [release/README.md](../release/README.md).

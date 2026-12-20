# Tern TV — AUDIT-7 remediation map (uiux31 release prepared — awaiting publication)

**Status: uiux31 release prepared — awaiting publication.** Final artifacts are built and verified locally; **no uiux31 tag, release, published URL, CI run or device validation is claimed yet.** Target: `Tern TV 2027.01.02 (uiux31)`, `Config.APP_SEQ = 31`, `min_seq` stays 18, final build commit **`456f066`**, build id `tern-tv-beta-20270102-uiux31`, bundle `e02791f8e6bf`; target tag `uiux31` not created yet. uiux30 remains the latest published release (release 489620297; PUBLISHED 2026-12-20T01:49:32Z; tag `uiux30` = `1a357c1`; build commit `b095fc1`; hashes unchanged; **device validation ALL PASS — Task-97**). uiux29 remains previous published (Task-92 PASS-with-caveat history; fixed updater validated end-to-end in uiux30).

Audit record: [AUDIT-7.md](../AUDIT-7.md) — U1–U7 findings and suggested order. Audit evidence (captured at audit time; U1/U6 show the pre-fix behaviour): [audit7-ui-evidence.png](../audit7-ui-evidence.png), [audit7-evidence/sheet-goodbye.png](../audit7-evidence/sheet-goodbye.png), [audit7-evidence/sheet-about-quit.png](../audit7-evidence/sheet-about-quit.png), [audit7-evidence/badges.png](../audit7-evidence/badges.png). Release record: [uiux31-release.md](uiux31-release.md); updater details: [selfupdate.md](selfupdate.md); notes style: [release-notes-style.md](release-notes-style.md).

**Tests:** **664 tests, OK (22 skipped on Windows)**; SPDX check OK — **all 108 covered files** carry SPDX-License-Identifier; 21 application source modules; `src/tv.lua` 2,400 lines; glyphs unchanged 974/974/6588. New AUDIT-7 suites: `tests/test_audit7_ui.py` (7), `tests/test_audit7_updates.py` (14), `tests/test_audit7_packaging.py` (9) = 30 tests; existing updater/release/UI tests were updated for the new staged/ready and slot-notes behaviour. **No uiux31 hashes, zips, release notes build, tag, CI run or device PASS is claimed.**

**Final artifacts (release prepared — awaiting publication; hash-verified locally):** final build commit **`456f066`**. Full **236 payload files, 27,477,137 B, sha256 `aab2fba813faef574258097ddfb61d717bcdd097989a11b21b307f2626e77aff`**; lean **66 payload files, 3,626,857 B, sha256 `e48bb297e1c003f4d274e49cbc75f5077cc2e23a3e60a82750d288ffeb950aec`**; `tern-update.json` **940 B, sha256 `0b449a06ae2b81e5539faf7e9c93f176f0774fba1df80df5e47a3ab6b404ce6c`** (`published=2026-12-20T02:22:05Z` build time); `SHA256SUMS` **4,780 B, sha256 `2af4781b098fb7b9df6720de23d8fe008f9648e9cb568b909d286db8dc982610`** (49 lines; **14 `tern-update.json` lines ending `0b449a06`**); sidecars 104 B each — full sidecar sha256 `84207f8629e54580a2afaff993cc7e0140d03a6152471650d90dd0c54fb5bccb`, lean sidecar sha256 `9f06f77dc7d202ee1c98aa2f076837937efa3e39948bca1e6023631da5ad150b`. `--verify` OK (236 full / 66 lean payload files); `--verify-update-json` OK; VERSION `commit=456f066`; manifest created `2026-12-20T02:21:58Z`; **0 `docs/` entries**; README 4,772 B / INSTALL 56 lines ship at zip root; full zip 238 / lean zip 68 entries. Release set **9 assets = 7 uploaded + 2 auto** (update last); reused old-name source archive (uiux16 bytes, 281,842,225 B / `0fee7eee…30a3d2`); hardware bundle unchanged `e02791f8e6bf`. **No uiux31 tag/release/published URL/CI/device claim.**

## Summary

| ID | Severity | Finding | Fix | Tests | Status |
|---|---|---|---|---|---|
| U1 | Low | DOS 386 goodbye wipe was invisible (bg on blue) | Draw the DOS list first, then wipe top-down with black for t < 250 ms | `test_audit7_ui.py` 3 | Fixed; device pending |
| U2 | Low | Staged bundle could swap in without its app | `.staged` → `.ready` only after stage-app commits; stub swaps only `.ready`; interrupted `.staged` ignored/replaced | `test_audit7_updates.py` 1 static + `test_selfupdate_release.py` | Fixed; device pending |
| U3 | Low | uiux29 notes left uiux28 users guessing; developer wording | Notes style rule + user-facing uiux31 notes (old-updater reassurance) | `docs/release-notes-style.md`; uiux31 `notes_zh` | Fixed (docs); device pending |
| U4 | Low | README/INSTALL were release logs; docs shipped in every zip | Short README/INSTALL; docs/ never shipped; README only if ≤16,384 B; INSTALL ≤60 lines enforced | `test_audit7_packaging.py` 9 (+2 build/release tests) | Fixed; zip sizes pending |
| U5 | Low | Deleting old bundle / listing leftovers blocked the UI | Async `rm -rf -- gate3a-mpv.old` + async `ls -1` cleanup with logs; failure-path cleanup stays sync | `test_audit7_updates.py` 4 U5 + static; `test_audit6_updater.py` updated | Fixed; device pending |
| U6 | Polish | About overview footer differed by theme | Retro footer now same set/order as modern, Y only with notes, B last; fits 512 px | `test_audit7_ui.py` 4; `test_section5_features.py` updated | Fixed; device pending |
| U7 | Polish | Current build's What's New disappeared after a newer check | stage-app copies notes to `app/<slot>/WHATS_NEW.json`; `whats_new()` reads it first, falls back to `update.json` | `test_audit7_updates.py` 7 U7 + static; `test_selfupdate_lua.py` updated | Fixed; device pending |

## Dispositions

### U1 · DOS 386 goodbye wipe is visible — fixed

- **Was:** for t < 250 ms the DOS goodbye filled a fresh blue canvas with `'bg'` (also blue), so 退出 showed plain blue then cut to the terminal.
- **Now:** `src/bootseq.lua` draws the DOS list frame first — header/mascot/tabs, both panes, 15 channel rows with the selected first row, side panel, footer — then fills a top-down black rectangle for t < 250 ms (`fill_hex(..., '000000')`); at t ≥ 250 the terminal lines follow. It visibly closes the list instead of flashing blue.
- **Tests (`tests/test_audit7_ui.py`, 7 total):** top-down black wipe over the list and terminal from 250 ms; bitmap text list during wipe; real quit-flow raw frame; plus the U6 footer tests. **Device check pending** (AUDIT-7 §6.2).

### U2 · A staged bundle cannot swap in without its app — fixed

- **Was:** `stage-bundle` wrote `.ready`, so the stub could swap the new bundle on the next launch while `stage-app` was still unpacking/committing the app slots.
- **Now:** `deploy/selfupdate.sh` `stage-bundle` writes **`gate3a-mpv.new/.staged`**; the stub swaps only **`.ready`**. `stage-app` promotes `.staged` → `.ready` **after** its slot commit rename, then copies the notes (U7). `FAIL_CLEAN_BUNDLE` treats `.staged` as a bundle in progress too. An interrupted `.staged` tree is ignored by the stub and removed/replaced by the next `stage-bundle`.
- **Tests:** `test_audit7_updates.py` static contract; `tests/test_selfupdate_release.py` — stub ignores `.staged`, stub swaps `.ready` and keeps old; stage-bundle writes `.staged` not `.ready`; stage-app promotes after commit; next stage-bundle replaces an interrupted `.new` tree; plus existing stage/failure coverage. **Device check pending** (AUDIT-7 §6.3).

### U3 · Update notes are written for users — fixed

- **Rule:** [docs/release-notes-style.md](release-notes-style.md) — at most 3 lines, ~≤30 Chinese chars each, say what the user notices or does, no internals/hashes/CI/release IDs, and include an old-updater warning when relevant (uiux28 → uiux29 false `更新未完成` example). Linked from [release/README.md](../release/README.md).
- **uiux31 `notes_zh` (3 lines, used in the available dialog, What's New, About Y and release notes):**

  1. `退出动画更顺，关于页提示更统一。`
  2. `更新中途退出更安全，更新后操作更跟手。`
  3. `更新内容可随时回看；若仍提示更新未完成，重启即可。`

- The third line keeps the plain-language old-updater reassurance while the fixed updater remains validated end-to-end (uiux29 → uiux30, Task-97). **No code change for U3.**

### U4 · README and INSTALL are a short front page; docs are repo-only — fixed

- **README.md:** 56 lines / 4,772 B (was 640 lines / ~274 KB): what Tern TV is, the `audit6-evidence/sheet-boot-about.png` screenshot, quick install, updating, licence, links to CHANGELOG/docs; no release/CI/hash logs. Current-release pointer only — release logs stay in CHANGELOG/docs.
- **deploy/INSTALL.txt:** 56 lines / 3,476 B (was 523 lines): install, full vs lean, update, rollback, where settings live; no per-release publication records. Cap-safe and shipped in the zip.
- **Archive:** old README → [docs/releases/README-history.md](releases/README-history.md); old INSTALL → [docs/releases/install-history.txt](releases/install-history.txt); index: [docs/releases/README.md](releases/README.md). History is preserved, not deleted. Current release pointer is kept at the top of CHANGELOG and docs/releases index.
- **Build rule (`tools/build_release.py`); tests handle it:** `docs/` is never shipped; `README.md` ships only if ≤ `README_MAX_BYTES` 16,384 (otherwise omitted with a build note); `INSTALL.txt` remains at the zip root and must be ≤ `INSTALL_MAX_LINES` 60. `--verify` rejects any `docs/` entry and oversized README/INSTALL. New tests: `tests/test_audit7_packaging.py` 9; `tests/test_audit5_release.py` +1; `tests/test_selfupdate_release.py` +1; `test_audit7_packaging.TestAudit7U4RealTree` checks the real tree.
- **Final sizes:** uiux31 full **236 payload / 27,477,137 B**, lean **66 payload / 3,626,857 B**, with **0 `docs/` entries** and README 4,772 B + INSTALL 56 lines shipped. The uiux31 zips are smaller than uiux30 (which shipped docs; lean 130 / 4,020,021 B), confirming U4's payload reduction. Old `release/` uiux30 artifacts remain unchanged.

### U5 · Old-bundle cleanup no longer blocks the first screen — fixed

- **Was:** `on_started()` ran `os.execute("rm -rf …gate3a-mpv.old")` and legacy cleanup used `io.popen("ls -1 …")`, blocking the Lua/UI thread while a large bundle was deleted.
- **Now:** `src/selfupdate.lua` starts **`Util.run_subprocess_async({ "rm", "-rf", "--", gate3a-mpv.old }, …)`** and async **`ls -1`** for legacy leftovers; callbacks log `old bundle cleanup OK` / failure detail and `cleaned legacy update leftovers: N`. Only runs after a matching trial start (T4 conditions unchanged); failure-path cleanup in `cleanup_staged_bundle()` stays synchronous so errors are reported before returning. No `io.popen`/`os.execute` in this boot path.
- **Tests:** `tests/test_audit7_updates.py` static + 4 async cleanup tests (rm success/failure, ls cleanup/failure); `tests/test_audit6_updater.py` updated to assert async argv and no blocking calls. **Device check pending** (AUDIT-7 §6.4).

### U6 · About overview footer is consistent across themes — fixed

- **Modern (unchanged):** `A 检查新版本  X 重播开机动画  [Y 查看更新内容 when notes]  L1/R1 切换  B 返回`.
- **Retro (`src/retroview.lua`):** same set/order; `Y 查看更新内容` appears only when `SelfUpdate.whats_new()` has notes; B is last; five hints fit the 488 px shell content width (512 px canvas).
- **Tests:** `tests/test_audit7_ui.py` — modern footer, retro parity (B last/fits), retro Y opens What's New and returns, no-notes footer in both styles; `tests/test_section5_features.py` updated. **Device check pending.**

### U7 · Current build's What's New survives a newer check — fixed

- **Was:** `whats_new()` read only `.selfupdate/update.json`; the next check that found a newer build overwrote it, so About → `查看更新内容：Y` lost the running build's notes.
- **Now:** `stage-app` copies `.selfupdate/update.json` to **`app/<slot>/WHATS_NEW.json`** after its commit point (U7), and `whats_new()` reads **`Config.APP_DIR/WHATS_NEW.json` first**, validates `build` + non-empty `notes_zh`, then falls back to `.selfupdate/update.json` for older-updater transitions. A newer check overwriting `update.json` no longer erases the running build's notes; What's New dialog, About Y and the one-time marker keep using the same first ≤3 lines.
- **Tests:** `tests/test_audit7_updates.py` 7 U7 tests (slot wins over newer update.json; fallback; wrong build; empty notes; configured app dir; on_started preference; old-updater transition); `tests/test_selfupdate_lua.py` updated; `tests/test_selfupdate_release.py` stage-app copy test. **Device check pending.**

## Device checks — pending (no uiux31 device PASS claimed)

From [AUDIT-7.md](../AUDIT-7.md) §6:

1. **Physical volume buttons during playback:** one press changes volume by exactly 5 %, no second change from the firmware; mute chord checked too.
2. **U1 DOS 386 goodbye:** list visibly wipes to black before the terminal lines.
3. **U2:** start a bundle update and quit during `正在校验和安装…`; next launch must still run the old app **and** old bundle; repeat to let stage-app commit and confirm the new bundle + app start.
4. **U5:** after a bundle update, the first screen responds to keys at once; cleanup logs show async OK.
5. **From the V6 list, still open:** `radio-stations.m3u` playback — deferred, file untracked; no radio source is added.

Also planned for uiux31 device validation: real **uiux30 → uiux31** update via the fixed updater (`notes_zh` 3 lines; What's New dialog/About Y; U7 after a newer check; U6 footer on retro/modern; U1 goodbye on dos386; U4 zip no docs/short README/INSTALL; U5 first-screen responsiveness), boot/migration spot and state restore. Planned evidence path `verification/uiux31-update-20261220/` (or later dated dir; git-ignored). **Plan only — no uiux31 device result is claimed.**

## Deferred / not implemented

- **Radio / Beyond IPTV:** deferred; no radio source; `radio-stations.m3u` stays untracked/not committed.
- **Issue QR:** optional, not implemented (existing About repo QR remains `https://github.com/liu-yihong/Tern-TV`).
- No new hardware bundle, third-party component, runtime licence text or source archive in uiux31.
- AUDIT-6 §5.2/§5.4 remain not requested/not implemented; §6 radio deferred. No UIUX changes beyond U1/U6 + the U2/U5/U7 updater/notes work and U4/U3 docs/build rule.
- uiux31 final hashes/artifacts are built and verified locally; release notes/body are prepared. **Tag, release publication, CI run and device evidence remain pending (no uiux31 claim).**

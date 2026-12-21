# Tern TV 26.12.21b

_Flight 2026-12-21b — AUDIT-11: atomic cut/pre-tag workflow, retro radio info-card bounds, radio listen-only START (full + lean)._

**Status: cut and built — pre-publication; not yet tagged or published.** No `v26.12.21b` tag, GitHub release, live asset URLs, release CI run or device/UX validation is claimed yet. `published=2026-12-21T03:07:23Z` in `tern-update.json` is the cut/build time, not a GitHub publication claim. **26.12.21 remains the previous published flight** (release 490611535; PUBLISHED 2026-12-21T02:14:18Z; tag/main `v26.12.21` = `7e08ac4`; build `eed65a7`; CI 50712683979/50712680084; 7 uploaded assets; anonymous verification PASSED; Task-170 PASS with limits — actual slots app/a 26.12.21 + app/b 26.12.20c). 26.12.20c previous (Task-163 PASS); 26.12.20b (Task-156 PASS); 26.12.20 (Task-142 PASS); uiux36 (Task-136 PASS).

**Identity:** version = label **`26.12.21b`** (second flight of 2026-12-21); `Config.APP_VERSION = APP_BUILD = "26.12.21b"`, `Config.APP_SEQ = 26122102`; **build id `tern-tv-26.12.21b`**; **code/build commit `7fb42e5`**; **cut auto-commit `a53dd31`**; `release/cuts.txt` = `[26.12.20, 26.12.20b, 26.12.20c, 26.12.21, 26.12.21b]`; bundle `e02791f8e6bf`; `min_seq` **18**; manifest `created_utc=2026-12-21T03:07:16Z`. Target tag **`v26.12.21b`**; title **`Tern TV 26.12.21b`**; target URLs `https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.21b/tern-tv-26.12.21b-{full,lean}.zip`, `…/v26.12.21b/tern-update.json`.

## Update notes (exact `notes_zh`, 3 lines)

1. `电台信息卡在像素主题下加高，静音提示不再贴住边框。`
2. `只听模式下的电台，按 START 也会回到上一台。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

Third is the scoped old-updater warning (uiux28-and-older); min_seq 18 still lets them update. See [release-notes-style.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/release-notes-style.md).

## What changed in 26.12.21b — AUDIT-11

- **Y1 FIXED — atomic cut/pre-tag workflow (new next-release flow):** **code commit → `build_release.py --cut` auto-commit → docs commit → `build_release.py --pre-tag [REF]` → tag/push.** `--cut` now refuses a non-clean worktree **before any writes**; after the build it auto-commits cut-owned files (`src/config.lua`, `release/cuts.txt`, `release/tern-update.json`, new `release/*.sha256` sidecars; zips ignored) as **`cut: <ver> (tern-tv-<ver>)`** (here **`a53dd31`**) and verifies `git status --porcelain -- src/config.lua release/` is empty, else **`commit the cut first`**. Guard/auto-commit skipped under `tests/.tmp`. `--pre-tag` validates target commit config/cuts/update-json agreement + seq + tag safety — run after docs commit, before tag/push. **Docs commits do not edit `src/config.lua`.** CI now `set -o pipefail; run_tests.py 2>&1 | tee test.log`, on failure appends `FAIL:`/`ERROR:` + `Ran`/`FAILED` to permanent `$GITHUB_STEP_SUMMARY`; no temp diagnostic commits. **Six historical `temp:` commits from 26.12.21 debugging remain in main history — no rewrite, documented.** [docs/audit11-remediation.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/audit11-remediation.md) §Y1.
- **Y2 FIXED — retro radio info card bounds:** both renderers grown **10 px** and moved up **10 px** — `y=(sleep and 470 or 508)`, `h=(sleep and 224 or 186)`, bottom **694**; retro 4th row ends **689** (5 px gap no sleep), sleep row ends **682** (12 px gap), hint panel top 710/704; modern fits; **TV untouched**. `L2+R2 同按 静音` no longer sits on the bottom border.
- **Y3 FIXED — radio listen-only START:** removed the radio+listen_only START no-op guard; **radio listen-only pending/peek START now immediately 上一台** (`play_previous`); dark first key only wakes; `radioDark` pending/dark unchanged; **TV unchanged**; normal double-tap unaffected.
- **Tests / counts:** full suite **922 OK / 30 skipped** — previous 890 + new `test_audit11_regressions.py` 9 + independent `test_audit11_acceptance.py` 6 + `test_audit11_tooling.py` 16; audit9/10/radio tests retained. **SPDX local 125** (tool OK; tracked clean **103 after commit**); 22 modules; tv 2,400; **glyphs 979/979/6584**; no new third-party/licence/bundle/source archive.
- **Disposition / evidence:** [docs/audit11-remediation.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/audit11-remediation.md) · [reports/AUDIT-11.md](https://github.com/liu-yihong/Tern-TV/blob/main/reports/AUDIT-11.md) · [UI evidence](https://github.com/liu-yihong/Tern-TV/blob/main/reports/audit11-ui-evidence.png) + [audit11-evidence/](https://github.com/liu-yihong/Tern-TV/blob/main/reports/audit11-evidence/) · [radio-mode](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-mode.md) · [radio-acceptance](https://github.com/liu-yihong/Tern-TV/blob/main/docs/radio-acceptance.md).

## Final artifacts (pre-publication; verified locally)

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-26.12.21b-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.21b/tern-tv-26.12.21b-full.zip) | full build, **237 payload / 239 entries** | **27,502,407 B** | `9ef4315932f67be424c0da056beefe2f7860f93cc1db4a7e2d6191dbe27312cd` |
| [`tern-tv-26.12.21b-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.21b/tern-tv-26.12.21b-lean.zip) | lean build, **67 payload / 69 entries** | **3,652,140 B** | `71feb3b77fd0dfdf9cf2c050c2a29bade09747c921f275bae84ff979c2dfb7f3` |
| [`tern-update.json`](https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.21b/tern-update.json) | update metadata | **962 B** | `0983063e5adc4f650bb1ecb0a18b0b8985a8f4068381ffbfa8a4fd6652c99380` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused source archive (unchanged) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Zips `--verify` OK (**237 full / 67 lean payload**; 239/69 entries; 0 `docs/`); VERSION `build=tern-tv-26.12.21b`, `seq=26122102`, `version=26.12.21b`, `label=26.12.21b`, `commit=7fb42e5`; manifest `created_utc=2026-12-21T03:07:16Z`; README 5,018 B / 57 lines; INSTALL 3,476 B / 56 lines. `--verify-update-json` OK; seq 26122102, version/label 26.12.21b, min_seq 18, bundle `e02791f8e6bf`, `published=2026-12-21T03:07:23Z`, exact notes. Sidecars **93 B**: full `8c3bf9c0788943071d45ca5721c8321d82f36dd4799d8022e0e703d7ba0df346`; lean `f3c8ff77b351d72a0bff7aebcea499f37f036130d8b1a0920006787c51687637`.
- **`SHA256SUMS` now 7,576 B, sha256 `b8c8dd8da69a25383134cb4b2b40ff7c08f6f10e1375ffcc9cfb7bd345880e7c`**: **79 lines** (76 before + 3 appended); **24 `tern-update.json` lines ending `0983063e`**; old lines kept. **Target release set: 7 uploaded assets** — full, full sidecar, lean, lean sidecar, `SHA256SUMS`, source archive, `tern-update.json` uploaded last; **no auto source archives**. Target tag `v26.12.21b` **not created yet**.

## Verification (pre-publication)

- **Tests:** full pre-cut suite **922 OK / 30 skipped**; **SPDX local 125**; glyphs 979/979/6584; 22 modules; tv 2,400. Zips/update JSON verify OK; **no `v26.12.21b` tag/GitHub/live URL/CI/device claim yet**; no pre-cut CI run claimed for this flight. 26.12.21 previous-published facts unchanged (490611535; `7e08ac4`; `eed65a7`; CI 50712683979/50712680084; 7 assets; anonymous verification PASSED; Task-170 PASS with limits). **26.12.21b device validation pending (Task-177) — no 26.12.21b PASS claim.**

## Publication checklist (pending) — use the new atomic flow

1. Code/tooling commit `7fb42e5`; `--cut` auto-commit `a53dd31` already includes `src/config.lua`, cuts, update JSON and sidecars. **Do not edit `src/config.lua` in the docs commit.** Commit these docs/release files; run **`build_release.py --pre-tag 7fb42e5`** (or the intended target) and confirm it passes before tagging.
2. Tag **`v26.12.21b`**, create release **`Tern TV 26.12.21b`**, upload **7 assets** (full, sidecars, lean, `SHA256SUMS`, source, `tern-update.json` last); verify anonymous `/download/v26.12.21b/…` + SHA-256 + `SHA256SUMS` 200 + source HEAD + GitHub digests + update JSON seq 26122102; record CI at the tag commit.
3. Only after live verification flip docs to PUBLISHED with actual live asset count (target **7 uploaded; no auto source archives**). **Device validation remains pending (Task-177).**

## Device validation — pending (Task-177; no 26.12.21b PASS claimed)

1. **Update:** 26.12.21 app/a → 26.12.21b; What's New 3 notes (no transition line); About `Tern TV 26.12.21b · 完整版` + `发布于 2026-12-21 · 当天第 2 版`; update.json 962 B/VERSION; rollback `回退到 26.12.21？`; state restore.
2. **Y2:** retro radio info card (DOS386/mono + modern): 4th row `L2+R2 同按 静音` clear of bottom border/no overlap; sleep row below; TV card unchanged.
3. **Y3:** radio listen-only: START pending/peek → 上一台 immediately; START dark → wake only; double-tap screen-off unaffected; TV listen-only unchanged; normal double-tap unaffected.
4. **Carried-over:** terminal fail_list, real Wi-Fi radio-off (open), five-theme; no 2h soak; state restore.

## Limits / history

**Six historical `temp:` commits from 26.12.21 debugging remain in main history (no rewrite).** Build failure leaves cut-owned files uncommitted; `--pre-tag` validates but does not tag/push. Device validation pending Task-177; no 2h soak; real Wi-Fi radio-off open; naming-rule hint/audio-only detection deferred; X2 real composed Ogg `Artist - Title` positive still not obtained on device; X3 FLAC absent-not-stale/no guard unchanged. No new third-party component, licence text, hardware bundle or source archive. Update JSON not signed; no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` informational. Hardware decode opt-in/default OFF. Radio mode filename-convention only. Docs/fixtures repo-only; README/INSTALL short shipped pages. **26.12.21 is the previous published flight** (release 490611535; 2026-12-21T02:14:18Z; tag/main `v26.12.21` = `7e08ac4`; build `eed65a7`; CI 50712683979/50712680084; 7 uploaded assets; anonymous verification PASSED; Task-170 PASS with limits — actual slots app/a 26.12.21 + app/b 26.12.20c). **26.12.21b is cut/built pre-publication — tag/release/live URLs/CI/device checks pending; no 26.12.21b PASS.**

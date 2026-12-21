# AUDIT-11 remediation — 26.12.21b: atomic cut/pre-tag workflow, retro info-card bounds, radio listen-only START

**Status: implemented in flight `26.12.21b` — **PUBLISHED 2026-12-21T03:25:58Z** (release **490660263**; tag/main `v26.12.21b` = `1ffae78`; build `7fb42e5`; cut auto-commit `a53dd31`; docs 8497ba6; test update 8785a8a; tooling fix 1ffae78; CI green at 1ffae78: tag 50720921235, main 50720917455; 7 uploaded assets; anonymous verification PASSED). CI failure history: 8497ba6 stale version tests fixed 8785a8a; 8785a8a tooling dirty-tree test hardcoded 26.12.21 fixed 1ffae78; tag moved prepublication; no temp debug commits; annotations/tail e7c3e2b surfaced. Device validation Task-177 is PASS with limits (Task-177, 2026-12-21) — update PASS (actual slots app/b 26.12.21b + app/a 26.12.21); Y2 8-run theme/sleep card bounds PASS; Y3 radio listen-only pending/peek START previous PASS (dark wakes only; TV unchanged); normal X1 regression PASS; limits: uinput keyseq not physical gamepad, screenshot-thresholded Y2 gaps, sleep=1 synthetic, X2/X3 not re-run, real Wi-Fi radio-off open, no 2h soak. Previous published 26.12.21 (490611535; 7e08ac4; Task-170 PASS with limits).**

## Disposition

| Finding | Disposition in 26.12.21b |
|---|---|
| **Y1** release cut left `src/config.lua` uncommitted → red CI, six temp commits, tag moved | **FIXED — atomic cut/pre-tag tooling:** `build_release --cut` refuses a dirty worktree, builds, auto-commits cut-owned files, verifies clean; new `--pre-tag [REF]` validates target before tag/push; CI `pipefail`/tee + permanent failure summary (no diagnostic commits). Historical six temp commits remain (no rewrite). |
| **Y2** retro 4th info-card row overflows card / sits on border | **FIXED — geometry:** radio info card both renderers grown 10 px and moved up 10 px; check values: y=508/470, h=186/224, bottom 694, retro 4th row ends 689 (5 px gap no sleep), sleep row ends 682 (12 px gap), hint panel top 710/704; modern fits; TV untouched. |
| **Y3** radio + listen-only START did nothing; TV listen-only START jumps previous | **FIXED:** removed the radio+listen_only START no-op guard; radio listen-only pending/peek START now immediately `play_previous` (dark first key only wakes); radioDark pending/dark unchanged; TV unchanged; normal double-tap unaffected. |

## Y1 — atomic cut/pre-tag workflow — FIXED

**Why (AUDIT-11):** 26.12.21 cut left `src/config.lua` uncommitted → CI at `cc86333` failed; six `temp:` commits were used to debug; `7e08ac4` included the config and restored the workflow; tag `v26.12.21` was moved from `cc86333` to `7e08ac4` before publication. No user was affected, but fragile. **Six historical `temp:` commits from that debugging remain in main history — no rewrite, documented.**

**New next-release workflow (code commit → `--cut` auto-commit → docs → `--pre-tag` → tag/push):**

1. Commit the code/tests for the release (normal code commit — e.g. `7fb42e5`).
2. Run **`build_release.py --cut`** from a **clean worktree**. It now **refuses a non-clean git worktree before any writes**; after the build it **auto-commits the cut-owned files** — `src/config.lua`, `release/cuts.txt`, `release/tern-update.json`, new `release/*.sha256` sidecars (zips are gitignored) — as **`cut: <ver> (tern-tv-<ver>)`** (here **`a53dd31`**), then verifies `git status --porcelain -- src/config.lua release/` is empty; if not, it errors **`commit the cut first`**. The guard/auto-commit are skipped in temp copies under `tests/.tmp`.
3. Commit docs/release notes/body/SHA256SUMS (docs commit) — **do NOT edit `src/config.lua` in the docs commit** (the cut commit owns it).
4. Run **`build_release.py --pre-tag [REF]`** before tagging: it validates the target commit's `src/config.lua`, `release/cuts.txt`, `release/tern-update.json` agreement, `seq`, and tag safety (target commit is the cut/expected commit; no unsafe tag reuse/move).
5. Tag and push only after `--pre-tag` passes; publish. If a future cut fails during build, the cut-owned files remain uncommitted — fix and commit, or clean up; never use temp diagnostic commits.

**CI workflow:** now `set -o pipefail; run_tests.py 2>&1 | tee test.log`; on failure it appends the `FAIL:`/`ERROR:` lines + `Ran`/`FAILED` lines to the permanent `$GITHUB_STEP_SUMMARY` — no more temp diagnostic commits. The workflow file is restored to its original content (only the failure-summary/pipefail behavior is the tooling change described here; see commit `7fb42e5`).

**Tests:** `test_audit11_tooling.py` **16** (dirty-worktree refusal before writes, auto-commit files + message + clean check, `commit the cut first`, temp-copy skip, `--pre-tag` agreement/seq/tag-safety, CI workflow/summary). **Evidence:** [reports/AUDIT-11.md](../reports/AUDIT-11.md) §Y1; history `a53dd31` (cut auto-commit) and `7fb42e5` (code/tooling). **Limits:** six historical temp commits stay (no history rewrite); a build failure leaves cut-owned files uncommitted; `--pre-tag` validates but does not push/tag automatically; temp-copy tests skip the real guard.

## Y2 — retro radio info card geometry — FIXED

- **Change (`src/overlays.lua`):** radio info card in both renderers grown **10 px** and moved up **10 px**: `y = (sleep and 470 or 508)`, `h = (sleep and 224 or 186)`, **bottom 694**. Retro 4th row ends **689** (5 px gap no sleep); sleep row ends **682** (12 px gap); hint panel top **710/704**. Modern fits; **TV card untouched**.
- **Tests:** `test_audit11_regressions.py` 9 + independent `test_audit11_acceptance.py` 6 include retro/modern card bounds, 4th row no longer on border, sleep row gap, TV unchanged. **Evidence:** [reports/audit11-ui-evidence.png](../reports/audit11-ui-evidence.png) + [reports/audit11-evidence/](../reports/audit11-evidence/); [docs/radio-mode.md](radio-mode.md) §info card; [docs/radio-acceptance.md](radio-acceptance.md).

## Y3 — radio listen-only START — FIXED

- **Change (`src/power.lua`, `src/tv.lua`):** removed the radio+`listen_only` START no-op guard. In **radio listen-only**, START while **pending/peek** now immediately calls `play_previous` (like TV listen-only); the **dark first key only wakes** (no previous); `radioDark` pending/dark unchanged; TV unchanged; normal radio double-tap unaffected. Paused radio single=previous/double=screen-off remains.
- **Tests:** Y3 cases in `test_audit11_regressions.py` / `test_audit11_acceptance.py`; `test_audit10_regressions.py` 27; `test_audit9_acceptance.py` 24; `test_audit9_regressions.py` 26; `test_radio_mode_ui.py` 21; `test_radio_wording.py` 27. **Evidence:** [reports/AUDIT-11.md](../reports/AUDIT-11.md) §Y3.

## Tests / counts (26.12.21b)

- **Full suite: 922 OK / 30 skipped** — previous 890 + new `test_audit11_regressions.py` 9 + independent `test_audit11_acceptance.py` 6 + `test_audit11_tooling.py` 16; existing audit9/10/radio tests retained.
- **SPDX local 125** covered files (tool OK; tracked clean **103 after commit**; includes 22 untracked `github-build/` scripts); **22 application modules**; `src/tv.lua` **2,400 lines**; **glyphs 979/979/6584** (unchanged this flight); no new third-party component, licence text, hardware bundle or source archive.

## Device validation — PASS with limits (Task-177, 2026-12-21) — update PASS (actual slots app/b 26.12.21b + app/a 26.12.21); Y2 8-run card bounds PASS; Y3 radio listen-only pending/peek START previous PASS (dark wakes only; TV unchanged); normal X1 regression PASS; limits: uinput not physical gamepad, screenshot-thresholded gaps, sleep=1 synthetic, X2/X3 not re-run, real Wi-Fi radio-off open, no 2h soak

**Evidence [reports/audit11-device-validation-26.12.21b.md](../reports/audit11-device-validation-26.12.21b.md) + [audit11-device-evidence-26.12.21b/](../reports/audit11-device-evidence-26.12.21b/).** Update: actual user state (`7536f79d…5032a`, vol100, watch566, recents `5c362e7b…7536`, resume `ebdbe11f…42ed`; backup `642b18e2…b9c4`); old user app/a interfered → old stubs killed 21:31:41; ignore early `06_whatsnew_26.12.21b_a/b` and first About/rollback shots. Update PASS app/b 26.12.21b seq26122102 commit 7fb42e5 + app/a 26.12.21; About `Tern TV 26.12.21b · 完整版` + `发布于 2026-12-21 · 当天第 2 版`; 3 notes; update/WHATS_NEW 962 B `0983063e…`; rollback `回退到 26.12.21？` cancelled; lua0. **Y2 PASS:** card bottom 692–693 (outer 694), retro no-sleep ink 688 (3 clear rows), DOS sleep 679 (12), mono/amber 681 (10), modern 674/666; hint gap 16/10; 4th row clear all themes; sleep row below. **Y3 PASS:** pending START previous ~0.078 s; dark first START → 61 peek only; peek START previous ~0.079 s, peek continues then dark; TV unchanged; normal X1 single ~0.428 s/double warning +0.733 s play delta0; pending/dark/peek unchanged. **Limits:** uinput not physical gamepad; Y2 gaps thresholded screenshots; sleep=1 synthetic; X2/X3 not re-run; real Wi-Fi off open; no 2h soak. Final restored settings `7536f79d…5032a` (not a6464cd6), vol100, watch566; app/a 26.12.21, app/b 26.12.21b, base18; ES active 204; backup `642b18e2…b9c4`.

## Limits / notes

HISTORICAL six `temp:` commits from 26.12.21 debugging remain in main history (no rewrite). Build failure leaves cut-owned files uncommitted; `--pre-tag` validates but does not tag/push. Device validation PASS with limits (Task-177); no 2h soak; real Wi-Fi radio-off still open; naming-rule hint/audio-only detection deferred; X2 real composed Ogg `Artist - Title` positive still not obtained on device (Task-167/170 limits); X3 FLAC absent-not-stale/no guard unchanged. Prior 26.12.21 PUBLISHED facts unchanged (release 490611535; 02:14:18Z; tag/main `7e08ac4`; build `eed65a7`; CI 50712683979/50712680084; 7 assets; anonymous verification PASSED; Task-170 PASS with limits — actual slots app/a 26.12.21 + app/b 26.12.20c).

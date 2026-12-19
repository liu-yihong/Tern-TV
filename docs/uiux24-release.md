# uiux24 — quit-sound natural-tail fix release record (prepared awaiting publication)

**Status: release prepared — awaiting publication.** Final artifacts are built in `release/` and verified locally. **No uiux24 tag or GitHub release, published URL, CI run or device validation is claimed yet.** uiux23 (published 2026-12-19T17:06:27Z; release 489277089; tag `uiux23` = `8f28200`; build commit `45d7970`) remains the latest published release. **uiux24 device validation — including re-checking the quit-sound natural tail on a build containing `605ff98` — is pending; no uiux24 device PASS is claimed.**

**Build:** `tern-tv-beta-20261226-uiux24` — `Tern TV 2026.12.26 (uiux24)`, `Config.APP_SEQ = 24`, `min_seq` stays 18, version `2026.12.26`, label `uiux24`, bundle `e02791f8e6bf`. **Final build commit:** `3802f6c`; **target tag:** `uiux24` (not created yet). `VERSION` in both zips: `build=tern-tv-beta-20261226-uiux24`, `seq=24`, `version=2026.12.26`, `label=uiux24`, `commit=3802f6c`. Content is **only** the quit-sound natural-tail fix `605ff98` plus version/docs; no other code changes. Hardware bundle and old-name uiux16 source archive are unchanged.

## Final artifacts

| Asset | Payload | Size | SHA-256 |
|---|---|---:|---|
| `tern-tv-beta-20261226-uiux24-full.zip` | 292 payload files | **27,758,484 B** | `7edb03c1e8546c1b9ac36f17b00bdd7cdec979d308162c0faab863f018d797cf` |
| `tern-tv-beta-20261226-uiux24-lean.zip` | 122 payload files | **3,908,064 B** | `41fba23b06939f8dae95ff39b6eab501ba0d89de7c79f2fb105538a2c0ebe7d8` |
| `tern-update.json` | metadata | **867 B** | `9caa27ef08ff935132a02f8aef475a0975255f5fc4d9848a727ef3d4b7dd0585` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips: `--verify` OK (292 full / 122 lean payload files); `tern-update.json`: `--verify-update-json` OK. Full zip 294 / lean zip 124 entries including `manifest.json` + `manifest.sha256`; manifest created `2026-12-19T18:24:17Z`; VERSION commit `3802f6c`.
- `tern-update.json`: schema 1, seq 24, version 2026.12.26, label uiux24, min_seq 18, `published=2026-12-19T18:24:24Z` (build time), `bundle_id=e02791f8e6bf`, tag-pinned uiux24 URLs; `notes_zh` = `修复退出音效在告别动画结束时被提前截断的问题，让尾音自然播放完。` / `升级到 uiux24。`.
- `release/SHA256SUMS` now **2,743 B, sha256 `53666e4114ac85642e74d27848bfca2c1858820e55d71f04fde7b40bb97b6c2c`**: 28 lines; all old lines kept; appends uiux24 full/lean/`tern-update.json`. **`tern-update.json` appears seven times:** uiux18 `1b16e638…`, uiux19 `33b75f5c…`, uiux20 `091dd0c6…`, uiux21 `98519f17…`, uiux22 `3df7e05e…`, uiux23 `51b1eba6…`, **uiux24 `9caa27ef…` current**. Previous attached copies were 997 B (uiux18), 1,288 B (uiux19), 1,579 B (uiux20), 1,870 B (uiux21), 2,161 B (uiux22), 2,452 B (uiux23); old duplicate `tern-update.json` lines mismatch the overwritten local JSON as expected; new uiux24 lines hash-match locally.
- Two zip `.sha256` sidecars are 104 B each: full sidecar sha256 `091eb285eb4bb4dfeae0713175b66e2b81596939f3208f41c1ae26ce4ba20621`; lean sidecar sha256 `bd5f6fa82e20e9cf76a98f56adf463e81de38c86927491b544b2f35b0826a7eb`.
- Release set: **9 assets = 7 uploaded + 2 auto-generated source archives** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 2,743 B, reused old-name source archive, and `tern-update.json` uploaded last while draft. Source archive is the identical uiux16 bytes under its original filename; hardware bundle unchanged (`bundle_id e02791f8e6bf`).

## Fix list

- **Quit-sound natural tail (`605ff98`):** shipped uiux23 quit WAVs are 1.017–1.279 s, but `GOODBYE_MS=1000` aborted the detach=true clip at ~1.0 s (mono lost ≈0.23 s; Task-54 sound check). `finish_goodbye(keep_sound)` now calls `finish_goodbye(true)` at natural timeout, leaving the detached sound alive so its tail plays after main mpv exits; any-key skip and error paths still abort immediately. New assertion in `tests/test_uiux21_boot.py`: natural goodbye end with `boot_sound=both` → `abort_count == 0`. **This is the only code change in uiux24; `605ff98` is not in uiux23 zips.**
- **uiux23 post-release hardening context (unchanged evidence):** Task-54 sound reality PASS with limits (boot/quit/dmix/skip; human ear-loudness/sub-100 ms sync unmeasured); Task-55 rollback rehearsal PASS (auto trial-failure → uiux24 test fixture + manual → uiux18; baseline restored); Task-56 PASS (15-min sleep silent exit; on-device synthesis **7.42–59.02 ms CPU**; early goodbye-key retry 0.28/0.38 s honored, threshold ≈0.21–0.28 s, 0.211 s missed). Task-55's local fixtures were named uiux24/25 (test-only, commit `d47293e`), **not** this release. See [docs/uiux23-hardening.md](uiux23-hardening.md).

## Verification

- **510 tests, OK (13 skipped on Windows)** = same count as uiux23; the only new assertion is the natural-goodbye `abort_count == 0` check; full suite passed. 21 application source modules; `src/tv.lua` **2,400 lines** (cap 2,400); SPDX **96 covered / 74 public** (`tools/add_spdx_headers.py --check` OK); glyph atlases **974/974/6588**; `requirements-dev.txt` `segno==1.6.6` (dev/build only); `tests/run_baseline.py` unchanged (4/56/4).
- **No uiux24 device verification, CI run, publication, anonymous-URL/digest check or GitHub asset-digest check is claimed yet.** In particular the natural quit-sound tail has **not** yet been re-validated on a device build containing `605ff98`; the pre-fix device evidence is Task-54/Task-56. The 65-capture snapshot matrix is not claimed unchanged for uiux24. uiux23's published hashes/artifacts remain unchanged.

## Publication verification (pending)

1. Create tag `uiux24` at the release commit and a **draft** GitHub release; title `Tern TV beta 2026-12-26 — uiux24: quit sound natural tail fix (full + lean)`; paste [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md).
2. Upload the 7 assets: full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` (2,743 B), reused old-name source archive, and **`tern-update.json` last**; GitHub auto-adds 2 source archives = 9 assets.
3. `gh release edit uiux24 --draft=false --latest`; verify anonymous `releases/latest/download/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200 (281,842,225 B), GitHub asset digests and update JSON build/seq/label/bundle match; record CI runs at the release commit.
4. Only after those pass, flip living docs to PUBLISHED with release URL/time/tag/CI facts. No docs-commit CI claim until then.

## Device validation plan (pending; not claimed)

On NGP45HT with state backup + five state-hash restore: (a) uiux23→uiux24 in-app update via About A: available dialog → download 3,908,064 B (sha `41fba23b…e7d8`) → ready → 立即重启 → next slot / seq 24 / commit `3802f6c`; update restart skips splash; expected toast `已更新到 Tern TV 2026.12.26 (uiux24)`; trial/resume consumed; no fallback; list resumes; state restored; About latest in place; (b) **quit-sound natural tail**: with `quit_anim=1` and `boot_sound=both`, confirm the 1.279 s mono quit WAV plays to its natural end after main mpv exits (no abort at `GOODBYE_MS=1000`; monitor ~1.28 s, not ~1.0 s), and any-key skip still aborts immediately; (c) spot regressions: battery `91% · 未充电`, SOURCE `Variant: full`, player/component prefixes, uptime, appearance 11 rows, diagnostics short/not-source, LICENSE wrap, credits scroll, About A latest; ES active, brightness restored. Planned evidence path: `verification/uiux24-update-20261219/` (git-ignored). **Plan only — no uiux24 device PASS is claimed.**

## Limits / history

Update JSON is not signed (HTTPS to GitHub plus sha256 over the same channel); no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only. `published` is informational; `notes_zh` shows at most the first three lines. Hardware decode remains opt-in and default OFF. uiux23 published history, its real uiux22→uiux23 device validation PASS and known hardening checks remain in [docs/uiux23-release.md](uiux23-release.md) and [docs/uiux23-hardening.md](uiux23-hardening.md); `605ff98` is included in uiux24 but not in uiux23. uiux22/21/20/19/18 history and hashes remain in their release notes and `release/SHA256SUMS`. Design guide: [LAUNCH-ABOUT-MUTE.md](../LAUNCH-ABOUT-MUTE.md); release notes: [release/tern-tv-beta-20261226-uiux24.release-notes.md](../release/tern-tv-beta-20261226-uiux24.release-notes.md); prepared state: [release/README.md](../release/README.md) and [README.md](../README.md).

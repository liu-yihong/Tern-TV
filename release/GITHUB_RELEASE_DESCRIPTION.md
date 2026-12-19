<!--
Paste-ready GitHub Release body for tag uiux16
(https://github.com/liu-yihong/Tern-TV/releases/tag/uiux16), prepared 2026-12-19
after the release was published. Paste over the existing release body in
GitHub's "Edit release" form. It replaces the outdated pending-action lines
in the earlier body. The 6 uploaded release assets and the 2 auto-generated
source archives are unchanged; only this repository-side description text is
updated.
-->

# Tern TV beta 2026-12-18 — uiux16: AUDIT-5 remediation (full + lean)

**Build:** `uiux16` (Tern TV 2026.12.18 (uiux16)), supersedes uiux15.

**Release status (2026-12-19):** published, not a draft or prerelease, at tag [`uiux16`](https://github.com/liu-yihong/Tern-TV/releases/tag/uiux16). The release has 8 assets: 6 uploaded — the full zip, lean zip, source archive, `SHA256SUMS` and the two zip `.sha256` sidecars — plus GitHub's 2 auto-generated source archives. Anonymous `releases/latest/download/…` links resolve. The release assets are unchanged: documentation edits committed after the release are repository-only and do not alter these files or hashes.

## Downloads

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-beta-20261218-uiux16-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux16/tern-tv-beta-20261218-uiux16-full.zip) | full build, 264 payload files, with hardware-decode bundle + runtime licence texts | 27,587,983 B | `e47071132c7df6a9990e3bf05fef8c609e7809c472cbc9871d671b28075bc003` |
| [`tern-tv-beta-20261218-uiux16-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux16/tern-tv-beta-20261218-uiux16-lean.zip) | lean build, 94 payload files, no `gate3a-mpv`; hardware decode shows 不可用 | 3,737,611 B | `02b88edcc2c49c356429bf877db95c7e3115476e99962197030f8ca5dd856ce9` |
| [`tern-tv-beta-20261218-uiux16-source.tar`](https://github.com/liu-yihong/Tern-TV/releases/download/uiux16/tern-tv-beta-20261218-uiux16-source.tar) | companion source archive (upstream archives, patches, build scripts/workflow, Ubuntu sources) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

`SHA256SUMS` and the two zip `.sha256` sidecars are attached as well; the source sha256 is in `SHA256SUMS` and in the repository at [`release/tern-tv-beta-20261218-uiux16-source.tar.sha256`](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20261218-uiux16-source.tar.sha256). The repository copy of these notes is [`release/tern-tv-beta-20261218-uiux16.release-notes.md`](https://github.com/liu-yihong/Tern-TV/blob/main/release/tern-tv-beta-20261218-uiux16.release-notes.md).

**Base:** `tern-tv-beta-20261218-uiux15`; same hardware bundle binaries (LuaJIT 2.1.1795877850) plus the newly collected runtime licence texts. Hardware decode remains opt-in and default OFF. Each zip has its own `.sha256` sidecar; `SHA256SUMS` lists the zips and the source archive.

Full detail: [docs/audit5-remediation.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/audit5-remediation.md).

## What changed vs uiux15

- **S1:** analog sticks i/k/j/m are ignored before the ambient key handler while playing — drift cannot wake listen-only or extend the sleep timer.
- **S2:** link sources are recorded in `$HOME/sources_links.txt`, refreshed by the updater with dynamic totals; re-adding a URL replaces its file (no `_2`); sources screen adds `SELECT 删除` with confirmation, protected built-ins and safe current-source fallback.
- **F1:** hide a wrong line from the line picker (`SELECT 隐藏线路`, confirm/last-line warning); `$HOME/hidden_lines.txt` survives updates (key + query-less URL match); filter before every buildRows; clears the remembered goodline; restore via 设置 → 维护 → 已隐藏线路.
- **F2:** full/lean release variants with variant manifests and checks; launcher always exports `TERN_HWDEC_BUNDLE=1/0`; lean hardware row is `不可用` (no-op + reason), About shows `完整版`/`精简版`; INSTALL explains switching.
- **UX-T/U/V:** actionable update-failure messages; listen-only peek at 30% brightness (204→61) with full restore on stop; centred splash with the footer close below the checklist.
- **S3:** tv.lua writes zero globals (21 removed); local `src/testapi.lua` harness registry; overlays use `Ctx.ModernUI`; tv.lua 3,498 lines, 79 extra local slots.
- **L licence package — complete for this build:** GPL-3.0-or-later LICENSE + SPDX on all project-owned files; GPL-2.0 text in assets; THIRD_PARTY/README/docs rewritten; vendor gptokeyb removed (PortMaster gptokeyb first, optional local, firmware with warning). The 2026-12-18 Ubuntu 22.04-arm workflow generated the runtime texts and the source archive:
  - `gate3a-mpv/licenses/runtime/LIBRARIES.tsv` + 63 `<package>.copyright` files — 78 libraries: 65 packaged across 63 packages, 13 built-from-source, **0 MISSING**; new bundle `gate3a-mpv.tar.gz` sha256 `cf9950a47e9bfd87267dfc911dba5384f267b0513b6319a4111af59c88edf64b` (29,457,533 B, 170 files).
  - source archive above includes pinned upstream tarballs, patches, build scripts/workflow and `ubuntu-sources/` — including the exact gcc-12 `12.3.0-1ubuntu1~22.04.4` sources via the Launchpad fallback.
  - `SOURCE.txt` in both zips points to `https://github.com/liu-yihong/Tern-TV/releases/latest/download/tern-tv-beta-20261218-uiux16-source.tar`, records the archive sha256, and uses `https://github.com/liu-yihong/Tern-TV/issues` as the written-offer contact. The source tar is attached to this release, so the URL resolves.
  - `tools/build_release.py --verify` now requires the runtime LIBRARIES.tsv in full, rejects any MISSING row and requires a copyright for every packaged package.
- **Verification:** 407 tests, OK (6 skipped on Windows; clean-copy 407 OK, 21 skipped without the git-ignored bundle); baseline 4/56/4 unchanged. Device (NGP45HT, amber, guovin_full, hwdec=1): full + lean clean installs; UX-U 0→61→0→204 with marker checks; gptokeyb from PortMaster; lean `TERN_HWDEC_BUNDLE=0` + stock mpv and settings/About screenshots; full splash shot 204; S2 device shell probe 10 OK / 0 fail total=10; state restored. The device pass ran on the uiux16 bundle before the runtime-licence rebuild (`e470…`/`02b8…` were verified by `--verify` and content checks; the app code is unchanged).
- **CI:** GitHub Actions `Tests` is green: `uiux16` branch run [50418494541](https://github.com/liu-yihong/Tern-TV/actions/runs/50418494541) and `main` run [50417101907](https://github.com/liu-yihong/Tern-TV/actions/runs/50417101907), both at `1f989cd` (Python 3.11 and 3.13; test suite and baseline check).
- **Follow-up device verification (2026-12-19, over SSH; final full e470):** S1/F1/S2/UX-T and the L1 mapping/BACK/kill-switch checks passed with raw key injection and a uinput virtual gamepad through PortMaster gptokeyb; the 2-hour hwdec + Wi-Fi-drop soak passed ([record](https://github.com/liu-yihong/Tern-TV/blob/main/docs/audit5-followup-20261219.md)). **User-reported closure (2026-12-18 evening CST):** the real physical-controller confirmation pass completed. Remaining: further tv.lua renderer extraction.

## Install / rollback

Follow `deploy/INSTALL.txt`. Use the full zip to keep hardware decode and the runtime licence texts; use the lean zip (about 3.7 MB) for a smaller install without hardware decode. To switch full → lean remove `ports/tern-tv/gate3a-mpv/` after unzipping the lean zip. `tern-tv-beta-20261217.zip` remains the accepted rollback; uiux15 is superseded.

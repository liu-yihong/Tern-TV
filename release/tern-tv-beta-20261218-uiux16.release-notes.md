# Tern TV beta 2026-12-18 — uiux16: AUDIT-5 remediation (full + lean)

**Build:** `uiux16` (Tern TV 2026.12.18 (uiux16)), supersedes uiux15.
**Full zip (with hardware-decode bundle):** `tern-tv-beta-20261218-uiux16-full.zip` — 200 payload files, 27,398,581 B, sha256 `5bec564185900929adfd1d38d572b9487f579b830ce7a424520c669f88bd7bef`.
**Lean zip (no hardware-decode bundle):** `tern-tv-beta-20261218-uiux16-lean.zip` — 94 payload files, 3,734,248 B, sha256 `607123ac330897957c9f57e15ca5f4cd00f7959ffea62dcd94ccd9bb1098498f`.
**Base:** `tern-tv-beta-20261218-uiux15`; same hardware bundle (LuaJIT 2.1.1795877850). Hardware decode remains opt-in and default OFF. Each zip has its own .sha256 sidecar. `release/SHA256SUMS` lists both plus the accepted 20261217 and 20261215 zips.

Full detail: [docs/audit5-remediation.md](docs/audit5-remediation.md).

## What changed vs uiux15

- **S1:** analog sticks i/k/j/m are ignored before the ambient key handler while playing — drift cannot wake listen-only or extend the sleep timer.
- **S2:** link sources are recorded in `$HOME/sources_links.txt`, refreshed by the updater with dynamic totals; re-adding a URL replaces its file (no `_2`); sources screen adds `SELECT 删除` with confirmation, protected built-ins and safe current-source fallback.
- **F1:** hide a wrong line from the line picker (`SELECT 隐藏线路`, confirm/last-line warning); `$HOME/hidden_lines.txt` survives updates (key + query-less URL match); filter before every buildRows; clears the remembered goodline; restore via 设置 → 维护 → 已隐藏线路.
- **F2:** full/lean release variants with variant manifests and checks; launcher always exports `TERN_HWDEC_BUNDLE=1/0`; lean hardware row is `不可用` (no-op + reason), About shows `完整版`/`精简版`; INSTALL explains switching.
- **UX-T/U/V:** actionable update-failure messages; listen-only peek at 30% brightness (204→61) with full restore on stop; centred splash with the footer close below the checklist.
- **S3:** tv.lua writes zero globals (21 removed); local `src/testapi.lua` harness registry; overlays use `Ctx.ModernUI`; tv.lua 3,498 lines, 79 extra local slots.
- **L:** GPL-3.0-or-later LICENSE + SPDX on all project-owned files; GPL-2.0 text in assets; THIRD_PARTY/README/docs rewritten. Vendor gptokeyb removed: launcher uses PortMaster's gptokeyb first, then optional local, then firmware with a warning. Runtime-licence collector, source-archive helper, workflow wiring and SOURCE.txt template/substitution are in the tree. **The runtime licence texts and source archive are not yet generated for this bundle** — the full zip is not fully covered until the Ubuntu 22.04-arm workflow is rerun and the source archive published; `SOURCE.txt` currently carries the honest "not provided" defaults. The lean zip under option A ships no third-party GPL binaries.
- **Verification:** 407 tests, OK (6 skipped on Windows; clean-copy 407 OK, 21 skipped without the git-ignored bundle); baseline 4/56/4. Device (NGP45HT, amber, guovin_full, hwdec=1): full + lean candidates and final uiux16 zips clean-installed; UX-U 0→61→0→204 with marker checks; lean `TERN_HWDEC_BUNDLE=0`/stock mpv and settings/About screenshots 201/202/205; full splash shot 204; S2 device shell probe 10 OK/0 fail total=10 with 4 malformed link records warned; state restored. Evidence: `verification/uiux16-audit5-20261218/INDEX.md`.
- **Still open:** runtime licence texts + source archive for the full bundle; physical L1 gamepad mapping checks; new 2-hour soak; Linux CI; further tv.lua renderer extraction.

## Install / rollback

Follow `deploy/INSTALL.txt`. Use the full zip to keep hardware decode; use the lean zip (about 3.7 MB) for a smaller install without it. To switch full → lean remove `ports/tern-tv/gate3a-mpv/` after unzipping the lean zip. `tern-tv-beta-20261217.zip` remains the accepted rollback; uiux15 is superseded.

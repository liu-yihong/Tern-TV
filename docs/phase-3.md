# Tern TV — Phase 3: everyday use

**Status (2026-12-15): Phase 3a implemented and installed.**

## Phase 3a — source & volume lifecycle
- START menu: 节目源 · 刷新当前源 · 设置 · 关于 · 退出 (5 items; menu indexes and bitmap modal updated).
- 刷新当前源: reparse current playlist, skip cache, rebuild rows/tabs, keep tab where possible, toast `已刷新节目源（N 个频道）`.
- Saved source: settings.txt `source=`; restored at startup (overrides launcher default), logs `restored saved source`.
- Volume: settings.txt `volume=0..100`; applied at startup; L2/R2 step, clamp, save, persists.
- Playback feedback: `音量 NN%` via ASS OSD overlay for 2.5 s; `线路 i / N` on X line switch (mp.osd_message was invisible over vo=sdl video).
- Evidence: `verification/phase3a-notes.md`, `p3a_source_volume_probe3.txt`, screens `p3a_*.png`.

## Next candidates
- Source add/refresh UI details, repeatable installer, remaining parity polish.

## Phase 3b — resume last played channel
- `resume.txt` saved on file-loaded (exact channel URL); startup `resume_apply()` selects the matching tab/row after source restore; logs `resumed selection…`.
- Selection only, no auto-play. Device test: CCTV-5 row restored after restart (`p3b_resumed.png`, `p3b_resume_probe.txt`). Installed and smoke-tested.
- Note: first attempt hit `clamp_view` nil because function defined later; moved after clamp_view.

## Phase 3c — number/title column alignment
- Modern ASS: number is its own top-right-anchored event at x=84; title fixed at x=96 (or x=34 when numbers off). Bitmap: number right-aligned at x=38; title fixed x=46.
- Fixed 99→100 title shift; verified with synthetic 105-row playlist screenshots `p3c_a100_modern_99/100.png` and `p3c_a100_dos_99/100.png`.
- Details `verification/phase3c-alignment-notes.md`.

## Phase 3d — list row mode
- settings.txt `row_mode=channel|line`; 设置 → 列表模式 (index 5); labels 每频道一行 / 每条线路一行; rebuilds rows (guovin2 301 ↔ 633 rows), keeps tab.
- line mode rows are `CCTV-1 (1/5)` etc; resume matches exact line URL; verified modern + DOS bitmap; installed.
- 设置 now has 7 items (indexes shifted: 清除 6, 恢复默认 7). See `verification/phase3d-rowmode-notes.md`.

## Phase 3e — UI feedback fixes
- Retro bitmap: selective 1px tall-CJK baseline shift (no thin-stroke shift), banner now carries source/counts, tabs breathing room, framed detail pane gains 首选线路/URL/记忆/收藏/hints.
- Modern: duplicate top settings hint removed (items moved up), right detail pane gains same extra information.
- Evidence `verification/phase3e-ui-polish-notes.md` + `p3e_*.png`; installed and smoke-tested.

## Phase 3f — arrow alignment + banner separator
- Modern ASS: arrows styled with Unifont (then Liberation Sans) so ←→ centres on CJK 修改/分组; retro bitmap: per-codepoint arrow vertical nudge.
- Retro top banner: `Tern TV │ 源: guovin2 …` separator (U+2502).
- Evidence `verification/phase3f-arrow-separator-notes.md`, `p3f_*.png`; installed and smoke-tested.


## 26.12.21c note — ALSA Master volume (supersedes earlier mpv-only volume notes)

ALSA Master is now the single volume master; the app mirrors it. In ALSA mode volume keys/L2+R2 write ALSA Master only (5% steps, readback ±1); 0% sets the mpv digital zero floor (mpv0 at Master0; mpv100 any >0); mute is mpv-only; boot/quit clips 60% of master once; sleep fade mpv-only. Full behaviour/limits: [volume-master.md](volume-master.md) · Task-182 evidence: [reports/volume-master-readonly-20261221.md](../reports/volume-master-readonly-20261221.md). Device validation Task-187 is PASS with limits (Task-187, 2026-12-21) — update PASS (app/a 26.12.21c + app/b 26.12.21b); startup ALSA40/saved100→settings40+mpv100; keys 45/40/35/40, clamp100, external20→25, 0% ALSA0+mpv0, UP→5/mpv100; mute chord ALSA unchanged40+mpv mute; boot/quit one --volume=60 at ALSA40/20, zero at ALSA0; sleep fade mpv100→70 with ALSA40 + extend restore; limits: uinput not physical gamepad, ES uinput volume keys did not change ALSA, audibility not ear-tested, sleep synthetic, no 2h soak.

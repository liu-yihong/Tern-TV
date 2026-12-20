# Tern TV 26.12.20b

_Second flight of 2026-12-20 — memory efficiency P0/P1 (full + lean)._

**Status: cut and built — pre-publication; not yet tagged or published.** No `v26.12.20b` tag, GitHub release, live asset URLs, release CI run or device/UX validation is claimed yet. `published=2026-12-20T19:59:15Z` in `tern-update.json` is the cut/build time, not a GitHub publication claim. **26.12.20 remains the previous published flight** (release 489830051; PUBLISHED 2026-12-20T08:20:34Z; tag/main `v26.12.20` = `7557cf2`; build `e59d472`; CI green at `7557cf2`; **device validation Task-142 PASS — actual baseline restored; limits noted**). uiux36 previous published (Task-136 PASS with limits); uiux35 previous Task-128 ALL PASS; uiux34/33 historical PARTIAL.

**Identity:** version = label **`26.12.20b`** (first lettered flight; same UTC day as 26.12.20); `Config.APP_VERSION = APP_BUILD = "26.12.20b"`, `Config.APP_SEQ = 26122002`; **build id `tern-tv-26.12.20b`**; **build commit `d472f65`**; `release/cuts.txt` = `[26.12.20, 26.12.20b]`; bundle `e02791f8e6bf`; `min_seq` stays **18**; manifest `created_utc=2026-12-20T19:59:09Z`. Target tag **`v26.12.20b`**; title **`Tern TV 26.12.20b`**; target asset URLs `https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20b/tern-tv-26.12.20b-{full,lean}.zip` and `…/v26.12.20b/tern-update.json`.

## Update notes (exact `notes_zh`, 3 lines)

1. `播放返回列表约 1 秒后自动整理内存，长时间使用更省资源。`
2. `未开启硬件解码时，播放也使用更省内存的线程设置。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

The third is the **scoped** old-updater warning for uiux28-and-older; `min_seq` 18 still lets those versions jump to this flight. The previous flight's one-time 26.12.20-vs-2027.01.07 transition line is **not** repeated. See [release-notes-style.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/release-notes-style.md).

## What changed in 26.12.20b — memory efficiency P0/P1

- **P0 — guarded `malloc_trim(0)` after playback returns to the list** ([docs/memory-efficiency.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/memory-efficiency.md)): new `src/memtrim.lua` (module #22) lazily calls glibc `malloc_trim(0)` via LuaJIT FFI inside pcall. A **one-shot 1 s timer** is scheduled only from `finish_stop()` and the terminal `fail_list()` path — never from zap/failover/play_line/stop_playback. A generation guard + live-state check means a newer stop supersedes stale timers, a replay inside the 1 s window skips trim, and the next stop schedules a fresh timer. **`TERN_MEM_TRIM=0`** disables scheduling (field diagnosis/rollback); missing FFI/cdef/symbol or a pcall failure is a no-op; logs `heap trim: ok freed=N` or `heap trim: unavailable`; no Lua GC, allocator env tuning or UI work. Only the MemTrim module local is added to `tv.lua`; `src/tv.lua` stays 2,400 lines, 22 modules.
- **P1 — software-decoder thread cap on the stock/lean path only:** `deploy/tern-tv.sh` (shipped as `run.sh`) sets `THREAD_OPT=(--vd-lavc-threads=3)` only when `USE_HW=0`; the hardware `rkmpp-copy` branch keeps `THREAD_OPT=()`. Arrays are recomputed per launch attempt, so a hardware→stock fallback gets the cap while the hardware path never does. `${THREAD_OPT[@]}` expands before `${MPV_EXTRA[@]}`, so `TERN_MPV_EXTRA` can override. No user setting; no hardware decode change; no cache/time-cap or Lua-GC changes.
- **Why / expected effect:** the device study ([reports/memory-efficiency/README.md](https://github.com/liu-yihong/Tern-TV/blob/main/reports/memory-efficiency/README.md)) measured a sandbox `malloc_trim` helper at stopped VmRSS −48.8 then −38.9 MiB (RssAnon −48.8 then −38.9; MemAvailable +48.1/+39.4 MiB), stable across cycles — **not a playing-peak reduction** (idle unchanged, next play re-allocates; the study used a helper + IPC at 10 s, not the production 1 s timer). `--vd-lavc-threads=3` measured −19–21 MiB RssAnon, 0 drops, 25 fps on a 1080p25 H.264 software run. **Production wiring, 1 s timing and the UI path are not yet device-validated — acceptance plan/status in [docs/memory-efficiency.md](https://github.com/liu-yihong/Tern-TV/blob/main/docs/memory-efficiency.md).**
- **Tests:** `test_memtrim.py` **25** + `test_memtrim_launcher.py` **10** (4 bash probes skip on Windows; passed Linux CI run 50672784033 on `d472f65`), `test_audit4_r2.py` updated. **Pre-cut full suite 809 OK / 30 skipped; post-cut full suite 811 OK / 30 skipped**. **SPDX local 119** (tool OK; includes 22 untracked `github-build/` scripts); **glyphs unchanged 978/978/6585**; tv 2,400; 22 modules. No new third-party component, runtime licence text, hardware bundle or source archive.

## Final artifacts (pre-publication; verified locally)

| Asset | Contents | Size | SHA-256 |
|---|---|---:|---|
| [`tern-tv-26.12.20b-full.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20b/tern-tv-26.12.20b-full.zip) | full build, **237 payload / 239 entries**, hardware-decode bundle + runtime licence texts | **27,496,208 B** | `bebe348812b984841b70479307d228133aec65bb594a438d6044ab3ec6503612` |
| [`tern-tv-26.12.20b-lean.zip`](https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20b/tern-tv-26.12.20b-lean.zip) | lean build, **67 payload / 69 entries**, no `gate3a-mpv` | **3,645,935 B** | `072253e1ed07317a844b7bc3e2c2de3ec167224f14d34f2a7e516c4a922e147d` |
| [`tern-update.json`](https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.20b/tern-update.json) | update metadata | **979 B** | `97d4ef951b2f4e3f3f062c372744e8f5f58e2e1f7d7cd0f1d9b3d31f528aeb82` |
| `tern-tv-beta-20261218-uiux16-source.tar` | reused old-name source archive (unchanged bytes) | 281,842,225 B | `0fee7eee1634a1905d608d217188e0f9f10f5c4839d5d2004ef3ee4fae30a3d2` |

- Both zips `--verify` OK (**237 full / 67 lean payload files**; 239 / 69 entries incl. `manifest.json` + `manifest.sha256`; **0 `docs/` entries**); VERSION `build=tern-tv-26.12.20b`, `seq=26122002`, `version=26.12.20b`, `label=26.12.20b`, `commit=d472f65`; manifest `created_utc=2026-12-20T19:59:09Z`; README **5,018 B / 57 lines**, INSTALL **3,476 B / 56 lines**.
- `tern-update.json`: schema 1, seq **26122002**, version **26.12.20b**, label **26.12.20b**, min_seq **18**, `published=2026-12-20T19:59:15Z` (cut/build time), `bundle_id=e02791f8e6bf`; tag-pinned **target** `v26.12.20b` URLs; exact notes. **`--verify-update-json` OK.**
- **`SHA256SUMS` now 6,771 B, sha256 `349443ce5ce915cc7a9d5c20ac2fc22b18d3fe2eaa330001f93d0d26b3eeb250`**: **70 lines** (67 before + 3 appended); 21 `tern-update.json` lines ending `97d4ef95`; old lines kept; first-flight and 26.12.20b full/lean/update lines present. Sidecars **93 B** each: full `ba88a11ffc1fadd668038166359390d92c9462624d01d429d4eed52f43b81a03`; lean `ea66a7b40fe28da3bf4d337b67c74a265b4e457f09d53c9a8e90cba885466f99`.
- **Target release set: 7 uploaded assets** — full zip, full `.sha256`, lean zip, lean `.sha256`, `SHA256SUMS` 6,771 B, reused source archive, and `tern-update.json` **uploaded last**. **No auto source archives** (26.12.20's live set was also 7 uploaded; the live API has no auto source archives). Target tag `v26.12.20b` is **not created yet**.

## Verification (pre-publication)

- **Tests:** **pre-cut full suite 809 OK / 30 skipped; post-cut full suite 811 OK / 30 skipped**. New `test_memtrim.py` 25, `test_memtrim_launcher.py` 10 (4 bash skip on Windows; Linux CI run 50672784033 on `d472f65`), `test_audit4_r2.py` updated. **SPDX local 119**; glyphs 978/978/6585; 22 modules; tv 2,400.
- Zips `--verify` OK (237 full / 67 lean payload; 0 `docs/`); update JSON verify OK; VERSION `commit=d472f65`; SHA256SUMS 6,771 B / `349443ce…` (70 lines; 21 update lines ending `97d4ef95`); README 5,018 B; INSTALL 56 lines.
- **No `v26.12.20b` tag, GitHub release, published URL, release CI run or device/UX validation is claimed yet.** Pre-cut Linux CI run **50672784033** on `d472f65` passed (tests incl. launcher shell probes); no release/tag CI run is claimed. 26.12.20 previous-published facts unchanged above (Task-142 PASS; actual baseline restored; limits noted). 26.12.20b device validation pending — no PASS claim.

## Publication checklist (pending)

1. Create tag **`v26.12.20b`** at the release commit (`d472f65`) and a draft GitHub release titled **`Tern TV 26.12.20b`**; paste this description.
2. Upload the **7 assets**: full zip (27,496,208 B, `bebe3488…3612`), full `.sha256` (93 B), lean zip (3,645,935 B, `072253e1…147d`), lean `.sha256` (93 B), `SHA256SUMS` (6,771 B, `349443ce…e250`), reused old-name source archive (281,842,225 B, `0fee7eee…a3d2`), and **`tern-update.json` (979 B, `97d4ef95…eb82`) last**. No auto source archives.
3. `gh release edit v26.12.20b --draft=false --latest`; verify anonymous `/download/v26.12.20b/…` URLs and SHA-256 for full/lean/update JSON, `SHA256SUMS` 200, source HEAD 200, GitHub asset digests and update JSON seq 26122002/version 26.12.20b/bundle `e02791f8e6bf`; record CI runs at the release/tag commit.
4. Only after those pass, flip living docs to PUBLISHED and record the actual live asset count (target **7 uploaded; no auto source archives**). Device validation remains separate and pending.

## Device validation — pending (no 26.12.20b PASS claimed)

1. **Update:** real 26.12.20 app/b → 26.12.20b (seq 26122002 > 26122001); What's New 3 notes (no transition line); About `Tern TV 26.12.20b` + `发布于 2026-12-20` + `当天第 2 版`; update.json 979 B/VERSION; old `26.12.20` slot stays rollback target (old label); no app.zip; state restore.
2. **P0 trim:** log `heap trim: ok freed=N` ~1 s after return to list; 3 play/stop cycles — target ≥20 MiB median stopped RssAnon reduction & MemAvailable (sandbox helper baseline −38.9..−48.8 MiB); stopped cycle 2 within +5 MiB of cycle 1; immediate replay inside 1 s → no trim during play, next stop schedules; stop→list latency not worse than 50–80 ms; zap/failover no trim; terminal fail-list trims; listen-only/sleep/radio/five-theme smoke; `TERN_MEM_TRIM=0` no schedule; no Lua errors.
3. **P1 cap:** stock/lean launch gets `--vd-lavc-threads=3` once; hardware `rkmpp-copy` unchanged and no cap; `TERN_MPV_EXTRA` override; hardware→stock fallback recomputes; TV/radio spot and memory/drop/fps checks; then 2 h 10 min + 7 × 12 s outages (not run with trim yet).

## Limits / history

The benefit is in the **stopped/list state only** — not a lower playing peak; next play re-allocates. The memory report's trim evidence used a sandbox helper + IPC at 10 s, not the production 1 s `finish_stop`/`fail_list` timer; the production path and devices are **pending validation**. No 2 h soak with trim yet; no thermal/battery measurement; no long-duration post-trim stability beyond two sandbox cycles. P1 affects only the stock/lean or software-decode path; heavier 1080p50/4K software streams are not yet device-tested. `TERN_MEM_TRIM=0` and `TERN_MPV_EXTRA` are env escape hatches, not settings. No cache/time-cap or Lua-GC change; no hardware decode change. Update JSON is not signed; no mirrors; no lean→full hardware-bundle download; no hot reload; GitHub-Releases-only; `published` is informational. Hardware decode remains opt-in/default OFF. Radio mode is filename-convention only; V8 auto-dim/screen-off, one-press sleep timer, per-playback audio-only detection and 20 px retro hint remain deferred from uiux36. Docs/fixtures repo-only; README/INSTALL short shipped pages, no release logs/hashes. `release/cuts.txt` records both cuts; `26.12.20` remains the previous published flight (release 489830051; 2026-12-20T08:20:34Z; tag/main `v26.12.20` = `7557cf2`; build `e59d472`; device Task-142 PASS — actual baseline restored; limits noted). **26.12.20b is cut/built pre-publication — tag/release/live URLs/CI/device checks are pending; no 26.12.20b PASS is claimed.** Historical audit/radio evidence is left untouched.

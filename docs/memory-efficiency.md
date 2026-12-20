# Memory efficiency — P0 guarded heap trim + P1 software-decoder thread cap (flight 26.12.20b)

**Status: `26.12.20b` is PUBLISHED 2026-12-20T20:19:45Z (release **490372713**; tag/main `v26.12.20b` = `44ec880`; seq 26122002; build `tern-tv-26.12.20b`; build commit `d472f65`; CI green at `44ec880`: tag 50674913745, main 50674892184; 7 uploaded assets; anonymous verification PASSED). Device validation Task-156 is PENDING/in progress — no 26.12.20b device/UX PASS is claimed.** This page records the implementation and acceptance plan for the two memory-efficiency changes recommended by [reports/memory-efficiency/README.md](../reports/memory-efficiency/README.md). The underlying study measured `26.12.20` app/b; see the report for the full d This page records the implementation and acceptance plan for the two memory-efficiency changes recommended by [reports/memory-efficiency/README.md](../reports/memory-efficiency/README.md). The underlying study measured `26.12.20` app/b; see the report for the full device evidence and caveats.

**Related:** [VERSIONING.md](../reports/VERSIONING.md) · [docs/versioning.md](versioning.md) (26.12.20b cut record) · [CHANGELOG](../CHANGELOG.md) · [tests/README.md](../tests/README.md) · [release/README.md](../release/README.md) · [release/GITHUB_RELEASE_DESCRIPTION.md](../release/GITHUB_RELEASE_DESCRIPTION.md) · [memory report](../reports/memory-efficiency/README.md) · [MEMORY-USAGE.md](../reports/MEMORY-USAGE.md).

## Why these two changes

The memory-efficiency study ([reports/memory-efficiency/README.md](../reports/memory-efficiency/README.md)) found that the playing footprint is largely intrinsic and that stopping playback alone does not return retained anon memory to the OS. Two levers survived the device experiments:

- **P0 — guarded `malloc_trim(0)` about 1 s after playback returns to the list.** Sandbox evidence (`trim_full`, 1080p25, 20 zaps): stopped VmRSS 204.6 → **155.8 MiB** (−48.8) and RssAnon 134.1 → **85.3 MiB**, MemAvailable **+48.1 MiB**; second cycle 197.1 → 158.2 / RssAnon 125.3 → 86.3, MemAvailable **+39.4 MiB**; post-trim stopped RssAnon stable (+1.0 MiB) against untrimmed +13.8/+14.6 MiB. **Not a peak reduction and not a playing-time saving** — the next play re-allocates; idle is unchanged. The report used a sandbox helper + IPC at 10 s after stop; uiux36/26.12.20b production wiring and UI-timed 1 s behavior are the new implementation and are **not yet device-validated**.
- **P1 — software-decoder thread cap only on the stock/lean (no hardware decode) path.** `--vd-lavc-threads=3` measured **−19–21 MiB RssAnon** on a 1080p25 H.264 software run with 0 frame drops and 25 fps, similar CPU. It has no effect on the `rkmpp-copy` hardware path, which stays untouched.

## P0 implementation — `src/memtrim.lua` (new, module #22)

- **What it does:** `MemTrim.new(env)` provides `schedule([delay])` (default 1.0 s), `enabled()`, `available()`, `get_stats()`/`reset_stats()`, and test-friendly counters (`scheduled`, `skipped`, `trimmed`, `unavailable`). The timer callback lazily resolves LuaJIT FFI, `pcall(cdef, "int malloc_trim(size_t pad);")`, looks up `ffi.C.malloc_trim`, and calls `pcall(impl, 0)`; it logs **`heap trim: ok freed=<N>`** on success or **`heap trim: unavailable`** when FFI/cdef/symbol is missing or the call fails. Missing FFI / non-Linux / missing symbol / pcall failure is a **no-op, never an error**. No Lua `collectgarbage`, no allocator env tuning, no UI work.
- **Where it is wired (only two sites):** `finish_stop()` (after `render()` and `auto_check_on_list()`, so the list is already on screen and stop latency is untouched) and the **terminal `fail_list()`** path (which does not go through `finish_stop`). It is **not** called from `stop_playback`/`play_line`/`handle_stream_failure`, zap or failover paths; `failover` remains untrimmed while a terminal fail-list schedules the timer. Add exactly two `MemTrim.schedule()` hook calls and one module local in `src/tv.lua`; tv.lua remains at the **2,400-line cap** (new module avoids new top-level locals).
- **Guards (generation guard added in `d472f65`):** a one-shot `mp.add_timeout(1.0, …)` is scheduled per stop; each schedule increments a module **generation** and the callback skips if a newer stop has superseded it. The callback also re-reads live state and skips if `state.playing`, `state.connecting` or `state.stopping` is true — a quick replay inside the 1 s window therefore skips the trim; the next stop schedules a fresh timer. There is no cancel handle to leak; no trim while playing/connecting/stopping; no trim during zap/failover.
- **Kill switch:** **`TERN_MEM_TRIM=0`** disables scheduling (field diagnosis/rollback; `getenv` is injectable for tests). No user setting; default is on. No per-key/per-zap trim. A trim on the dark screen after a sleep-timer stop or during listen-only audio is harmless (no UI work); device coverage is part of the pending acceptance.
- **Tests:** `tests/test_memtrim.py` **25** — unit (default 1 s delay/log/stats, global `mp.add_timeout` fallback, `TERN_MEM_TRIM=0`, busy-state skip + next stop, unavailable→late impl, lazy FFI/cdef/symbol/OS checks, pcall failure/false/nil, resolve-at-call-time/reset stats, missing scheduler), harness (boot exposes MemTrim/fail_list/test API, stop→1 s trim+stats, quick replay skip + next stop, **rapid stop/replay/stop supersedes stale timer**, boot env kill switch, stats aliases, unavailable safe/no timer/once log, terminal fail_list via auto_failover disabled + direct, zap/failover no trim, no-injection no error), static (tv 2,400 lines + only MemTrim local, hooks only in finish_stop/fail_list, module size/SPDX/safe FFI). `test_audit4_r2.py` updated for the new module/line facts.

## P1 implementation — `deploy/tern-tv.sh` (shipped as `run.sh`)

- **Stock/lean branch only:** when `USE_HW=0` the launcher sets `MPV_BIN="$MPV_STOCK"`, `HW_OPT="--hwdec=no"` and `THREAD_OPT=(--vd-lavc-threads=3)`; the hardware branch (`USE_HW=1`) sets `HW_OPT="--hwdec=rkmpp-copy"` and **`THREAD_OPT=()`**, keeping the hardware `rkmpp-copy` path byte-for-byte unchanged. The arrays are declared before the retry loop and **recomputed per launch attempt**, so a hardware failure that falls back to stock mpv gets the cap on the next iteration while the bundle path never does.
- **Override order:** the mpv command expands `"${THREAD_OPT[@]}"` before `"${MPV_EXTRA[@]}"` (and before `--script=…`); `TERN_MPV_EXTRA` can therefore override the thread value. No user setting; no hardware-path knob; only FFmpeg software decoder threads (`--vd-lavc-threads=3`), not hardware decode threads. `launcher` tests: `tests/test_memtrim_launcher.py` **10** — 6 static (option once/software branch only, HW branch keeps rkmpp-copy + empty array, stock bin + cap, per-iteration recompute, array order/MPV_EXTRA override, payload ships updated launcher as run.sh) + 4 bash probes (stock gets exactly one cap, hardware gets none, MPV_EXTRA threads override, hardware failure → stock recomputes cap). The 4 bash probes skip on Windows and **passed Linux CI run 50672784033 on `d472f65`**.

## Build / counts for 26.12.20b (published)

| Item | Value |
|---|---|
| Version / label | **`26.12.20b`** (second flight of 2026-12-20; first lettered flight) |
| `seq` / build id / build commit | **`26122002`** / **`tern-tv-26.12.20b`** / **`d472f65`** |
| Cut / update `published` | **2026-12-20T19:59:15Z** |
| `release/cuts.txt` | `26.12.20`, `26.12.20b` |
| Bundle / `min_seq` | `e02791f8e6bf` / **18** |
| Full zip | `tern-tv-26.12.20b-full.zip` — **27,496,208 B**, 237 payload / 239 entries, sha256 `bebe348812b984841b70479307d228133aec65bb594a438d6044ab3ec6503612` |
| Lean zip | `tern-tv-26.12.20b-lean.zip` — **3,645,935 B**, 67 payload / 69 entries, sha256 `072253e1ed07317a844b7bc3e2c2de3ec167224f14d34f2a7e516c4a922e147d` |
| `tern-update.json` | **979 B**, sha256 `97d4ef951b2f4e3f3f062c372744e8f5f58e2e1f7d7cd0f1d9b3d31f528aeb82`; seq 26122002, version/label 26.12.20b, min_seq 18, bundle `e02791f8e6bf`, `published=2026-12-20T19:59:15Z` |
| Sidecars | 93 B each: full `ba88a11ffc1fadd668038166359390d92c9462624d01d429d4eed52f43b81a03`; lean `ea66a7b40fe28da3bf4d337b67c74a265b4e457f09d53c9a8e90cba885466f99` |
| Manifest / VERSION | manifest `created_utc` `2026-12-20T19:59:09Z`; `VERSION` `build=tern-tv-26.12.20b seq=26122002 version=26.12.20b label=26.12.20b commit=d472f65`; 0 `docs/` entries; README 5,018 B / INSTALL 3,476 B ship |
| `SHA256SUMS` | **6,771 B**, sha256 `349443ce5ce915cc7a9d5c20ac2fc22b18d3fe2eaa330001f93d0d26b3eeb250`; **70 lines**, **21 `tern-update.json` lines ending `97d4ef95`** (append 26.12.20b full / lean / update; old lines kept) |
| Target release set | **7 uploaded assets** (full, full sidecar, lean, lean sidecar, `SHA256SUMS`, source archive, `tern-update.json`) — **no auto source archives**; 26.12.20 live set was also 7 uploaded |

**Exact update notes (`notes_zh`, 3 lines):**

1. `播放返回列表约 1 秒后自动整理内存，长时间使用更省资源。`
2. `未开启硬件解码时，播放也使用更省内存的线程设置。`
3. `从 uiux28 或更早版本更新时若提示“更新未完成”，重启即可。`

The third is the scoped old-updater warning for uiux28-and-older (`min_seq` 18 still lets those versions update). The previous flight's one-time transition line is **not** repeated for `26.12.20b`.

## Tests / counts

- **Current full suite:** see [tests/README.md](../tests/README.md) for the latest counts. Pre-cut run was **809 OK / 30 skipped on Windows** (before the generation-guard test); the post-cut suite is **811 OK / 30 skipped** after the added generation-guard and explicit old-flight About tests. New: `test_memtrim.py` **25**, `test_memtrim_launcher.py` **10** (4 bash probes skip on Windows, passed Linux CI run 50672784033 on `d472f65`), `test_audit4_r2.py` updated. 22 application source modules (new `memtrim.lua`); `src/tv.lua` 2,400 lines; **SPDX local 119 covered files** (tool OK; includes 22 untracked `github-build/` scripts; previous local 116); **glyphs unchanged 978/978/6585**; no new third-party component, runtime licence text, hardware bundle or source archive.
- **Published facts (not a device claim):** release **490372713**, PUBLISHED **2026-12-20T20:19:45Z**, latest, not draft/prerelease; live title `Tern TV 26.12.20b`; tag/main `v26.12.20b` = `44ec880`; build `d472f65`; **7 uploaded assets** (no auto source archives); anonymous verification PASSED; **CI green at `44ec880`:** tag run **50674913745**, main run **50674892184** (both success 2026-12-20T20:19Z). Pre-cut Linux CI run 50672784033 on `d472f65` also passed (launcher shell probes). **Device validation Task-156 is PENDING — no 26.12.20b device/UX PASS is claimed.**

## Device acceptance plan — PENDING (Task-156 in progress; no 26.12.20b PASS claimed)

1. **Update:** real `26.12.20` device app/b → `26.12.20b` (seq 26122002 > 26122001, same day letter b); What's New shows the 3 notes (no transition line); About shows `Tern TV 26.12.20b` + `发布于 2026-12-20` + `当天第 2 版`; update.json 979 B; VERSION; SOURCE; old slot stays `26.12.20` rollback target; no app.zip; state restore.
2. **P0 trim:** after playback → list, wait >1 s, log `heap trim: ok freed=N`; measure stopped RssAnon/VmRSS/MemAvailable across **3 play/stop cycles**; target ≥20 MiB median stopped RssAnon reduction and ≥20 MiB MemAvailable (report baseline ~39–49 MiB in the sandbox helper run); stopped level after cycle 2 within **+5 MiB** of cycle 1; immediate replay inside 1 s → **no trim during play**, next stop schedules fresh; **stop→list latency not worse than 50–80 ms** baseline; no trim from zap/failover; terminal fail-list schedules trim; listen-only, sleep-timer stop, radio (audio, `vid=no`) and five-theme smoke; `TERN_MEM_TRIM=0` disables; no Lua errors.
3. **P1 cap:** stock/lean (hardware decode off) launch shows `--vd-lavc-threads=3` once and tests memory/drop/fps (report baseline −19–21 MiB RssAnon, 0 drops, 25 fps on 1080p25 H.264); hardware path keeps `rkmpp-copy` and no thread cap; `TERN_MPV_EXTRA=--vd-lavc-threads=...` overrides; hardware→stock fallback recomputes cap; TV/radio spot smoke and state restore.
4. **Soak (after the above):** 2 h 10 min with 7 × 12 s WAN blackholes, comparing stopped RssAnon/MemAvailable and checking for errors, drops, post-trim creep (the study did not run a 2 h soak with trim).

## Limits

- **Expected benefit is in the stopped/list state only**: not a playing-footprint reduction and not a lower peak; the next play re-allocates. The baseline report used a sandbox helper + IPC at 10 s after stop; the production 1 s `finish_stop`/`fail_list` timer path is new and **not yet device-validated**.
- **No 2 h soak with trim** yet; no thermal/battery/energy measurement; no long-duration post-trim stability beyond the report's two sandbox cycles. No UI change; no user setting; no new allocator env tuning or Lua GC; no change to hardware decode; no change to cache/time caps (rejected by the study). `TERN_MEM_TRIM=0` and `TERN_MPV_EXTRA` are env escape hatches, not settings.
- P1 only affects the stock/lean or software-decode path; hardware `rkmpp-copy` unchanged. `--vd-lavc-threads=3` is a thread-count cap, not a hardware-thread or decoder setting; heavier 1080p50/4K software streams are not yet tested on device.
- Docs are repo-only, not shipped; README/INSTALL remain short shipped pages. `release/cuts.txt` records both cuts; `26.12.20b` is **PUBLISHED** (release 490372713; tag/main `v26.12.20b` = `44ec880`; 7 uploaded assets; anonymous verification PASSED) and `26.12.20` is the previous published flight (release 489830051). **Device validation Task-156 remains PENDING — no 26.12.20b device/UX PASS is claimed.** `AUDIT-8.md`/`audit8*`/`radio-stations.m3u` remain untracked historical evidence.

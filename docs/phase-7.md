# UA / Referer support + full regression (2026-12-16)

## What was closed
`data.lua` already parsed per-channel `ua` / `ref` from M3U `#EXTVLCOPT` and `#EXTHTTP`, but `tv.lua` ignored them. `play_line` now calls `apply_http_options(ch)` before `mp.commandv("loadfile", ...)`:
- mpv property `user-agent`: channel `ua` if non-empty, otherwise `Mozilla/5.0` (old TVLive's default; Tern previously inherited `libmpv`).
- mpv property `referrer`: channel `ref`, or empty string to clear a previous channel's referrer.
- custom `user-agent set: …` / `referrer set: …` lines are logged; property failures are logged via pcall.

## Header verification (local HTTP capture server 127.0.0.1:8765)
| m3u metadata | User-Agent received | Referer received |
|---|---|---|
| none | `Mozilla/5.0` | (empty) |
| `#EXTVLCOPT:http-user-agent=TestTernUA/1.0` + `#EXTVLCOPT:http-referrer=http://example.test/ref` | `TestTernUA/1.0` | `http://example.test/ref` |
| `#EXTHTTP:{"User-Agent":"JsonUA/2.0","Referer":"http://json.test/ref"}` | `JsonUA/2.0` | `http://json.test/ref` |

The capture server returned 404 (intentional; only headers needed), so mpv logged `loading failed` — the header capture is the evidence. Raw: `verification/ua-referer-verification.txt`.

## Full device regression
- `spike/p4b_regression.sh` (updated to wait adaptively up to 30 s for the failover line instead of a fixed 6 s): **16 PASS / 0 FAIL** — `verification/p6_full_regression_run.txt`.
- First attempt was 14/16 because the real failover `file-loaded` arrived at 7.57 s under the slow network while the old fixed wait was 6 s. The log showed the second line loaded/resumed correctly at 01:52:24. No app bug; wait made adaptive.
- Covers: 633/301/37 startup, row_mode line, theme dos386, persistence across relaunch, source switch live (445 ch), refresh, failover error→line2→file-loaded→resume, volume 85 + playback message, clean exit/no Lua errors/no leftover mpv.
- The initial 14/16 run is retained as `verification/p6_full_regression_run_first_try.txt`.

## State
- Installed tv.lua includes UA/ref + `[bench]` startup log; full source deployed, syntax checks passed.
- User state restored after tests (theme=dos386, timeout20, scanlines0, splash1, resume URL).
- ES active, no player, SD `beyond end` count 0.

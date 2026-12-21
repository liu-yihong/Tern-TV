# AUDIT-10 device checks — Task-167 (2026-12-21): X3 FLAC title freshness, X2 Ogg/Opus title+artist, X1 START key-up

**Verdicts:** **X3: FLAC titles are ABSENT, not stale — no FLAC guard indicated.** **X2: on these real device streams title and artist do NOT arrive separately** — Dance Wave! sends only `title="Dance Wave!"` (its station name, no artist); LISTEN.moe sends only station ICY fields, no title/artist; both screens wait. **X1: HW mpv 0.42/SDL complex binding emits only `press`, no down/up — hold ≈0.8 s cannot be measured; injected q presses arrive 4/4 promptly; stock 0.34 standalone got no q events; physical gptokeyb release not tested.** Lead accepted the device evidence and switched X1 to **tap = 上一台 / double-tap = 熄屏** (no key-up/hold dependency, no gptk change). No repo/git edits. Actual baseline restored.

**Committed evidence:** [reports/audit10-device-evidence-20261221/](audit10-device-evidence-20261221/) — `report.md` (full local report), `summary.csv`, `x3-summary.csv`, `x2-summary.csv`, `x1-events.csv`, `09-cleanup.txt`, screenshots `x3_app_rp_start.png` / `x3_app_rp_change1.png` / `x3_app_rp_end.png`, `x2_app_dancewave_a.png`, `x2_app_listenmoe_a.png`. Local/git-ignored full evidence: `verification/audit10-device-checks-20261221/` + `audit10-device-evidence.tar.gz` (199,449 B). Audit: [reports/AUDIT-10.md](AUDIT-10.md); remediation: [docs/audit10-remediation.md](../docs/audit10-remediation.md).

## Baseline / setup

- Actual pre-task baseline: ES active, no Tern/mpv processes; **app/a 26.12.20b, app/b 26.12.20c**, base18; brightness 204; route 192.168.0.1; settings `a6464cd6…e4c5`, goodlines `548a21b3…2c7a`, favorites `e3b0c442…`, recents `63c76bbc…052b`, resume `0b97d9d0…7845`; **dos386, vol80, play_info=off, hwdec=1, play_hints=off, channel_banner=1, listen_only=0, sleep_timer=0, source iptv4_2, watch 541 s + history 3590**. Backup **`142cace8…1fbc`**.
- ES stopped for all tests; app through `/storage/roms/ports_scripts/tern-tv.sh`; sources only radio-acceptance/URLs from it; temp state changes restored. Installed app = **app/b 26.12.20c** (mpv 0.42.0-UNKNOWN hardware bundle); stock = `/usr/bin/mpv` 0.34.0-UNKNOWN. Hardware mpv direct probes required LD_LIBRARY_PATH as in the full report.

## 1. X3 — Rondo Classic + Radio Paradise Mellow (FLAC): ABSENT, not stale — no guard

Window **19:33:22 → 19:38:55 (333.2 s)**; installed app HW 0.42 played RP Mellow with sound while direct HW 0.42 played Rondo and stock 0.34 direct probes played both. Every 1 s: IPC metadata/filtered-metadata/media-title/icy-title/codec/file-format/time-pos; every 5 s station now-playing. Ground truth: RP Mellow API (`chan=1`; `icy-name: Radio Paradise: Mellow Mix (flac)`) and Rondo `rondo.fi/klasudata.php`.

| Probe | Samples / span | Station-API track change | metadata / filtered-metadata | Screen / media-title |
|---|---|---|---|---|
| App HW 0.42 — RP Mellow | 327 / 333.2 s | Hem – Reservoir → **Mazzy Star – Into Dust** at 19:35:37 (1 change) | **1 unique value all 327**: station ICY fields + `icy-title: ""`; no title/artist | `等待曲目信息… / 电台直播` at start and after change (start/change byte-identical); media-title `mellow-flac` |
| Direct HW 0.42 — Rondo | 324 / 331.1 s | Beethoven … → **Schubert …** at 19:33:26 (1 change) | **`{}` all 324**; no keys at all | direct; Task-163 app screen waited 150 s; media-title `klasu.flac` |
| Direct stock 0.34 — Rondo | 324 / 331.4 s | same Beethoven → Schubert | **`{}` all 324 — identical** | same media-title |
| Direct stock 0.34 — RP Mellow | 324 / 331.6 s | same Hem → Mazzy Star | **1 unique value all 324**: station ICY fields + `icy-title: ""` — identical | media-title `mellow-flac` |

**Conclusion: absent, not stale — do not add a FLAC title guard.** Rondo metadata is `{}` at every second before/after the change on both 0.42 and 0.34; RP Mellow has only station ICY fields and empty `icy-title` at every second before/after its change. The screens show the honest waiting state throughout; no wrong/stale song is displayed. `media-title` is only the filename (`klasu.flac`/`mellow-flac`), already rejected by the W1 filter.

**Limit:** the 5.5 min window yielded **1 track change per station** (2 tracks each), not 2–3; RP next change ≈19:41:05 (after stop), Rondo Schubert ran to end. Metadata never existed at any sample and did not change across the observed boundary; a later first-title/stale onset cannot be absolutely excluded without a longer run.

## 2. X2 — Dance Wave! (Ogg Vorbis) + LISTEN.moe (Opus): title/artist do NOT arrive separately

Direct HW 0.42 (`ao=null`) 30 s each + installed app 20 s / 15 s; 1 s IPC + now-playing screenshots.

| Station | Codec / container | Direct metadata | App metadata | Screen |
|---|---|---|---|---|
| **Dance Wave!** (`dancewave.online/dance.ogg`) | vorbis / ogg, ~140.5 kbit/s | 30 samples / **1 unique**: `title: "Dance Wave!"` + static server/icy fields; **no artist, no icy-title** | 20 / 1 unique (same); media-title `Dance Wave!` | **`等待曲目信息… / 电台直播`** (`x2_app_dancewave_a.png`) |
| **LISTEN.moe Jpop** (`listen.moe/opus`) | opus / ogg, ~189.6 kbit/s | 30 / **1 unique**: only station ICY fields (`icy-name: "JPOP Stream"`, etc.); **no title, artist or icy-title** | 15 / 1 unique (same); media-title `opus` | **`等待曲目信息… / 电台直播`** (`x2_app_listenmoe_a.png`) |

- **On the device, these real Ogg streams do not deliver a `title`/`artist` pair** in the sampled windows. Dance Wave's only song-ish tag is `title="Dance Wave!"` — the station name, already filtered, with no artist; LISTEN.moe sends only station ICY fields. Zero metadata changes in 30 s direct + 20/15 s app. The X2 “Ogg station shows title without artist” symptom is **not reproducible with these two streams**; there is no title+artist pair to compose.
- The X2 code path is proven by the synthetic chained-Ogg probe in [reports/AUDIT-10.md](AUDIT-10.md) and tests (`test_audit10_regressions.py` 27; `test_audit9_acceptance.py` 24): `{title, artist}` → `Artist - Title`, mixed-case keys, artist-only waits, ICY wins, invalid/junk handling. **No real-device positive for the composed `Artist - Title` pair** — limitation.
- Note: first X2 app pass selected **Deutschlandfunk · Opus** instead of LISTEN.moe (group row 1 vs row 2); those files are kept/renamed `*deutschlandfunk*` and are not X2 evidence. Correct LISTEN.moe data is `x2-app-listenmoe-*`.

## 3. X1 — START/q key-up: only `press`, no down/up → hold not measurable

Sandbox-only standalone HW mpv 0.42 fullscreen SDL (`--vo=sdl --ao=null --volume=0`, Lua `mp.add_key_binding("q","qprobe",fn,{complex=true})`), injected q via uinput at 0.10 / 0.80 / 0.40 / 0.10 s.

| # | Intended hold | qprobe event(s) |
|---:|---:|---|
| 1 | 0.10 s | `q:press key=q` |
| 2 | 0.80 s | `q:press key=q` |
| 3 | 0.40 s | `q:press key=q` |
| 4 | 0.10 s | `q:press key=q` |

**4 sends → 4 × `q:press`; zero `down`, zero `up`, zero `repeat`.** Hold 0.10 vs 0.80 vs 0.40 s is indistinguishable; the callback never reports a release. Complex-binding `event` is `press` “if key up/down can’t be tracked”; this SDL backend/build does that. `keyinject_a5.py`/`keyhold.py` do send explicit key-up to the kernel; mpv’s Lua complex binding does not expose it on this device.

- **Stock mpv 0.34** standalone probe logged only `script_loaded` / `bind:true:nil`; **no q events at all** (window/input path) — not a clean comparison; do not read as “stock has no keys”. **Physical gptokeyb START release was not tested** (no human press); `tern.gptk` maps `start = q` one-shot; complex-binding cannot measure it either way.
- **Conclusion:** optional hold ≈0.8 s is **not measurable on HW mpv 0.42/SDL** (only `press`); lead accepted this and switched to **tap = 上一台 / double-tap = 熄屏** — no key-up/hold dependency, no gptk change. Injected q presses arrive promptly (4/4); repeated taps each produce a `press`, sufficient for double-tap detection. True hold would need a different input path (evdev/evtest on gptokeyb’s uinput, or in-app repeat-timer).

## Limits

- **X3:** 5.5 min window gave 1 track change per station; a later first-title/stale onset cannot be absolutely excluded without a longer run. Rondo metadata came from direct HW 0.42 (same binary, `--ao=null --vid=no`), no Rondo app screen this pass (Task-163 showed waiting 150 s); RP Mellow app screen captured; stock direct probes no screen; no audio-quality evaluation.
- **X2:** only 30 s direct + 15–20 s app per station; no song-tag change occurred; longer windows could catch a later tag update. Both streams were static station streams for these samples; no title/artist keys existed at all. No real composed `Artist - Title` positive.
- **X1:** standalone stock 0.34 got no q events (window/input); physical gptokeyb not pressed; only injected q into HW 0.42 fullscreen SDL tested; 4 sends.
- **General:** short checks only — **no 2h soak**; ES stopped; acceptance/temp state restored; no repo/git edits; no real Wi-Fi radio-off or prior device checks re-run.

## Final state — actual baseline restored

`sha256sum -c` after restore: settings **`a6464cd6…e4c5`**, goodlines **`548a21b3…2c7a`**, favorites `e3b0c442…`, recents **`63c76bbc…052b`**, resume **`0b97d9d0…7845`** all OK. dos386 vol80 play_info=off hwdec=1 play_hints=off channel_banner=1 listen_only=0 sleep_timer=0 source iptv4_2, watch 2026-12-20 541 s + history 3590. **app/a 26.12.20b; app/b 26.12.20c; base18**; ES active; brightness 204; route 192.168.0.1 dev wlan0; no Tern/mpv/gptokeyb processes; backup `142cace8…1fbc` kept; evidence tar 199,449 B. No repo edits.

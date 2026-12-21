# AUDIT-10 device checks — X3 FLAC title freshness, X2 Ogg/Opus title+artist, X1 START/q key-up (Task-167)

**Verdicts:** **X3: FLAC titles are ABSENT, not stale — no FLAC guard indicated.** **X2: on these real device streams title and artist do NOT arrive separately** — Dance Wave! sends only `title="Dance Wave!"` (its station name, no artist); LISTEN.moe sends only station ICY fields, no title/artist; both screens wait. **X1: mpv HW 0.42/SDL complex binding emits only `press`, no down/up — hold ≈0.8 s cannot be measured via `{complex=true}`; injected q presses arrive 4/4 promptly; stock 0.34 standalone got no q events; physical gptokeyb release not tested.** Lead accepted X1 and switched to tap=上一台 / double-tap=熄屏 (lead message). No repo edits. Actual baseline restored.

Evidence: [report.md](report.md) · [summary.csv](summary.csv) · [x3-summary.csv](x3-summary.csv) · [x2-summary.csv](x2-summary.csv) · [x1-events.csv](x1-events.csv) · `audit10-device-evidence.tar.gz` (199,449 B) + extracted `audit10-device-evidence/`. Raw metadata timelines are the `x3-*.jsonl` / `x2-*.jsonl` files there.

## 0. Baseline / setup

- **Actual pre-task baseline:** ES active; no Tern/mpv processes; app/a **26.12.20b**, app/b **26.12.20c**, base18; brightness 204; route 192.168.0.1; `settings a6464cd6…e4c5`, `goodlines 548a21b3…2c7a`, `favorites e3b0c442…`, `recents 63c76bbc…052b`, `resume 0b97d9d0…7845`; **theme dos386, vol 80, play_info=off, hwdec=1, play_hints=off, channel_banner=1, listen_only=0, sleep_timer=0, source iptv4_2, watch 541 s + history 3590**.
- Backup before tests: `/storage/roms/.tern-uiux-test/pre-audit10-baseline/` state copies + tar sha256 **`142cace88473b50a4345eb98d396c1838edd1ec9d09e36f7d85974828c5c1fbc`**; `state.sha256` verified at restore.
- ES stopped for all tests; app through `/storage/roms/ports_scripts/tern-tv.sh`; sources only radio-acceptance / URLs from it; temp state changes (source/theme/hints) restored from backup; no repo edits.
- Installed app = **app/b 26.12.20c**, i.e. **mpv 0.42.0-UNKNOWN** hardware bundle (`/roms/ports/tern-tv/gate3a-mpv/bin/mpv`, 1920×1080 UI, `hwdec=rkmpp-copy`). Stock = **`/usr/bin/mpv` 0.34.0-UNKNOWN**. Hardware mpv direct probes required `LD_LIBRARY_PATH=/usr/lib/libmali:/roms/ports/tern-tv/gate3a-mpv/lib:/emuelec/lib:/emuelec/lib32`.

## 1. X3 — Rondo Classic + Radio Paradise Mellow (FLAC): ABSENT, not stale — PASS / conclusion

**Run 19:33:03–19:39:15 (device clock); window 19:33:22 → 19:38:55 (333.2 s).** Installed app (hardware 0.42) played **Radio Paradise Mellow** with sound; simultaneously **direct hardware mpv 0.42** (same binary, `--vid=no --ao=null --volume=0`) played **Rondo Classic**, and **stock 0.34** direct probes played Rondo and RP Mellow. Every 1 s: IPC `metadata`, `filtered-metadata`, `media-title`, `icy-title`, `audio-codec-name`, `audio-codec`, `file-format`, `audio-bitrate`, `time-pos`. Every 5 s: station now-playing. Station ground truth: RP `https://api.radioparadise.com/api/now_playing?chan=1` (Mellow; confirmed station `icy-name: Radio Paradise: Mellow Mix (flac)`); Rondo `https://rondo.fi/klasudata.php` (the iframe source behind rondo.fi/nettiradiot/ “Klasulla soi nyt”, parsed before `Kuuntelijoita:`).

| Probe | Samples / span | Station-API titles observed | `metadata` / `filtered-metadata` | Codec / container | Screen / media-title |
|---|---|---|---|---|---|
| **App HW 0.42 — RP Mellow** | 327 / 333.2 s | `Hem – Reservoir` → **`Mazzy Star – Into Dust`** at **19:35:37** (1 change) | **1 unique value all 327 samples**: station ICY fields (`icy-name`, `icy-description`, `icy-genre`, `icy-pub`, `icy-url`, `icy-br 1441`) + **`icy-title: ""`**; filtered `{"icy-title":""}`; **no title, no artist** | `flac` / `ogg` (Ogg FLAC), ~958 kbit/s | app screenshots `x3_app_rp_start.png`, `x3_app_rp_change1.png`, `x3_app_rp_end.png`: **`等待曲目信息… / 电台直播`** at start and after change (start/change byte-identical); media-title `mellow-flac` |
| Direct HW 0.42 — Rondo | 324 / 331.1 s | `Beethoven … Sonata for Cello and Piano no 5 in D major op 102 no 2 …` → **`Schubert … Symphony No 5 in B flat major D 485 iii Menuetto Allegro molto …`** at **19:33:26** (1 change) | **`{}` all 324 samples; filtered `{}`**; **no keys at all**; no title/artist/icy-title; media-title `klasu.flac` | `flac` / `flac` (native FLAC), ~0.70 Mbit/s HW | no screen (direct); Task-163 app screen for Rondo was `等待曲目信息…` for 150 s |
| Direct stock 0.34 — Rondo | 324 / 331.4 s | same Beethoven → Schubert at 19:33:26 | **`{}` all 324 samples; filtered `{}`** — identical to HW 0.42 | `flac` / `flac` | same media-title; no screen |
| Direct stock 0.34 — RP Mellow | 324 / 331.6 s | same Hem → Mazzy Star at 19:35:37 | **1 unique value all 324 samples**: station ICY fields + **`icy-title: ""`**; filtered `{"icy-title":""}`; no title/artist — identical to HW 0.42 | `flac` / `ogg` | media-title `mellow-flac`; no screen |

- **Conclusion: absent, not stale — do not add a FLAC title guard.** There is never a first title to freeze: Rondo `metadata` is `{}` at every second (before and after the Beethoven→Schubert change, on both 0.42 and 0.34); RP Mellow has only station ICY fields and `icy-title: ""` at every second (before and after Hem→Mazzy Star, on both 0.42 and 0.34). The screens show the honest waiting state throughout. No wrong/stale song is displayed. `media-title` is just the stream filename (`klasu.flac` / `mellow-flac`), already rejected by the W1 filter.
- **Observed track changes: 1 per station in this 5.5 min window (2 tracks each), not 2–3.** RP: Hem started before the run (129 s remaining at 19:33:27), ended ≈19:35:36, then Mazzy Star – Into Dust (328 s remaining; ends ≈19:41:05 — next change is after the window). Rondo: Beethoven → Schubert at 19:33:26; Schubert lasted through 19:38:31. Per lead wrap-up we stopped at 5.5 min; still decisive for absent-vs-stale because metadata never existed at any sample and did not change across the observed boundary.
- Raw: `x3-app-rp-timeline.jsonl` (327), `x3-app-rp-api.jsonl` (66), `x3-app-rp-meta.json`, `x3-app-rp-tern.log`, `x3-app-rp-launcher.log`, `x3-app-progress.log`; `x3-direct-{hw42_rondo,st34_rondo,st34_rpmellow}-{timeline,api}.jsonl` (324 each, API 66/66/39) and `-meta.json`; `x3-direct-progress.log`; scripts `x3_app_rp.py`, `x3_direct.py`.

## 2. X2 — Dance Wave! (Ogg Vorbis) + LISTEN.moe (Opus): title/artist do NOT arrive separately

Direct HW 0.42 (ao=null) 30 s each + installed app 20 s / 15 s; 1 s IPC + now-playing screenshots. Raw `x2-dancewave-*`, `x2-listenmoe-*` (direct) and `x2-app-*` (app).

| Station | Codec / container / bitrate | Direct samples / unique `metadata` | App samples / unique `metadata` | Screen observed |
|---|---|---|---|---|
| **Dance Wave!** (`https://dancewave.online/dance.ogg`) | **vorbis / ogg**, ~140.5 kbit/s (160 k) | 30 / **1 unique**: `title: "Dance Wave!"` + static server/icy fields; **no `artist` key, no `icy-title`**; `filtered-metadata {"Title":"Dance Wave!"}` | 20 / **1 unique** (same); media-title `Dance Wave!` | **`等待曲目信息… / 电台直播`** — `x2_app_dancewave_a.png`, `_b.png` |
| **LISTEN.moe Jpop** (`https://listen.moe/opus`) | **opus / ogg**, ~189.6 kbit/s (192 k) | 30 / **1 unique**: only `icy-br:192`, `icy-description:"No description"`, `icy-genre:"N/A"`, `icy-name:"JPOP Stream"`, `icy-pub:"0"`; **no title, no artist, no icy-title**; filtered `{}` | 15 / **1 unique** (same); media-title `opus` | **`等待曲目信息… / 电台直播`** — `x2_app_listenmoe_a.png`, `_b.png` |

- **Answer: on the device, these real Ogg streams do not deliver title and artist separately in the sampled windows.** Dance Wave’s only song-ish tag is `title="Dance Wave!"`, which is the station name (already filtered), with no artist; LISTEN.moe sends only station ICY fields, no title/artist at all. Metadata was constant for every sample (30 s direct + 20/15 s app; zero changes). Therefore the AUDIT-10 X2 “Ogg station shows title without artist” symptom is **not reproducible with these two real streams** — there is no `title`/`artist` pair to compose. (The synthetic chained-Ogg probe in AUDIT-10 shows the code path; real streams here are silent for song tags.)
- App screen: both waiting (Dance Wave! title equals station name → filtered; LISTEN.moe no title). No wrong or half titles shown.
- Note: first X2 app pass selected **Deutschlandfunk · Opus** instead of LISTEN.moe (group row 1 vs row 2); its files are kept/renamed `*deutschlandfunk*` and are separate; correct LISTEN.moe data is `x2-app-listenmoe-*` / `x2-listen-*` (play line `19:42:29 play LISTEN.moe Jpop · Opus`).
- Raw: `x2-dancewave-timeline.jsonl` (30), `x2-listenmoe-timeline.jsonl` (30), `x2-app-dancewave-timeline.jsonl` (20), `x2-app-listenmoe-timeline.jsonl` (15), `x2-app-deutschlandfunk-timeline.jsonl` (mis-click, not X2 evidence), metas, progress logs, `x2-app-tern.log`, `x2-listen-tern.log`; screenshots `x2_app_*`.

## 3. X1 — START/q key-up via mpv complex binding: only `press`, no down/up → hold not measurable

**Sandbox-only test** at 19:39:21–19:39:40, ES stopped, no app. Standalone **HW mpv 0.42** fullscreen SDL (`--no-config --idle=yes --force-window=immediate --fs --vo=sdl --ao=null --volume=0 --input-ipc-server=/tmp/a10_qprobe.sock --script=/tmp/qprobe.lua https://iradio.fi/klasu.flac`), Lua `/tmp/qprobe.lua`: `mp.add_key_binding("q","qprobe",fn,{complex=true})`, logging `evt.event` and `evt.key_name` with `mp.get_time()`. Injected q via uinput: `keyinject_a5.py q` (hold 0.10 s), custom `keyhold.py q 0.8` (hold 0.80 s), `keyhold.py q 0.4` (0.40 s), `keyinject_a5.py q` again (0.10 s).

| # | Injection wall time | Intended hold | qprobe event(s) at `mp.get_time()` |
|---:|---|---:|---|
| 1 | 19:39:29 | 0.10 s | `7.5242 q:press key=q` |
| 2 | 19:39:33 | 0.80 s | `10.3978 q:press key=q` |
| 3 | 19:39:36 | 0.40 s | `13.7335 q:press key=q` |
| 4 | 19:39:38 | 0.10 s | `16.6693 q:press key=q` |

- **Result: 4 sends → 4 × `q:press key=q`; zero `down`, zero `up`, zero `repeat`.** All 4 presses arrived promptly (~one per send; no drops, no duplicates). Hold 0.10 vs 0.80 vs 0.40 s is **indistinguishable**; the callback never reports a release. mpv manual: complex-binding `event` is `press` “if key up/down can’t be tracked” — this SDL backend/build does that.
- `keyinject_a5.py` and `keyhold.py` do emit an explicit uinput **key-up** after the hold (0.10 s / 0.80 s / 0.40 s) — the release is sent to the kernel; **mpv’s Lua complex binding does not expose it on this device**.
- **Stock mpv 0.34** standalone probe (`/usr/bin/mpv`, same fullscreen SDL script): qprobe2 logged only `script_loaded` / `bind:true:nil`; **no q events at all** (in this standalone run its window/input did not receive the injected keys). Not a clean comparison; do not read it as “stock has no keys”.
- **Physical gptokeyb START release was not tested** (no human press in this pass). `tern.gptk` maps `start = q` one-shot; `gptokeyb` is launched by run.sh and its keys work in the app (other tests). We did not measure gptokeyb’s key-up path independently; the complex-binding probe cannot measure it here either way.
- **Conclusion:** a `{complex=true}` down/up long-press ≈0.8 s is **not measurable on HW mpv 0.42/SDL** (only press); Option A (hold START 0.8 s) should not be built on that assumption. Lead accepted this and switched X1 to **tap=上一台 / double-tap=熄屏** (no key-up/hold dependency, no gptk change). The prompt q press delivery works (4/4); repeated taps will each produce a `press`, which is sufficient for double-tap detection. If true hold is ever needed, a different input path (evdev/evtest on gptokeyb’s uinput output, or in-app repeat-timer) must be used.
- Raw: `x1-progress.log`, `x1-qprobe.log`, `qprobe.lua`, `keyhold.py`, `x1_run.py`; screenshot not needed. (`keyhold.py`/`keyinject_a5.py` send both down and up; event timestamps above are from mpv only.)

## 4. Limits

- X3 window 5.5 min yielded **1 track change per station** (2 tracks), not 2–3: RP Mellow next change ≈19:41:05 (after stop); Rondo Schubert ran to end. Metadata was empty/unchanged at every sample and across the observed boundary; absent-vs-stale is settled for this window, but a later first-title/stale onset cannot be absolutely excluded without a longer run.
- Rondo metadata came from **direct HW 0.42** with the same binary and `--ao=null --vid=no`; no Rondo app screen was captured this pass (Task-163 captured Rondo app waiting for 150 s; app screen for RP Mellow captured here). RP Mellow direct stock 0.34 and Rondo direct stock 34 used ao=null; no stock screen. No audio-quality evaluation.
- X3 direct probes polled IPC every ~1 s with occasional skew (samples 324–327 over 331–333 s); station APIs every 5 s; change times are API timestamps (≈5 s resolution) and the app screenshot after change is ~2 s later.
- X2 only 30 s direct + 15–20 s app per station; no song-tag change occurred in those windows. Longer windows could catch a later tag update, but both streams are static station streams for these samples; no title/artist keys existed at all. Dance Wave `title` is the station name; LISTEN.moe has only station ICY fields.
- X1: standalone stock 0.34 got no q events (window/input path); physical gptokeyb not pressed; only injected q into HW 0.42 fullscreen SDL tested; 4 sends. See §3.
- No 2h soak; short checks only; no repo edits; acceptance/radio URLs unchanged; temp state restored.

## 5. Final state — actual baseline restored

- `sha256sum -c` after restore: settings **`a6464cd6…e4c5`**, goodlines **`548a21b3…2c7a`**, favorites `e3b0c442…`, recents **`63c76bbc…052b`**, resume **`0b97d9d0…7845`** all OK. **theme dos386, vol 80, play_info=off, hwdec=1, play_hints=off, channel_banner=1, listen_only=0, sleep_timer=0, source iptv4_2**, watch **2026-12-20 = 541 s**, history 2026-12-19=3590.
- **app/a 26.12.20b; app/b 26.12.20c; base18**; **ES active**; **brightness 204**; route **192.168.0.1 dev wlan0**; **no Tern/mpv/gptokeyb processes**; no acceptance/temp fixtures removed or changed; backup `142cace8…1fbc` kept. `09-cleanup.txt` records final check; evidence tar `audit10-device-evidence.tar.gz` 199,449 B. (Actual pre-task had ES active and no app; restored same.)

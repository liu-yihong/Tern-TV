# Tern TV — radio acceptance corpus (radio-mode follow-up) (historical uiux33–36 acceptance; 26.12.20 first flight PUBLISHED 2026-12-20T08:20:34Z (release 489830051; tag/main `v26.12.20` = `7557cf2`; CI green at `7557cf2` (tag 50601227332, main 50601058734)))

**Current flight:** **26.12.20b is PUBLISHED 2026-12-20T20:19:45Z (release 490372713; tag/main `44ec880`; CI green at `44ec880`: tag 50674913745, main 50674892184; 7 uploaded assets; anonymous verification PASSED)** (2026-12-20T19:59:15Z; seq 26122002; build `tern-tv-26.12.20b`, commit `d472f65`; P0/P1 memory efficiency only — no radio behavior change; [memory-efficiency.md](memory-efficiency.md)); **device validation Task-156 is PASS with limits (2026-12-20) — real update, P0 production trim timer, P1 SW-only thread cap, radio/listen-only/sleep smoke and 2h10 soak/7×12 s PASS; limits noted; [record](../reports/memory-efficiency/device-validation-26.12.20b.md).** 26.12.20 is the previous published flight (Task-142 PASS; actual baseline restored).

**Release status:** **26.12.20 first flight is PUBLISHED 2026-12-20T08:20:34Z (release 489830051; tag/main `v26.12.20` = `7557cf2`); 7 uploaded assets; CI green at `7557cf2`; device validation Task-142 PASS — radio spot PASS (RP-AAC320 ICY `Parra for Cuva - Luhya`, SomaFM MP3/PLS PASS, TV spot PASS); actual baseline restored; limits noted; no open failures** ([versioning.md](versioning.md)); full checklist remains the uiux35 record below. The radio acceptance records below are historical (uiux36 Task-136 PASS with limits; uiux35 Task-128 ALL PASS).

**Scope: acceptance corpus + fixtures.** Radio mode was implemented in uiux33 — PUBLISHED 2026-12-20T04:52:46Z (release 489717150; tag/main `e0bb093`; build `432d63e`); its device validation Task-120 is PARTIAL (21/23 play; 2 SomaFM 403; metadata fallback issue). uiux34 is PUBLISHED 2026-12-20T05:33:52Z (release 489738077; tag/main `bf35d68`); its device validation Task-124 is PARTIAL — 23/23 audio loaded and SomaFM UA PASS, but 2 metadata junk values remain (`Dance Wave!`, `Unknown`) — fixed in uiux35. uiux35 is PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`) and its device validation Task-128 is **ALL PASS** — update, metadata waiting/ICY, SomaFM UA, controls/TV spot PASS; state restored; uiux35 left in app/b. **uiux36 PUBLISHED 2026-12-20T06:55:43Z (release 489780871; tag/main `5f7e1d0`; build `6456121`) (radio polish + AUDIT-8 fixes; see AUDIT-8 note below); final build `6456121`; CI green at `5f7e1d0`: uiux36 run 50593653821, main run 50593651219 (both success 2026-12-20T06:56Z); **uiux36 device validation Task-136 PASS — in-scope V3/V4/V5/V6/V8 PASS (limits: V7 harness-only, buffering harness-only, V6 one wipe frame sampled); no open fixed-item failures.** `radio-acceptance.m3u` is a link-only acceptance corpus that defines the radio-mode test baseline; it is not shipped in release zips and does not replace the original untracked `radio-stations.m3u`. See §4 and [radio-mode.md](radio-mode.md) for source convention, media-title/junk/UTF-8 rules, UA overrides, hints/cards and limits.

**Artifacts**

- Corpus list: [`radio-acceptance.m3u`](../radio-acceptance.m3u) — **23 entries / 9 groups**, **6,793 B, sha256 `5a2520f59d60a272dea82426d3ecb693bec2ce78b602257dbe89885c859ab25f`** (uiux34 update: SomaFM MP3 and PLS entries carry `#EXTVLCOPT:http-user-agent=TernTV/1.0`; deployed copy at `/storage/roms/TV/radio-acceptance.m3u`, same hash). The uiux33 device run used the previous 6,666 B / `0c48c05a…` list.
- Corpus metadata: [`radio-acceptance.json`](../radio-acceptance.json) — expected format/source + device actual probe per entry, excluded/backups, playlist formats, `ua` fields for the two SomaFM entries; **16,818 B, sha256 `2465ff8ea52e0d93515139173cbfcfafed322c7b130191bb2f8e98eee9f90016`** (uiux34 update; previous 16,712 B / `07594254…`).
- Playlist-format fixtures: [`tests/fixtures/radio/README.md`](../tests/fixtures/radio/README.md) (M3U/PLS/XSPF/JSON + CC0 AlonDrilich M3U/PLS + derived plain text; ASX and hi5/RPyRadio are reference-only, not copied).
- Device evidence (git-ignored, on this workstation): `verification/radio-acceptance-20261220/report.md`, `results.json`, `replacements-results.json`, `candidates.json`, `replacements.json`, `hls-playlists.txt`, `wrapper-rthk1-m3u.txt`, `wrapper-soma-pls.txt`, `radio-probe-raw.tar.gz`, `radio_probe/`, `radio_extra/`, `probe_radio.py`, `probe_radio_extra.py`.

## 1. Purpose and scope

- Build a **stable acceptance corpus BEFORE app features**. Radio mode is now implemented in **uiux33** (PUBLISHED 2026-12-20T04:52:46Z; filename convention; [radio-mode.md](radio-mode.md)); it must accept this list, expose its groups, play every entry in the expected format, and survive normal navigation without crashing. uiux34 is PUBLISHED 2026-12-20T05:33:52Z (release 489738077; tag/main `bf35d68`; CI green at `bf35d68`: uiux34 run 50586560481, main run 50586558605); it updated the list (SomaFM UA override) and the media-title fallback; uiux34 Task-124 is PARTIAL — 23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values (`Dance Wave!`, `Unknown`); fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 device validation Task-128 is ALL PASS (see §4).
- **Canonical input for the first pass: M3U** (extended M3U; plain TXT line lists are the other canonical/simple input grammar — see the appendix for future adapters). The corpus deliberately spans the stream formats the player must handle.
- **Stream formats covered:** MP3; AAC-LC; AAC+ (HE-AAC); Ogg Vorbis; Opus (mono and stereo); FLAC (Ogg-FLAC and native FLAC); HLS with AAC-LC; HLS with HE-AAC (including HE-AACv2); M3U and PLS wrappers that resolve to MP3.
- **Not in scope for this corpus:** recording, EPG, station logos, playlist import beyond M3U/TXT. Radio mode UI (listening screen, now-playing/metadata, hints, cards, list wording) is implemented in **uiux33** — documented in [radio-mode.md](radio-mode.md); uiux34 (PUBLISHED 2026-12-20T05:33:52Z; release 489738077; tag/main `bf35d68`) adds the clean `Artist - Title` media-title rule and the two SomaFM UA overrides. The corpus itself adds no app code. The playlist-format appendix (§6) is research for future adapters, not a first-pass requirement.
- **`radio-stations.m3u` is the original candidate list and remains untracked/unchanged**; the acceptance list is separate and link-only. No stream audio, station logos or third-party code is copied. The full corpus is in [radio-acceptance.json](../radio-acceptance.json) and [radio-acceptance.m3u](../radio-acceptance.m3u).

## 2. Corpus summary — 23 entries / 9 groups

| Group | Count | Entry ids |
|---|---:|---|
| 验收·MP3 | 3 | `replay-news-zh-mp3`, `soma-groove-mp3`, `swr3-mp3` |
| 验收·AAC-LC | 2 | `fip-aac`, `rp-aac320` |
| 验收·AAC+ | 2 | `fox-aacplus`, `asiafm-hd` |
| 验收·Ogg Vorbis | 3 | `dancewave-ogg`, `lazaradio-ogg`, `chinese-music-world-ogg` |
| 验收·Opus | 2 | `dlf-opus`, `listenmoe-opus` |
| 验收·FLAC | 2 | `rp-mellow-flac`, `iradio-klasu-flac` |
| 验收·HLS-AAC-LC | 4 | `cnr1-hls`, `cnr3-music-hls`, `cri-world-hls`, `soma-groove-hls` |
| 验收·HLS-HE-AAC | 3 | `bbc-ws-hls`, `rtl-hls`, `henan-news-hls` |
| 验收·包装-M3U-PLS | 2 | `rthk1-m3u`, `soma-pls` |

**Group names are expected stream formats/wrappers** (`验收·…`); they are intentionally visible in the list so each acceptance item maps to what the player is expected to handle.

**Notable curation decisions**

- **Chinese replacements (6, clean PASS):** CNR-1 中国之声 HLS (AAC-LC 48 kHz stereo), CNR-3 音乐之声 HLS (AAC-LC), CRI 环球资讯 HLS (AAC-LC), Chinese Music World (Ogg Vorbis 64k), REPLAY NEWS 中文 (MP3 128k), AsiaFM HD 音樂臺 (HE-AAC 262k). They replaced qingting links that failed on device (see §5).
- **qingting excluded:** `cnr1-mp3` and `gdmusic-mp3` (`lhttp.qtfm.cn`) failed on device — TCP reached 123.60.16.94 but the TLS handshake stalled (`curl` HTTP 000 / SSL connection timeout; ffprobe connection timeout). Not a codec issue; they are not in the 23. One guessed SomaFM OGG URL (`soma-groove-ogg`) returned 404 and is also excluded.
- **Wrappers:** RTHK `live1.m3u` (27 B, bare URL) → **`https://stm.rthk.hk/radio1`** (MP3 32k / 22.05 kHz stereo); SomaFM PLS (4 MP3 mirrors) → first mirror **`https://ice4.somafm.com/groovesalad-128-mp3`** (MP3 128k / 44.1 kHz stereo). The player must resolve these wrappers; the actual probe is of the resolved target.
- **FLAC has two shapes:** `rp-mellow-flac` is **Ogg-FLAC** (ffprobe format `ogg`, codec `flac`), `iradio-klasu-flac` is **native FLAC** (`format flac`, codec `flac`).
- **Opus has two channel shapes:** `dlf-opus` is **mono** (1ch, 48 kHz, bitrate null); `listenmoe-opus` is **stereo** (2ch, 48 kHz, bitrate null).
- **HLS profile coverage:** AAC-LC for CNR-1, CNR-3, CRI and SomaFM; HE-AAC for BBC World Service; HE-AACv2 for RTL and 河南新闻广播. HLS bitrate is null where the media playlist has no BANDWIDTH; SomaFM HLS reports 127,919 bps and 河南 reports 63,839 bps.
- **AAC+ / HE-AAC:** `fox-aacplus` (`audio/aacp`, HE-AAC 64k), `asiafm-hd` (HE-AAC 262k) — AAC+ is reported as HE-AAC by ffprobe. Some AAC-LC/HE-AAC HLS entries report no stream bitrate; this is expected from media playlists without BANDWIDTH.

### Full per-entry table

Device actual is the authoritative handheld probe: ffprobe `format / codec / profile · sample rate · channels · bitrate`; `—` = not reported. URLs are stream/playlist links only — no audio was stored. `replacement` marks the six Chinese replacements.

| id | Group | Station | Expected | Device actual (format / codec / profile · rate · ch · bitrate) | URL | Source / provenance |
|---|---|---|---|---|---|---|
| `replay-news-zh-mp3` | 验收·MP3 | REPLAY NEWS 中文 | MP3 | mp3 / mp3 / — · 44100 Hz · 2ch · 128,000 bps | `https://replaynewszh.ice.infomaniak.ch/replaynewszh-128.mp3` | Radio Browser (country CN, codec MP3) / Radio Browser API — replacement |
| `soma-groove-mp3` | 验收·MP3 | SomaFM Groove Salad | MP3 | mp3 / mp3 / — · 44100 Hz · 2ch · 128,000 bps | `http://ice1.somafm.com/groovesalad-128-mp3` | SomaFM / existing radio-stations.m3u — **uiux34 UA `TernTV/1.0`** |
| `swr3-mp3` | 验收·MP3 | SWR3 | MP3 | mp3 / mp3 / — · 48000 Hz · 2ch · 128,000 bps | `https://liveradio.swr.de/sw282p3/swr3/play.mp3` | Radio Browser top MP3 |
| `fip-aac` | 验收·AAC-LC | FIP | AAC-LC | aac / aac / LC · 48000 Hz · 2ch · 194,577 bps | `https://icecast.radiofrance.fr/fip-hifi.aac?id=radiofrance` | Radio France Icecast / existing radio-stations.m3u |
| `rp-aac320` | 验收·AAC-LC | Radio Paradise Main Mix | AAC-LC | aac / aac / LC · 44100 Hz · 2ch · 319,947 bps | `http://stream-uk1.radioparadise.com/aac-320` | Radio Browser top AAC |
| `fox-aacplus` | 验收·AAC+ | Fox News Radio | AAC+ (HE-AAC) | aac / aac / HE-AAC · 44100 Hz · 2ch · 64,192 bps | `https://live.amperwave.net/direct/foxnewsradio-foxnewsradioaac-imc?source=fnr.web` | Radio Browser top AAC+ |
| `asiafm-hd` | 验收·AAC+ | AsiaFM HD 音樂臺 | AAC+ (HE-AAC) | aac / aac / HE-AAC · 48000 Hz · 2ch · 262,229 bps | `http://asiafm.hk:8000/asiahd` | Radio Browser (country CN/HK) / radio-playlists cn.m3u — replacement |
| `dancewave-ogg` | 验收·Ogg Vorbis | Dance Wave! | Ogg Vorbis | ogg / vorbis / — · 44100 Hz · 2ch · 160,000 bps | `https://dancewave.online/dance.ogg` | Radio Browser OGG |
| `lazaradio-ogg` | 验收·Ogg Vorbis | Laza Rádió | Ogg Vorbis | ogg / vorbis / — · 44100 Hz · 2ch · 320,000 bps | `http://stream.lazaradio.com:8100/live.ogg` | Radio Browser OGG |
| `chinese-music-world-ogg` | 验收·Ogg Vorbis | Chinese Music World | Ogg Vorbis | ogg / vorbis / — · 44100 Hz · 2ch · 64,000 bps | `http://radio.chinesemusicworld.com/chinesemusic.ogg` | Radio Browser (country CN) / radio-playlists cn.m3u — replacement |
| `dlf-opus` | 验收·Opus | Deutschlandfunk | Opus | ogg / opus / — · 48000 Hz · 1ch · — | `https://st01.sslstream.dlf.de/dlf/01/low/opus/stream.opus?aggregator=web` | Radio Browser OGG/Opus |
| `listenmoe-opus` | 验收·Opus | LISTEN.moe Jpop | Opus | ogg / opus / — · 48000 Hz · 2ch · — | `https://listen.moe/opus` | Radio Browser OGG/Opus |
| `rp-mellow-flac` | 验收·FLAC | Radio Paradise Mellow | FLAC (Ogg) | ogg / flac / — · 44100 Hz · 2ch · — | `http://stream.radioparadise.com/mellow-flac` | existing radio-stations.m3u |
| `iradio-klasu-flac` | 验收·FLAC | Rondo Classic Klasu | FLAC (native) | flac / flac / — · 44100 Hz · 2ch · — | `https://iradio.fi/klasu.flac` | Radio Browser FLAC |
| `cnr1-hls` | 验收·HLS-AAC-LC | CNR-1 中国之声 | HLS / AAC-LC | hls / aac / LC · 48000 Hz · 2ch · — | `http://ngcdn002.cnr.cn/live/zgzs/index.m3u8` | radio-playlists countries/cn.m3u (CNR official CDN) — replacement |
| `cnr3-music-hls` | 验收·HLS-AAC-LC | CNR-3 音乐之声 | HLS / AAC-LC | hls / aac / LC · 48000 Hz · 2ch · — | `https://ngcdn001.cnr.cn/live/yyzs/index.m3u8` | radio-playlists countries/cn.m3u (CNR official CDN) — replacement |
| `cri-world-hls` | 验收·HLS-AAC-LC | CRI 环球资讯 | HLS / AAC-LC | hls / aac / LC · 48000 Hz · 2ch · — | `http://sk.cri.cn/hxfh.m3u8` | Radio Browser (country CN) / radio-playlists cn.m3u — replacement |
| `soma-groove-hls` | 验收·HLS-AAC-LC | SomaFM Groove Salad HLS | HLS / AAC-LC | hls / aac / LC · 48000 Hz · 2ch · 127,919 bps | `https://hls.somafm.com/hls/groovesalad/128k/program.m3u8` | existing radio-stations.m3u |
| `bbc-ws-hls` | 验收·HLS-HE-AAC | BBC World Service | HLS / HE-AAC | hls / aac / HE-AAC · 48000 Hz · 2ch · — | `http://as-hls-ww-live.akamaized.net/pool_87948813/live/ww/bbc_world_service/bbc_world_service.isml/bbc_world_service-audio%3d96000.norewind.m3u8` | existing radio-stations.m3u |
| `rtl-hls` | 验收·HLS-HE-AAC | RTL | HLS / HE-AACv2 | hls / aac / HE-AACv2 · 48000 Hz · 2ch · — | `https://live.m6radio.quortex.io/webM89Hc99XApzgfhXNX8ASN5/grouprtl/national/short/audio-64000/index.m3u8` | Radio Browser hls=1 |
| `henan-news-hls` | 验收·HLS-HE-AAC | 河南新闻广播 | HLS / HE-AACv2 | hls / aac / HE-AACv2 · 44100 Hz · 2ch · 63,839 bps | `https://stream.hndt.com/live/xinwen/playlist.m3u8` | jiexiang-radio presets/china-radio.m3u |
| `rthk1-m3u` | 验收·包装-M3U-PLS | 香港电台第一台 | M3U → MP3 | mp3 / mp3 / — · 22050 Hz · 2ch · 32,000 bps | `http://rthk.hk/live1.m3u` | RTHK FAQ / existing radio-stations.m3u |
| `soma-pls` | 验收·包装-M3U-PLS | SomaFM Groove Salad PLS | PLS → MP3 | mp3 / mp3 / — · 44100 Hz · 2ch · 128,000 bps | `https://somafm.com/groovesalad.pls` | SomaFM official PLS — **uiux34 UA `TernTV/1.0`** |

Sources in the last column are the curation provenance (`radio-acceptance.json`): Radio Browser directory entries (public-domain metadata), existing `radio-stations.m3u`, SomaFM/RTHK official pages, `AlonDrilich/radio-playlists` (CC0 data) and `jiexiang-radio` presets (format reference/link-only).

## 3. Method and evidence

- **Curation:** 2026-12-20. The original candidate set was 26 URLs (24 PASS after device probing; 2 qingting failures); 7 of those PASSes are kept as backups (plus the resolved RTHK direct URL). **6 Chinese replacements** were probed 6/6 PASS. The curated list is **17 original PASS + 6 replacements = 23**, with backups kept out of the main list so navigation/count checks stay deterministic.
- **Host first pass:** host ffprobe was used for codec identification. Some `https://` URLs produced host-side TLS/CA errors (not a station failure). **The handheld device probe is authoritative.**
- **Device probe (2026-12-20 04:13–04:17 UTC; device local 2026-12-19 22:12–22:17 CST):** NGP45HT (RK3562); per id `curl -L -sS -A TernTV-radio-audit/1.0 --connect-timeout 6 --max-time 9` for HTTP status/content-type/final URL/bytes/time/redirects/remote IP; then bundled gate3a-mpv `ffprobe` (a3fb65c) with `LD_LIBRARY_PATH` and `-rw_timeout 10000000`, `timeout -k 2 18`, reading `format_name`, `codec_name`, `profile`, `sample_rate`, `channels`, `channel_layout`, `bit_rate`. Concurrency 5; read-only. Live streams naturally hit curl rc=28 after 9 s with HTTP 200 + bytes; PASS is based on real audio from ffprobe, not curl exit.
- **App unchanged by the probe:** ES remained active, the Tern mpv PID (4001057) was the same before and after, no app/settings/state files were written, and only `/tmp/radio_probe`, `/tmp/radio_extra` and network requests were used. The user was using the app during the window, so `watch_time` naturally grew from 302 s to 3490 s; hash differences were from that user activity, not probing.
- **Totals:** 24/26 original candidates PASS (2 qingting FAIL); 6/6 replacements PASS. **The 23 curated entries all PASS device ffprobe.** Wrappers were probed at their resolved targets (RTHK M3U and SomaFM PLS bodies saved as `wrapper-rthk1-m3u.txt`, `wrapper-soma-pls.txt`).
- **Evidence links/paths:** raw report `verification/radio-acceptance-20261220/report.md`; raw per-id results `results.json` (original 26), `replacements-results.json` (6); inputs `candidates.json`, `replacements.json`; HLS playlists `hls-playlists.txt`; raw probe archives `radio-probe-raw.tar.gz` with `radio_probe/ffprobe-*.json`, `radio_extra/ffprobe-*.json`; harness `probe_radio.py`, `probe_radio_extra.py`. **These are git-ignored workstation evidence, not tracked repo files.** Playlist-format captures: [tests/fixtures/radio/README.md](../tests/fixtures/radio/README.md) and [capture-metadata.json](../tests/fixtures/radio/capture-metadata.json).

## 4. Acceptance criteria and checklist

### App radio-mode run — uiux33 PARTIAL (Task-120)

**Evidence `verification/uiux33-update-20261220/report.md` (git-ignored). Overall PARTIAL — update/list/controls/TV regression PASS; 21/23 play; 2 SomaFM FAIL; metadata/waiting issue; state restored; uiux33 left in app/b.**

- **PASS:** clean uiux32→uiux33 update (app/b uiux33 seq33 `432d63e`; What's New 3 notes; update.json 971 B; no app.zip; state restored); `radio-acceptance.m3u` selected → 23 channels / 9 groups, `电台 · 第 1 / 9 组`, `A 收听`, `1 个播放地址`, no TV wording; SELECT `电台信息` exactly 音频/网速/缓冲; A pause/resume; B; ↑↓; Y; VOLUME 70→75→70; guovin_full `A 播放`/`N 线路` + CCTV-1 normal video; final state restored. 21/23 entries played audio with the full radio screen; `asiafm-hd` brief EOF auto-reconnect recovered; `rp-aac320` showed real ICY tracks.
- **FAIL (2) — SomaFM 403:** `soma-groove-mp3` and `soma-pls` got HTTP 403 from mpv because the app used default `Mozilla/5.0` (`custom_ua=false`); all 4 PLS mirrors also 403. curl/ffprobe with `TernTV/1.0` gets 200; SomaFM HLS PASS. → **uiux34 fix:** per-entry `#EXTVLCOPT:http-user-agent=TernTV/1.0` (+ JSON `ua`) for exactly these two entries.
- **Metadata/waiting issue:** only `rp-aac320` showed real ICY titles; the other 20 showed mpv media-title junk (`replaynewszh-128.mp3`, `play.mp3`, `fip-hifi.aac?id=radiofrance`, `Unknown`, `Dance Wave!`, `index.m3u8`, `radio1`, …); `等待曲目信息…` + `电台直播` never reached. → **uiux34 fix:** media-title fallback only for clean `Artist - Title`; junk shows `等待曲目信息…` + `电台直播`.
- **Limits:** physical buttons not re-pressed this run; multi-address/listen-only not exercised; the device ran the old 6,666 B list. **No full uiux33 radio-mode PASS; uiux34 Task-124 is also PARTIAL (23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values); fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 device validation Task-128 is ALL PASS (see §4).**

### App radio-mode run — uiux34 PARTIAL (Task-124)

**Evidence `verification/uiux34-update-20261220/report.md` (git-ignored). Overall PARTIAL — update/list PASS; SomaFM UA fix PASS; 23/23 audio loaded; controls/TV regression PASS; metadata 20/21 waiting + RP-AAC320 real ICY, but 2 junk titles remain; state restored; uiux34 left in app/a.**

- **Update/list PASS:** clean uiux33 app/b → uiux34 app/a (ready → 立即重启; app/a uiux34 seq34 `c770100`; What's New 3 notes; update.json 969 B; no app.zip; state restored); selected `radio-acceptance.m3u` → 23 channels / 9 groups; `电台 · 第 1 / 9 组`, `A 收听`, `1 个播放地址`.
- **SomaFM UA fix PASS:** `soma-groove-mp3` (`custom_ua=true`; user-agent `TernTV/1.0`; ice1 200; 230 ms) and `soma-pls` (`custom_ua=true`; 4-mirror redirect; 1080 ms) both load and show the radio screen — previously HTTP 403. **23/23 entries loaded audio:** 22 clean first pass; `asiafm-hd` flaky (stalls/EOF → fail at t10), PASS on retry 2 after reconnect (upstream intermittent). `rp-aac320` real ICY `Nick Drake - Fly`.
- **Metadata — PARTIAL FAIL (2 junk):** 20 of 21 screens showed `等待曲目信息…` + `电台直播`; `rp-aac320` real ICY. **`dancewave-ogg` showed `Dance Wave!`**, **`lazaradio-ogg` showed `Unknown`** — both from mpv `title` metadata bypassing the uiux34 media-title-only filter. → **uiux35 fix:** `radio_meta_candidate()` applies the junk/station-base-name guard to `icy-title`/`StreamTitle`/`title` too; `media-title` still requires clean `Artist - Title`.
- **Controls/TV regression PASS:** SELECT `电台信息` 3 rows; pause/resume; B; Y; VOLUME 70→75→70; guovin_full `A 播放`/`N 线路`; CCTV-1 normal video; final state restored (dos386, volume 70, iptv4_2, watch 3590 s; app/a uiux34, app/b uiux33, base uiux18). **No full uiux34 radio-mode PASS; uiux34 historical PARTIAL; fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 device validation Task-128 is ALL PASS.**

### App radio-mode run — uiux35 ALL PASS (Task-128)

**Evidence `verification/uiux35-update-20261220/report.md` (git-ignored). ALL core checks PASS — update PASS; `dancewave-ogg` and `lazaradio-ogg` show `等待曲目信息…` + `电台直播` (no `Dance Wave!` / `Unknown` as now-playing); `rp-aac320` still shows real ICY (`Tom Waits - Alice`); non-ICY SWR3/FIP/CNR-1/RTHK/SomaFM wait; SomaFM MP3 + PLS still play with UA `TernTV/1.0`; controls/TV spot PASS; state restored; uiux35 left in app/b.**

- **Update PASS (uiux34 app/a → uiux35 app/b):** About A → `available uiux35 bytes=3635556`; ready; RIGHT+A → restart; **app/b `tern-tv-beta-20270106-uiux35` seq35 commit `064b1ac`**; app/a stays uiux34; base uiux18. `07_whatsnew_uiux35_a.png`: `已更新到 Tern TV 2027.01.06 (uiux35)` with the 3 exact notes; marker `tern-tv-beta-20270106-uiux35`; A→list; About Y → `更新内容 · uiux35`. update.json **964 B `facf320d…aeb7`**; app/b/WHATS_NEW.json **964 B same sha**; app.zip absent; SOURCE uiux35 full; no parts/full/staged/gate3a.old; trial/bad/rolled/resume absent; lua_errors=0 hw_fallback=0 new_cmp=0.
- **Targeted metadata retest PASS:** selected updated `radio-acceptance.m3u` via START→节目源→R1→A (`23 channels / 9 groups`; `12_radio_list_initial_uiux35.png`). **`dancewave-ogg` (`16_dancewave_waiting.png`):** `正在播放` `等待曲目信息…` + `电台直播`; mpv still had `Title: Dance Wave!` at 00:07:37 — guard filters it; load 2080 ms. **`lazaradio-ogg` (`17_lazaradio_waiting.png`):** waiting + `电台直播`; mpv `Title: Unknown` at 00:07:54 filtered; load 700 ms. **`rp-aac320` (`15_rp_aac320_icy.png`):** real ICY **`Tom Waits - Alice`** (`icy-title`; 460 ms). **Non-ICY waiting verified:** SWR3 (1960 ms), FIP (1150 ms), CNR-1 HLS (1630 ms), RTHK M3U (4150 ms), SomaFM MP3/PLS — all waiting + `电台直播`; no filename, URL, `Unknown` or station name as now-playing.
- **SomaFM UA regression PASS:** `soma-groove-mp3` (`19_soma_mp3_ua.png`) `custom_ua=true`, `user-agent="TernTV/1.0"`, 220 ms; `soma-pls` (`20_soma_pls_ua.png`) same UA, mirror redirect, 1240 ms; both full radio screen + waiting, audio playing — previously-broken entries still PASS.
- **Controls/TV spot PASS:** RTHK SELECT → `电台信息` only 3 rows (`音频 MP3 32k`, `网速 4 KB/s`, `缓冲 15.2 秒`); A pause (`pause true`) → resume (`pause false`); B back; Y favorite adds `香港电台第一台 · M3U → MP3`, second Y removes (0 B); VOLUME uinput 70→75→70; guovin_full `1584 channels`, header `第 1 / 39 组` (no `电台`), footer `A 播放`, `5 线路`; CCTV-1 normal video (520 ms), no radio screen.
- **Final state PASS (baseline restored):** state hashes `8bdcece1…f0e0`, `7b768e16…2b2e`, `e3b0c442…`, `50e1af56…c00d`, `9e225af2…e4a5`; dos386, vol 70, source `iptv4_2.m3u`, app_update_check=0, watch 3590 s, favorites empty; WAV unchanged; ES active, brightness 204, no processes. app/b uiux35 seq35 `064b1ac`; app/a uiux34; base uiux18; update.json/WHATS_NEW 964 B `facf320d…`; marker uiux35; SOURCE uiux35 full; `radio-acceptance.m3u` 6,793 B `5a2520f5…`; backup `15a68231…7b61`; no repo/git edits.
- **Acceptance basis/limits:** Task-128 is a targeted metadata retest after the uiux35 update; the full 23-entry audio matrix basis is Task-124 (23/23 audio loaded: 22 clean first pass + `asiafm-hd` flaky → PASS retry 2 after reconnect). Task-128 rechecked 8 representative entries after the update and fresh launch. Combined with Task-124, ALL PASS; no open radio-mode acceptance item. Task-128 did not replay all 23; physical volume buttons were not re-pressed (user-confirmed earlier); listen-only/sleep timer was not re-exercised (unchanged path, existing tests + earlier UI regression).

**Baseline already established (stream level, 2026-12-20; all 23 URLs PASS via curl+ffprobe):**

- [x] 23/23 curated entries PASS from the handheld network via curl + bundled ffprobe; 6/6 replacements PASS.
- [x] Device probe left the app/state files unchanged; raw results and report archived (git-ignored).
- [x] qingting failures documented and excluded; backups documented below.
- [x] **uiux33 app run (Task-120) — PARTIAL:** 21/23 play; 2 SomaFM 403; metadata fallback issue; fixed in uiux34.
- [x] **uiux34 app run (Task-124) — PARTIAL:** 23/23 audio loaded; SomaFM UA PASS; 2 metadata junk values (`Dance Wave!`, `Unknown`) from metadata `title`; fixed in uiux35.
- [x] **uiux35 app run (Task-128) — ALL PASS:** update uiux34→uiux35 PASS; metadata waiting/ICY PASS; SomaFM UA PASS; controls/TV spot PASS; state restored; uiux35 left in app/b. **No open radio-mode acceptance item.**
- [x] **uiux36 AUDIT-8 device validation (Task-136) — PASS (with limits):** V3/V4/V5/V6/V8 PASS; V7 harness-only (no GBK station); buffering harness-only; V6 one wipe frame sampled; spot ICY/SomaFM PASS; state restored; no open fixed-item failures.

**Radio-mode acceptance checklist for uiux35 — ALL PASS (Task-128 targeted retest + Task-124 full 23-entry matrix; evidence noted):**

- [x] Add `radio-acceptance.m3u` as a source via 节目源 / 添加节目源 (or select the local path), alongside the existing source; original `radio-stations.m3u` is untouched. — **Task-128:** selected updated list via START→节目源→R1→A; `radio-stations.m3u` untouched/untracked.
- [x] The source appears in 节目源 with a sensible name; it contains **23 entries** and **9 groups**; no parse error/crash; Chinese names/group labels render; order matches the list; group membership matches §2. — **Task-128:** 23 channels / 9 groups; `12_radio_list_initial_uiux35.png`; **Task-124** matrix over all 9 groups.
- [x] Selecting every entry starts audible playback within a reasonable buffering window; MP3, AAC-LC, AAC+, Vorbis, Opus (mono/stereo), FLAC (Ogg and native), all HLS categories, and both M3U/PLS wrappers play. — **Task-124:** 23/23 audio loaded (22 clean first pass; `asiafm-hd` flaky → PASS retry 2 after reconnect); **Task-128:** targeted recheck of SWR3/FIP/CNR-1/RTHK/SomaFM MP3+PLS/dancewave/lazaradio/rp-aac320 after update.
- [x] The expected format labels from §2 are shown/available (or can be confirmed from diagnostics/logs); qingting URLs are absent; wrapper entries resolve to MP3; no false codec labels. — **Task-124** matrix across all 9 format groups + probe/log baseline; **Task-128** RTHK/SomaFM wrappers (`M3U`/`PLS`) and CNR-1 HLS play; qingting excluded.
- [x] No crash or parse failure while switching groups, scrolling, playing HLS, playing Opus/FLAC, or after a stream ends/errors; graceful error for an unavailable stream; selecting another entry recovers. — **Task-124** full 23-entry matrix + asiafm reconnect/retry; **Task-128** targeted HLS/wrapper playback and no crash.
- [x] **B** returns from the radio/audio screen to the list/menu; source switching and back navigation keep focus; no stuck modal. — **Task-128:** B back to list; source switch to guovin_full and back; no stuck modal.
- [x] **Volume keys** (VOLUME_UP/DOWN, hardware/uinput and physical where available) change the radio audio level as expected; mute/volume state and OSD behave; no unbound-key warnings. — **Task-128:** uinput VOLUME 70→75→70, no unbound warnings; physical buttons user-confirmed earlier (not re-pressed this run).
- [x] **Listen-only / sleep timer** still behaves (radio is audio-only); background/return behavior is sane; watch-time/listening behavior is understood and does not corrupt TV watch stats. — unchanged path; existing unit/UI tests + earlier UI regression; **not re-exercised in Task-128** (watch state restored to 3590 s).
- [x] Existing TV path still works after using radio: returning to a channel plays video, exit/goodbye/restart behave, state/settings survive; no unintended settings writes. — **Task-128:** guovin_full `第 1 / 39 组`, `A 播放`, `5 线路`; CCTV-1 normal video; state restored; no settings writes.
- [x] Repeat the per-entry play check at least once after a fresh app launch and once after switching away/back (source caching/restart robustness). — **Task-124** full matrix after update/fresh launch; **Task-128** targeted recheck after update/fresh launch and after source switching (radio ↔ guovin_full).

**Per-entry play checklist — ticked after audible playback (Task-124 full 23/23 matrix; Task-128 targeted metadata/SomaFM recheck):**

- [x] 验收·MP3: `replay-news-zh-mp3`, `soma-groove-mp3`, `swr3-mp3`
- [x] 验收·AAC-LC: `fip-aac`, `rp-aac320`
- [x] 验收·AAC+: `fox-aacplus`, `asiafm-hd`
- [x] 验收·Ogg Vorbis: `dancewave-ogg`, `lazaradio-ogg`, `chinese-music-world-ogg`
- [x] 验收·Opus: `dlf-opus`, `listenmoe-opus`
- [x] 验收·FLAC: `rp-mellow-flac`, `iradio-klasu-flac`
- [x] 验收·HLS-AAC-LC: `cnr1-hls`, `cnr3-music-hls`, `cri-world-hls`, `soma-groove-hls`
- [x] 验收·HLS-HE-AAC: `bbc-ws-hls`, `rtl-hls`, `henan-news-hls`
- [x] 验收·包装-M3U-PLS: `rthk1-m3u`, `soma-pls`

### AUDIT-8 note — uiux36 PUBLISHED 2026-12-20T06:55:43Z (release 489780871; tag/main `5f7e1d0`; build `6456121`) — device validation PASS Task-136 (limits noted)

**AUDIT-8 audited uiux33** (not uiux36); the mapping is in [audit8-remediation.md](audit8-remediation.md). V1 was resolved by LF fixtures; **V2 was fixed in uiux34/uiux35 and confirmed on device by uiux35 Task-128**; uiux36 fixes **V3–V7, V8 easy items and hygiene**. Radio acceptance implications:

- **V4 — pause/buffering in place:** `● ON AIR` swaps to dim `Ⅱ 已暂停`, buffering `● 缓冲中`; bars flat/dim paused/buffering and step at 1 Hz on air; TV pause card not drawn in radio; single-address radio buffering no card (multi keeps swap card); `电台信息` moved to x=24 y=518 (y=480 with sleep timer), clear of ON AIR; modern + retro. Unit coverage `tests/test_radio_wording.py::TestRadioPauseBuffering` (6). **Device PASS Task-136 (retro dos386 + modern; buffering harness-only).**
- **V5 — radio wording:** list footer `X 地址`; picker `播放地址 — …` / `N 个地址` / `地址 N` / `Y 测速` / `SELECT 隐藏地址` / `A 收听此地址`; quit `今天听了 …` / `继续听`; About `收听：…`; settings maintenance `已隐藏地址` / `清除记忆地址` + hidden-address screen/toasts/confirm/switch-address/empty state; TV wording unchanged. Unit coverage `TestRadioWordingV5` (12). **Device PASS Task-136 (radio vs TV wording).**
- **V6 — DOS 386 goodbye wipes the real list:** captured 512×384 retro list canvas (current scroll position) replaces the fake 频道 01–15 list; fake only as fallback with no capture. Unit coverage `TestDosRealListWipe` (2). **Device PASS Task-136 (one wipe frame sampled; real-list identity proven by footer/no fake rows).**
- **V7 — UTF-8 guard:** invalid UTF-8 (e.g. GBK) metadata/media-title → `等待曲目信息…` + `电台直播`, logged once per station; valid CJK/emoji unaffected; GBK decoding deferred. Unit coverage `TestUtf8Guards` (4) + `test_audit8_regressions.py::TestAudit8V7Utf8` (2). **Device harness-only — no GBK station in corpus; not device-tested.**
- **V8 — easy fixed / design deferred:** `vid=no` for radio + listen-only, TV auto; **deferred:** auto-dim/screen-off, one-press sleep timer, per-playback audio-only detection (filename rule stays), 20 px retro hint shortening (remains 18 px).
- **History:** uiux33 Task-120 PARTIAL (21/23 play; SomaFM 403; metadata junk) → uiux34 Task-124 PARTIAL (23/23 audio loaded; SomaFM UA PASS; 2 metadata junk) → uiux35 Task-128 **ALL PASS** (metadata waiting/ICY, SomaFM UA, controls/TV, state restored). **uiux36 device validation Task-136 PASS — in-scope V3/V4/V5/V6/V8 PASS, with limits: V7 invalid-UTF-8 harness-only (no GBK station in corpus), buffering harness-only (device-hard), V6 one intermediate wipe frame sampled; no open fixed-item failures; V8 four design items remain deferred.** Checklist below remains the uiux35 ALL PASS record; the uiux36 AUDIT-8 validation is documented in its own section below.

### App radio-mode run — uiux36 AUDIT-8 device validation PASS (Task-136; limits)

**Evidence `verification/uiux36-update-20261220/report.md` (git-ignored). Overall: Update PASS; in-scope V3, V4, V5, V6 and V8 PASS; spot ICY + SomaFM PASS; state restored; uiux36 left in app/a. Limits: V7 invalid UTF-8 harness-only (no real GBK station in corpus), buffering harness-only (single-address buffering is device-hard), V6 one intermediate wipe frame sampled (rows already black; real-list identity proven by radio footer and absence of fake rows).**

- **Update PASS:** uiux35 app/b → uiux36 app/a; app/a seq36 commit `6456121`; app/b uiux35; base uiux18; What's New `已更新到 Tern TV 2027.01.07 (uiux36)` 3 notes incl. scoped old-updater line; update.json/app/a WHATS_NEW **999 B `d02ad1c1…`**; no app.zip; SOURCE uiux36 full; lua_errors=0 hw_fallback=0 new_cmp=0.
- **V3 PASS:** dummy `gate3a-mpv.new/.staged` + `SOURCE-full.staged` cleaned at boot (`leftover staged bundle cleanup OK`); real bundle `e02791f8…` / 15 files intact; no `.ready`; app boots TV list.
- **V4 PASS (retro dos386 + modern):** radio `电台信息` lower-left, 3 rows only, does not cover ON AIR; pause → `Ⅱ 已暂停` dim in place, no centred card, station+track visible, bars flat (`pause true`); resume → `● ON AIR`, bars restored (`pause false`). **Buffering harness-only** — not device-tested (device-hard; not a failure).
- **V5 PASS (radio vs TV unchanged):** radio list `A 收听 X 地址` / `1 个播放地址`; picker `播放地址 — REPLAY NEWS 中文 · MP3` / `1 个地址` / `地址 1` / `A 收听此地址 Y 测速 SELECT 隐藏地址`; quit `今天听了不到 1 分钟` / `继续听`; About `收听:`; maintenance `清除记忆地址` / `已隐藏地址 0 个`; hidden `已隐藏地址` / `没有已隐藏的地址`. TV: `A 播放 X 线路` / `5 条线路`; picker `线路选择 — CCTV-1` / `线路 5 · 0.1 秒 · 最快` / `A 播放此线路 Y 测线 SELECT 隐藏线路`; About `观看:`; quit `今天看了 1 分钟` / `继续看`; CCTV-1 video normal.
- **V6 PASS (sampling limit):** 34 recorded quit frames; wipe frame `f_005` (sha `c06e5cb4…`) shows the **real radio footer `A 收听 X 地址 Y 收藏 …`** + radios mascot, **no fake `频道 04…15` / `A 播放`**; rows already black in that frame; next unique frame `f_015` (sha `240a26ee…`) is terminal `Saving settings … OK`; EXIT rc=0. **One distinct intermediate wipe state sampled**; real-list identity proven by radio footer + absence of fake rows; exact 100/200 ms progressive heights not sampled; no fake-list frame seen.
- **V7 — harness-only:** no real GBK station in the acceptance corpus → invalid-UTF-8 waiting/log-once not device-tested; covered by `TestUtf8Guards` (4) + `TestAudit8V7Utf8` (2). Not a failure; noted as a limit.
- **V8 PASS:** radio launcher `vid="no"` + audio + ICY `Queens of the Stone Age - Insignificant Other`; TV `vid="auto"` + `● Video --vid=1 (h264 [High] 1280x720 30 fps)` + CCTV-1 video. **V8 deferred items remain deferred** (auto-dim/screen-off, one-press sleep timer, per-playback audio-only detection, 20 px retro hint).
- **Spot ICY / SomaFM PASS:** RP-AAC320 ICY `Queens of the Stone Age - Insignificant Other` on retro + modern; `soma-groove-mp3` + `soma-pls` still play (`custom_ua=true`, `TernTV/1.0`; PLS `play-to-loaded 1050 ms`) and show waiting.
- **Final state PASS:** state hashes `8bdcece1…f0e0`, `7b768e16…2b2e`, `e3b0c442…`, `50e1af56…c00d`, `9e225af2…e4a5`; dos386, volume 70, source `iptv4_2.m3u`, app_update_check=0, watch 3590 s, favorites empty; WAV unchanged; ES active, brightness 204, no Tern/mpv/gptokeyb; app/a uiux36, app/b uiux35, base uiux18; update.json/WHATS_NEW 999 B `d02ad1c1…`; marker uiux36; SOURCE uiux36 full; `radio-acceptance.m3u` 6,793 B `5a2520f5…`; real bundle `e02791f8…` / 15 files; backup `65668fad…3ac2`; no repo/git edits.
- **Disposition:** in-scope **V3/V4/V5/V6/V8 PASS**; **V7 harness-only**; buffering harness-only; V6 one-frame sample; **no open fixed-item failures**; V8's four design items remain explicitly deferred. **uiux35 Task-128 ALL PASS is retained as the prior radio-mode acceptance record.**

**Implemented in uiux33 (see [radio-mode.md](radio-mode.md); PUBLISHED 2026-12-20T04:52:46Z; device validation PARTIAL Task-120; fixed in uiux34 PUBLISHED 2026-12-20T05:33:52Z; uiux34 Task-124 PARTIAL — fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 device validation Task-128 ALL PASS):** dedicated full-screen radio listening screen with station name, ON AIR, `正在播放` and now-playing metadata; waiting fallback; radio list wording; radio hints/cards; radio `电台信息` card; five themes; `曲` glyph. **Not claimed / later:** a station logo or cover-art pipeline (none; no image fetching), lyrics, seek/live recording, separate radio history, explicit radio toggle/source type, playlist adapters beyond M3U/TXT, metadata/language beyond what the stream supplies, and a separate radio sleep/background model. Radio mode reuses the existing listen-only/sleep/volume/pause overlays. The checklist above is the minimum acceptance gate.

## 5. Excluded candidates and backups

### Excluded (3) — not in `radio-acceptance.m3u`

| id | Station | Expected | URL | Reason |
|---|---|---|---|---|
| `cnr1-mp3` | CNR-1 中国之声 (qingting) | MP3 | `https://lhttp.qtfm.cn/live/15318317/64k.mp3` | Device: TCP connects to 123.60.16.94 but TLS handshake stalls (curl SSL connection timeout, HTTP 000; ffprobe connection timed out). |
| `gdmusic-mp3` | 广东音乐之声 (qingting) | MP3 | `https://lhttp.qtfm.cn/live/1260/64k.mp3` | Device: same qingting TLS timeout. Replaced by official CNR HLS and other Chinese sources. |
| `soma-groove-ogg` | SomaFM Groove Salad OGG (guessed URL) | Ogg Vorbis | `https://ice1.somafm.com/groovesalad-128-ogg` | 404 Not Found; SomaFM PLS lists MP3 mirrors only. Use Dance Wave!/Laza/Chinese Music World for Vorbis. |

`cnr1-mp3` / `gdmusic-mp3` are the qingting links: TCP connects to `123.60.16.94` but TLS handshake stalls on device (curl SSL connection timeout, HTTP 000; ffprobe connection timed out; plain HTTP was slow/marginal). Not included; replaced by the official CNR HLS / CRI / other Chinese entries above.

### Backups (8) — probed PASS, kept out of the main list

| id | Station | Expected | URL | Probe | Status |
|---|---|---|---|---|---|
| `rp-mp3` | Radio Paradise | MP3 | `https://stream.radioparadise.com/mp3-128` | mp3 44100Hz 128k 2ch | PASS (not in main list; existing radio-stations.m3u has it) |
| `franceinfo-aac` | France Info | AAC-LC | `http://icecast.radiofrance.fr/franceinfo-hifi.aac` | aac LC 48000Hz ~195k 2ch | PASS backup |
| `superfm-aacplus` | Süper FM | AAC+ | `http://27743.live.streamtheworld.com/SUPER_FMAAC_SC` | aac HE-AAC 44100Hz ~65k 2ch | PASS backup |
| `radio1rock-ogg` | Radio 1 Rock | Ogg Vorbis | `http://stream.metacast.eu/radio1rock.ogg` | vorbis 44100Hz 96k 2ch | PASS backup |
| `nightwave-opus` | Nightwave Plaza Opus | Opus | `http://radio.plaza.one/opus` | opus 48000Hz 2ch | PASS backup |
| `rp-rock-flac` | Radio Paradise Rock Mix | FLAC | `https://stream.radioparadise.com/rock-flac` | flac 44100Hz 2ch (Ogg) | PASS backup |
| `cri-hls` | CRI中文环球广播 | HLS/AAC-LC | `http://sk.cri.cn/hyhq.m3u8` | hls aac LC 48000Hz 2ch | PASS backup; existing list |
| `rthk1-direct` | RTHK Radio 1 direct | MP3 | `https://stm.rthk.hk/radio1` | mp3 22050Hz 32k 2ch | PASS (resolved target of the M3U wrapper) |

Backups are useful alternates if a main-list entry changes/goes offline. Statuses above are from the device probe: `rp-mp3` and `cri-hls` are also in the existing `radio-stations.m3u`; `rthk1-direct` is the resolved target of the RTHK M3U wrapper (`https://stm.rthk.hk/radio1`) and is not a separate main-list entry. All eight were probed PASS on 2026-12-20.
## 6. Playlist / source format appendix (future adapters; not required for the first radio-mode pass)

This section records playlist-format research done on 2026-12-20 so future adapters can be implemented from evidence instead of guesses. **The first radio-mode pass only needs the canonical M3U corpus and plain TXT line lists; none of the adapters below are required to pass the 23-entry acceptance list.** Fixtures are copied under [`tests/fixtures/radio/`](../tests/fixtures/radio/README.md); research notes and raw captures are in `.tools/tmp/radio_playlist_research.md` and `.tools/tmp/radio-fixtures/` (workstation evidence, not tracked).

### Radio Browser exports

Probe: 2026-12-20 **04:15:42 UTC**, User-Agent `TernTV-radio-research/0.1 (local acceptance research)`, mirror `https://de1.api.radio-browser.info`; same three MP3 stations for every export, query `/stations/search?codec=MP3&limit=3&hidebroken=true`. **M3U, PLS, XSPF and JSON all returned HTTP 200** with distinct content types and 3 entries each; **`/asx/` returned HTTP 406 with an empty body — it is not an export.**

| Export | HTTP | Content-Type | Bytes | Fixture (copied, tracked) |
|---|---:|---|---:|---|
| `/m3u/` | 200 | `audio/mpegurl` | 425 | [`radio-browser-m3u-limit3.m3u`](../tests/fixtures/radio/radio-browser-m3u-limit3.m3u) |
| `/pls/` | 200 | `audio/x-scpls` | 288 | [`radio-browser-pls-limit3.pls`](../tests/fixtures/radio/radio-browser-pls-limit3.pls) |
| `/xspf/` | 200 | `application/xspf+xml` | 1,008 | [`radio-browser-xspf-limit3.xspf`](../tests/fixtures/radio/radio-browser-xspf-limit3.xspf) |
| `/json/` | 200 | `application/json` | 3,532 | [`radio-browser-json-limit3.json`](../tests/fixtures/radio/radio-browser-json-limit3.json) |
| `/asx/` | 406 | — | 0 | — not an export; nothing copied |

Observed shapes and cautions (from the fixtures):

- **M3U** is CRLF extended M3U; `#EXTINF:1,<TAB>Name` (duration 1, name has a leading tab), unknown `#RADIOBROWSERUUID:` comment lines, and one URL is itself a `.pls` (nested-playlist caution). A URL contains a semicolon path (`/;listen.mp3`) — do not treat `;` as a query separator. Support HLS `.m3u8` URLs as entries.
- **PLS** is CRLF `[playlist]`, `NumberOfEntries=3`, `TitleN`/`FileN` pairs with no `LengthN`; one `FileN` points at a `.pls`. Keys should be case-insensitive; use numeric suffix order; ignore `LengthN`/ordering assumptions.
- **XSPF** is XML with 3 `<track>`; `<title>` has a leading tab, `<image>` can be empty, `</identifier>`/`</track>` can be concatenated; unescape XML entities and use the first http(s) `<location>`.
- **JSON** is a **top-level array** of 3 station objects (37 fields); prefer `url_resolved` over `url`, trim names, keep `favicon`/`group`/`codec`/`hls`/`country` where useful. Note the jiexiang parser bug below (only `{` objects accepted).
- Radio Browser static exports and live data can change; `hidebroken=true` only reflects the last check. Use a descriptive UA, do not hard-code `de1` (read `/json/servers` for mirrors), and do not crawl the API host (its `robots.txt` disallows `/`).

### AlonDrilich/radio-playlists (CC0 fixtures, real-world M3U + PLS)

- Snapshot: **main `eedd3c4c2934623d577865780b4e03685dbad8d3`**, 2026-12-14T20:17:12Z ("Weekly playlist update 2026-12-14"); README reports **68,082** working, de-duplicated stations, **185 country + 60 genre** playlists + top-500, rebuilt weekly.
- Licence: **MIT code** (`LICENSE`, (c) 2026 Alon Drilich / 72FM; scripts/.github) and **CC0 1.0 Universal generated data** (`LICENSE-DATA`: countries/, genres/, top/, index.json, generated README tables). GitHub's API licence field says "Other/NOASSERTION" because of the two files — rely on the repository licence files. Streams/names/logos remain the stations' property.
- Copied fixtures: [`alondrilich-hk.m3u`](../tests/fixtures/radio/alondrilich-hk.m3u) (69 entries; extended M3U UTF-8, HLS + MP3, `tvg-logo`/`group-title`/`radio="true"`, a 72FM comment line, `#EXTINF:-1`), [`alondrilich-cn.m3u`](../tests/fixtures/radio/alondrilich-cn.m3u) (300 entries), [`alondrilich-hk-radio_pls.txt`](../tests/fixtures/radio/alondrilich-hk-radio_pls.txt) (PLS, 24 entries; `LengthN=-1`, `Version=2`).
- Format cautions: the `garrys-mod/<country>-radio_pls.txt` PLS shape includes `LengthN` and `Version=2`; `farming-simulator/.../streamingInternetRadios.xml` is a **custom game XML, not XSPF**; `ets2/.../live_streams.sii` is custom SII; the repo has no XSPF, ASX, JSON-playlist or plain-text playlists. Some URLs are HLS or nested playlists; unknown `#` lines and duplicate groups must be tolerated.

### Real ASX and other plain-text references (reference only — not copied)

- **ASX:** `http://www.raadio7.ee/raadio7.asx` — HTTP 200, `video/x-ms-asf`, ASX 3.0, 1,140 B, **Latin-1/Windows-1252 bytes** (not UTF-8), Last-Modified 2015; two `<entry>` blocks each with `mms://` and `http://` refs. An adapter should pick the first **http(s)** ref per entry, skip `mms://`, fall back to Latin-1 if UTF-8 decoding fails, and never fall back to every `href` (Banner/MoreInfo links). Playlist content copyright **MTÜ Raadio 7**; **not copied** to the repo — reference URL only; parser evidence only, do not ship/redistribute.
- **hi5/RPyRadio `stations.txt`:** `https://raw.githubusercontent.com/hi5/RPyRadio/master/stations.txt` — 127 B, tab-separated `No Name<TAB>url`, UTF-8; **no explicit licence** (GitHub API licence null, README has none) — **not copied**; reference only. Note this tab-separated grammar is not the same as `name,url`.
- **gaotianliuyun/gao `radio.txt`:** real comma-separated country list with `#genre#` headers; **no licence** (GitHub API null) — observed only, **not copied**; useful as a robustness case.
- **Plain text (HiBy-style):** UTF-8, one station per line, `name,url` (manual examples may have a space after the comma) or a bare URL; `#` comments/blank lines skipped. The derived fixture [`plain-text-radio-browser-limit3.txt`](../tests/fixtures/radio/plain-text-radio-browser-limit3.txt) (532 B) uses the same three public-domain Radio Browser stations: two `name,url` lines (no space) plus one bare-URL line and `#` comments. It is a proposed acceptance fixture, not captured verbatim from an external list.

### jiexiang-radio (format evidence only — do not copy code/presets)

- Snapshot **main `7c65a2aace3293176970314e822a2941f65f498c`**, 2026-09-27. README and `package.json` say MIT, but there is **no LICENSE file**, no copyright holder/year, and GitHub API licence is **null**. Do not copy its code or presets into Tern TV without an independent licence decision. Its `presets/` has only four `.m3u` files (`china-radio.m3u` 102, `fm-radio.m3u` 386, `jiexiang-radio.m3u` 536, `qingting-radio.m3u` 17) plus `logo-index.json`; no PLS/XSPF/ASX/JSON playlist samples and no tests.
- README claims M3U/M3U8/PLS/ASX/XSPF/JSON/plain-line support and `server.js` has parsers for all six. It is useful as **format/parser evidence only**: its dispatcher checks only `{` for JSON, so a **top-level JSON array (Radio Browser `/json` export) parses as 0 items** while `{"stations":[...]}` gives 3; its ASX parser takes the first `<ref>` and lets `mms://` through; its plain-line parser rejects a space after the comma; it sends a Chrome UA to Radio Browser and hard-codes six mirrors. Fixture parser results (jiexiang): M3U 3, PLS 3, XSPF 3, JSON **0**, ASX 2 (mms + http), plain derived 3, hi5 tab-separated 0, AlonDrilich hk 69, hk PLS 24.

### Adapter acceptance recommendations (for a later pass)

1. **Sniff by content, not extension**: `[playlist]` → PLS; leading XML (`<?xml`/`<playlist`/`<asx`) → XSPF/ASX (ASX only on `<asx`); leading `{` **or `[`** → JSON; `#EXTM3U`/`#EXTINF` → M3U; otherwise plain lines. Accept both JSON arrays and `{stations:[...]}`.
2. Tolerate CRLF/BOM/blank lines; ignore unknown `#` lines; parse `#EXTINF` attributes (`tvg-logo`, `group-title`, `radio="true"`), duration -1 or 1, names with leading tabs; allow `.m3u8`/HLS URLs and nested playlists (one level).
3. PLS case-insensitive keys; `FileN`/`TitleN` numeric order; ignore `LengthN`/order; accept `Version=2` or none; only http(s) after resolution.
4. XSPF: namespace-aware XML; first http(s) `<location>`; optional `<title>`/`<image>`/`<identifier>`; unescape entities; ignore empty images.
5. ASX: multiple entries/refs; first http(s) ref, skip `mms://`; Latin-1 fallback; no every-`href` fallback; ASX is legacy/low priority and has no Radio Browser export.
6. JSON: array or `{stations:[...]}`; prefer `url_resolved`; trim names; tolerate missing fields; validate strings; large arrays need a cap.
7. Plain text: bare URL or `name,url` (decide whether optional whitespace after comma is supported — HiBy examples have it); skip `#` comments/blank/invalid lines; tab-separated RPyRadio-style lists are not this grammar.
8. Universal: only http/https for playback (reject `mms`, `javascript`, `file`); resolve relative URLs against playlist base; cap file size/entry count; handle UTF-8 BOM/invalid bytes; never assume a playlist URL is direct audio. **Fixtures test parser shape only — no stream was played and codecs were not matrix-tested in this research.**

## 7. Licences and provenance

- **Radio Browser** — https://www.radio-browser.info/ — the operator states the collected station metadata (names, tags, stream links, homepage, language, country) is **public domain**; the directory's server software is open source, but **streams, logos and programme content remain the stations' property**. API docs require a descriptive User-Agent (AppName/version); its `robots.txt` disallows crawlers on the API host — use the documented JSON/export API from an app, not scraping. Do not hard-code a single mirror; `/json/servers` listed `de1` and `fi1` at capture. No streams were stored or redistributed.
- **AlonDrilich/radio-playlists** — https://github.com/AlonDrilich/radio-playlists — snapshot main `eedd3c4` (2026-12-14): **MIT code** (`LICENSE`, (c) 2026 Alon Drilich / 72FM) and **CC0 1.0 Universal generated data** (`LICENSE-DATA`). README reports 68,082 stations, 185 country + 60 genre playlists, rebuild every Monday. Only the CC0 playlist data was copied as fixtures; no code copied; audio/logos remain stations'.
- **jiexiang-radio** — https://github.com/haonanren118/jiexiang-radio — main `7c65a2a` (2026-09-27): README/package.json say **MIT only**; no LICENSE file, no copyright holder, GitHub API licence **null**. **No code or presets copied**; used only as format/parser evidence (and its JSON-array bug is recorded above).
- **raadio7.ee ASX** — public playlist, copyright **MTÜ Raadio 7** / station content; fetched only as parser evidence; **not copied**; reference URL only.
- **hi5/RPyRadio** and **gaotianliuyun/gao** — no explicit licence (GitHub API null); observed/reference only, **not copied**.
- **Acceptance list and streams:** `radio-acceptance.m3u` / `.json` are link-only; **no audio, station logos or programme content is copied into the repo**, and the stream/name/logo rights stay with their broadcasters. The corpus and fixtures are not shipped in release zips; docs and tests are repo-only.

## 8. How to use the corpus on device

1. **File:** the curated list is deployed at `/storage/roms/TV/radio-acceptance.m3u` (**6,793 B; sha256 `5a2520f59d60a272dea82426d3ecb693bec2ce78b602257dbe89885c859ab25f`**; same as repo `radio-acceptance.m3u`; uiux33 device run used the old 6,666 B / `0c48c05a…` list). SomaFM MP3 and PLS entries carry `#EXTVLCOPT:http-user-agent=TernTV/1.0`. Verify with `sha256sum /storage/roms/TV/radio-acceptance.m3u` before testing. The original `/storage/roms/TV/radio-stations.m3u` and `radio-stations.m3u` in the repo remain untouched; do not overwrite them with this list.
2. **Add/select it:** open Tern TV → **节目源** → **添加节目源** → local path `/storage/roms/TV/radio-acceptance.m3u` (or the on-screen equivalent) → confirm/use. In uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`) radio mode (uiux34 previous; device PARTIAL Task-124; **uiux35 Task-128 ALL PASS**), choosing this radio-named source enters the full-screen listening view (source filename contains `radio`; see [radio-mode.md](radio-mode.md)). **uiux35 device validation Task-128 ALL PASS — no open radio-mode acceptance item.**
3. **Check counts:** one source, **23 entries**, **9 groups** with names `验收·MP3` / `验收·AAC-LC` / `验收·AAC+` / `验收·Ogg Vorbis` / `验收·Opus` / `验收·FLAC` / `验收·HLS-AAC-LC` / `验收·HLS-HE-AAC` / `验收·包装-M3U-PLS`; channel names and Chinese labels render; order matches the list.
4. **Test each entry:** select a group then an entry; wait for buffering; confirm audible audio and the expected format from §2 (developer: logs/diagnostics or a parallel ffprobe on the same handheld network). Tick the per-entry checklist in §4. For HLS entries allow playlist/segment fetch time; for RTHK/SomaFM wrappers confirm the resolved target plays. Record id, timestamp, result and any error; do not mark a failed URL as PASS because it passed on 2026-12-20 — streams can move.
5. **Probe from the handheld (if reproducing):** the probe harness and raw evidence are in `verification/radio-acceptance-20261220/`: `probe_radio.py` / `probe_radio_extra.py`, `results.json` / `replacements-results.json`, `report.md`, `radio-probe-raw.tar.gz` (git-ignored). `curl` streams hit rc=28 by design after the timeout; PASS is based on real ffprobe audio (`format_name`, `codec_name`, `profile`, `sample_rate`, `channels`, `bit_rate`), not curl exit.
6. **With uiux36 radio mode (PUBLISHED 2026-12-20T06:55:43Z — device validation Task-136 PASS with limits; uiux35 Task-128 ALL PASS was the prior pass; repeat if reproducing):** from a fresh launch, confirm `dancewave-ogg` + `lazaradio-ogg` show `等待曲目信息…` + `电台直播` (metadata junk guard), real ICY still shows `Artist - Title`, SomaFM MP3/PLS still play with UA; exercise B/back, `↑↓`/`L1/R1` 换台, `←→`/`X` 换地址 (multi-address only), volume keys, listen-only/sleep, switch away/back, and return to TV; record evidence in the change/release record. **Until that run, the only claim is: 23/23 curated stream URLs PASS the 2026-12-20 ffprobe probe; uiux33 app run is PARTIAL (21/23 play; 2 SomaFM 403; metadata fallback issue); uiux34 is PUBLISHED, Task-124 PARTIAL — 23/23 audio loaded, SomaFM UA PASS, 2 metadata junk values (`Dance Wave!`, `Unknown`); fixed in uiux35 PUBLISHED 2026-12-20T05:58:25Z (release 489750480; tag/main `fd1c144`; build `064b1ac`); uiux35 device validation Task-128 is ALL PASS.**

**Related:** [radio-acceptance.json](../radio-acceptance.json) · [radio-acceptance.m3u](../radio-acceptance.m3u) · [playlist-format fixture README](../tests/fixtures/radio/README.md) · [AUDIT-7 remediation](audit7-remediation.md) (radio follow-up) · [radio-mode.md](radio-mode.md) · [uiux34-release.md](uiux34-release.md) · [uiux33-release.md](uiux33-release.md) · [CHANGELOG](../CHANGELOG.md).

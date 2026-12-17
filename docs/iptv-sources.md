# Tern TV — IPTV sources and updater (deployed 2026-12-17, Phase 14)

`/storage/roms/TV/` now contains **10** playlists. Tern picks up `*.m3u` automatically in 节目源. Original files `guovin2.m3u` and `live.m3u` are untouched; the user's selected source remains `guovin2.m3u` until switched.

## Added playlists

| File | Source | Bytes | Channels / rows* / tabs | Hash prefix | Notes |
|---|---|---:|---|---|---|
| `guovin_api.m3u` | [Guovin IPTV-API](https://guovin.github.io/iptv-api/) Pages `result.m3u` | 208,068 | 803 / 337 / 38 | 77c85870 | Newest official Guovin output; page update 2026-10-12 (v3.1.0), last repo push 2026-10-14 — ~2 months stale. |
| `guovin_full.m3u` | Guovin raw `gd` branch `output/result.m3u` | 396,412 | 1584 / 601 / 41 | 5951bb6e | Larger older snapshot (update 2026-08-27); 3 rtmp URLs remain. |
| `yuechan_gntv.m3u` | [YueChan/Live](https://github.com/YueChan/Live) `GNTV.m3u` | 18,125 | 90 / 90 / 5 | 0c25d20f | 国际频道 / 地方频道 / 港台频道; 72 https + 18 http; repo pushed 2026-12-14. |
| `yuechan_hunan.m3u` | YueChan/Live `Hunan.txt` (TXT format, renamed `.m3u`) | 8,024 | 90 / 90 / 3 | 585cdea8 | Tern's content-sniffing TXT parser handles it; 90 HTTP streams; first sampled URL timed out, so treat as best-effort. |
| `iptvorg_zho.m3u` | [iptv-org/iptv](https://github.com/iptv-org/iptv) `languages/zho.m3u` | 49,069 | 238 / 238 / 34 | b99d46dc | Chinese-language channels; daily updated; 5 `#EXTVLCOPT` UA/Referer lines; English groups; `[Geo-blocked]`/`[Not 24/7]` markers; 7 rtmp URLs. |
| `iptvorg_hk.m3u` | iptv-org `countries/hk.m3u` | 3,785 | 18 / 18 / 9 | 516c1f06 | Optional region. |
| `iptvorg_tw.m3u` | iptv-org `countries/tw.m3u` | 5,870 | 32 / 32 / 10 | 90893aa9 | Optional region. |
| `iptvorg_us.m3u` | iptv-org `countries/us.m3u` | 344,246 | 1538 / 1538 / 78 | 3480596b | **US channels exist and are now deployed.** English groups; 122 `[Geo-blocked]` + 81 `[Not 24/7]`; 1407 https + 131 http; many may be US-geo-restricted from China. |

\* Rows measured in **default line mode** on a temp HOME; the user's current `row_mode=channel` shows one row per channel. Startup: 120–220 ms cold for all candidates. Existing unchanged: `guovin2.m3u` 145,904 B (633 ch, 35 groups, update 2026-08-10) and `live.m3u` 100,321 B.

## Source survey / what was not deployed
- **Guovin:** official Pages result is newest. The raw `gd` branch full snapshot is older but now deployed as `guovin_full.m3u` because you asked for optional extras. `master` has no `output/result.m3u` (404). Repo release v3.1.0 = 2026-10-12; no newer output as of fetch. Optional `ipv4.m3u`/`ipv6.m3u` not deployed (mixing IPv4/IPv6 not needed; device is IPv4).
- **YueChan/Live:** `IPTV.m3u` (96 entries) and `CUTV.txt` (96) are **all rtp:// multicast** — LAN/ISP-local, not usable on normal Wi-Fi, not deployed. `XPTV.json` is not a Tern format. `Hunan.txt` deployed as `yuechan_hunan.m3u`.
- **iptv-org/iptv:** `languages/zho.m3u` (238) is a superset of most of `countries/cn.m3u` (164, 156 shared); `cn` not deployed separately to avoid duplication. `hk`/`tw`/`us` deployed. The huge global `index.m3u` is not appropriate for Tern.

## Updater — Phase 14

**Script:** `/storage/roms/ports/tern-tv/update_sources.sh` (also in repo `deploy/update_sources.sh`; sha256 `389777e4…`). It manages the **8 added files** (not `guovin2.m3u`/`live.m3u`).

### Use from Tern
- **START → 节目源 → Y 更新** (Y = `f`) refreshes all 8 managed lists, then rebuilds the source list and shows a status line: `已更新 8 个节目源` (all OK), `已更新 X 个，Y 个失败（原文件保留）` (partial), or `更新失败：不可用或网络错误（原节目源已保留）` (all failed).
- If the **currently playing/selected source** is one of the managed files and updated OK, Tern reparses it and logs `loaded playlist …` / `source switched: …`. Otherwise the in-memory list is untouched.
- Source-picker hints now include `Y 更新` in modern and bitmap themes.

### Use from SSH
```sh
sh /storage/roms/ports/tern-tv/update_sources.sh
```
Output: `OK <file> <bytes>` / `FAIL <file> <reason> (kept existing)` per source, ending with `SUMMARY ok=N fail=M`; exit code = number of failures. No longer uses the app UI.

### Safety: failed update never clobbers an existing list
- Downloads go to `/storage/roms/TV/.update.<pid>/<name>`; a file is promoted with `mv` **only** after: download succeeded, size ≥ 300 bytes, not an HTML/error page, and ≥ 10 URLs present.
- Any failure removes only the temp file and leaves the existing destination untouched. The temp dir is cleaned via trap.
- Tested: all 8 sources OK (`SUMMARY ok=8 fail=0`); with all URLs broken to `http://127.0.0.1:1/...`: `SUMMARY ok=0 fail=8`, exit 8, and `sha256sum -c` confirmed all 10 TV files stayed byte-identical; no temp dir left. See `verification/p14_updater_test.txt`.
- In-app Y test (amber, current `guovin_api`): all 8 OK; current source reloaded (`loaded playlist … (803 channels)` + `source switched`); screenshot `p14_sources_updated_msg.png`.

### Freshness / caveats
- Tern's 刷新当前源 only reparses local files; use **Y 更新** (or the script) to re-download.
- Guovin is stale upstream (last output Oct 12); iptv-org updates daily (repo pushed 2026-12-17); YueChan last pushed 2026-12-14. These are third-party public lists; streams can be offline/geo/ISP-restricted; membership is not a playability guarantee. US channels in particular are often geo-blocked outside the US.
- `guovin_full.m3u` and `guovin_api.m3u` both come from Guovin (different snapshots); `iptvorg_zho/hk/tw/us` are separate regional/language slices.

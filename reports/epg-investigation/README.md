# Programme guide (EPG): do Tern TV's sources provide one?

**Date:** 2026-12-18 · **Sources checked:** the 8 built into `deploy/update_sources.sh`, downloaded today. **Project files changed:** none.

## Short answer

**Not usefully, as things stand.** Four of the seven sources I could read advertise a guide, but none of those guides works as advertised:

| Source | Entries | tvg-id | Advertised guide | What I found |
|---|---:|---:|---|---|
| `guovin_full` | 1,619 | 1,619 | `gh-proxy.com/…/Guovin/iptv-api/refs/heads/master/output/epg/epg.gz` | **The URL is broken.** The file isn't on `master` (404). It is on the `gd` branch, where the playlist itself lives, but it is **four months old**: 75 channels, 7–8 Aug 2026 only. The playlist hasn't changed since 2026-08-27 either (its `更新时间` entry) |
| `iptvorg_zho` | 238 | 238 | `epg.kanya.io/us/guide.xml.gz` | A third-party **US** guide. I couldn't download it from my workspace. iptv-org doesn't host guides itself; it publishes tools for generating them. The IDs are iptv-org IDs (`ABNChina.us@SD`), so Chinese channels are unlikely to be covered |
| `iptvorg_hk` | 18 | 18 | same US guide | as above |
| `iptvorg_us` | 1,538 | 1,538 | same US guide | probably the one source it fits |
| `iptvorg_tw` | 32 | 32 | none | — |
| `yuechan_gntv` | 90 | 8 | none | — |
| `yuechan_hunan` (`.txt`) | 90 | 0 | none | TXT format, names only |
| `guovin_api` | ? | ? | ? | **Not measured.** Its host (`guovin.github.io`) isn't reachable from my workspace, and fetching it through your computer was blocked by my safety settings |

## What actually decides coverage: the guide, matched by name

Chinese guides are usually matched by **channel name** (`tvg-name`), not `tvg-id`. The community guides say so explicitly; for example, 51zmt's guide says it matches by `tvg-name`. So one good Chinese guide could serve every source, including those that don't advertise a guide.

To show this, I matched every source against the only Chinese guide I could get (guovin's, stale but representative: 75 channels, CCTV and provincial satellite channels). Names were normalised so that `CCTV1`, `CCTV-1`, `CCTV-1 (720p)` and `CCTV-1 综合` count as the same:

| Source | Rows covered by name | Distinct names covered |
|---|---:|---:|
| `yuechan_hunan` | **53 / 90 (59%)** | 53 / 90 |
| `guovin_full` | 372 / 1,619 (23%) | 74 / 587 |
| `iptvorg_zho` | 21 / 238 (9%) | 18 / 233 |
| `iptvorg_hk`, `_tw`, `_us`, `yuechan_gntv` | 0 | 0 |

So a CCTV-and-satellite guide covers the channels people watch most. That is about a quarter of the big lists and over half of the small curated one. It covers nothing in the Hong Kong, Taiwan and US lists.

## Is it feasible on the handheld?

Yes, size-wise. The guovin guide is 64 KB compressed and 767 KB as XML for 75 channels × 2 days. My report script parses it in about 0.4 s in busybox `awk` on a desktop; budget a few seconds on the RK3562. A national Chinese guide with a week of data will be larger, so reducing it to a small now/next file inside the updater (not in Lua) remains the right design if you ever build this.

## What I made

Both pieces were tested under **busybox 1.36** (`sh`, `awk`, `gzip`) as well as dash/mawk. They change nothing the app reads.

### 1. `guide_report.sh`: measure your real sources on the device

A standalone, read-only script. Copy it to the handheld and run it over SSH:

```sh
sh guide_report.sh                    # offline: what each source advertises
sh guide_report.sh --fetch            # also download and measure the advertised guides
sh guide_report.sh --fetch https://epg.112114.xyz/pp.xml.gz http://epg.51zmt.top:8000/e.xml
```

The last line also measures two widely used Chinese community guides, which I couldn't reach from my workspace. It reads every `.m3u`, `.m3u8` and `.txt` in `/storage/roms/TV` (your own sources too) and prints, then saves to `/storage/roms/TV/.guide_report.log`:

- **For each source:** entries, how many carry `tvg-id` / `tvg-name`, and its advertised guide URLs.
- **For each guide:** whether it downloaded, its size, channels, programmes, the date span, and **how many programmes are on air right now**. That last number catches stale guides like guovin's. Then, for every source, the rows covered by `tvg-id` and by normalised name.

Sample output (guovin guide served locally):

```
[1] .../guovin_epg.gz
    downloaded 64014 bytes (766818 bytes XML)  channels=75 programmes=4884 dates=20260807..20260808 on-air-now=0 programmes on 0 channels
    guovin_full.m3u: 373/1619 rows by tvg-id, 372/1619 rows by name (74/587 distinct names)
    yuechan_hunan.txt: 0/90 rows by tvg-id, 53/90 rows by name (53/90 distinct names)
```

### 2. `update_sources-guide-log.patch`: the "first step" from AUDIT-4

This adds 18 lines to `deploy/update_sources.sh`, with no extra network. After each successful download, it appends one line to `/storage/roms/TV/.guide_sources.log`:

```
guovin_full.m3u entries=1619 tvg-id=1619 tvg-name=1619 guide=https://gh-proxy.com/...epg.gz
yuechan_hunan.m3u entries=90 tvg-id=0 tvg-name=0 guide=none
```

- It's a dotfile, so the app never lists it as a source, and the stdout lines the app parses (`OK` / `FAIL` / `SUMMARY`) are unchanged.
- I ran the patched updater under busybox with a stand-in downloader: same output, and the log was correct.
- The project's 255 tests still pass with it in place.
- It isn't applied, since you're editing the project. It is made against `49e03b4`, so apply it with `git apply epg-investigation/update_sources-guide-log.patch`, or copy the `guide_stats` function by hand if the file has moved on.

The script is the more useful of the two for deciding: it measures guides, not just whether sources mention one.

## How to decide

Run `guide_report.sh --fetch` with the two candidates on the handheld.

- **Build it** if a candidate shows programmes on air now and covers most of your favourites by name. In that case, don't rely on `x-tvg-url`; add a guide-URL setting (with a sensible default) and match by name.
- **Keep it deferred** if no candidate is both current and reachable from your network.

## A side finding, not about guides

`guovin_full` (from the `gd` branch) hasn't changed since **2026-08-27**. It is one of the two Guovin sources the app relies on for Chinese channels. If `guovin_api` turns out to be stale too, that matters more than the guide. Both scripts above show it: the `更新时间` entry carries the date. That entry also appears in the app as a channel named with a timestamp; hiding the `更新时间` group would tidy the list.

## Sources

- [iptv-org/epg README](https://raw.githubusercontent.com/iptv-org/epg/master/README.md): guides are generated with their tools, not hosted for these playlists
- [Discussion listing the 112114 and 51zmt XMLTV guides](https://github.com/asdjkl6/tv/issues/3): includes 51zmt's note that it matches by `tvg-name`

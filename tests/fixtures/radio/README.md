# Radio playlist fixtures — format acceptance (not shipped; not app tests yet)

These files are small **playlist-format captures** for future radio-source adapters. They are **repository-only**: nothing here is shipped in a release zip, and **no app code, parser or test currently uses them**. They do not test playback; they preserve real/representative playlist syntax so an adapter can be written and tested without hitting third-party services again.

**Radio-mode acceptance corpus and device probe:** see [`docs/radio-acceptance.md`](../../../docs/radio-acceptance.md). The curated link-only list is [`radio-acceptance.m3u`](../../../radio-acceptance.m3u) (23 entries / 9 groups); device evidence is `verification/radio-acceptance-20261220/` (git-ignored). The fixtures below are the separate playlist-format research, captured before the first radio-mode pass; they are **not required for that first pass** (M3U/TXT are canonical).

## Capture metadata

- **Captured:** 2026-12-20T04:15:42Z (Radio Browser and AlonDrilich copies); ASX/hi5 reference checks at 04:15–04:16Z. All times UTC.
- **User-Agent:** `TernTV-radio-research/0.1 (local acceptance research)`.
- **Radio Browser mirror:** `https://de1.api.radio-browser.info` (at capture `/json/servers` listed `de1` and `fi1`; do not hard-code one mirror).
- **Machine-readable source of truth:** [`capture-metadata.json`](capture-metadata.json) (6,084 B) — per-file URL/source path, method, HTTP status/content-type, capture time, bytes, SHA-256, station UUIDs, and the two reference-only entries not stored here.
- **Hash check:** the nine copied playlist files in this directory all match the SHA-256/bytes in `capture-metadata.json` (checked when this README was written).

## Files in this directory

| File | Bytes | SHA-256 | Format / role | Source URL or path | Licence / provenance |
|---|---:|---|---|---|---|
| [`radio-browser-m3u-limit3.m3u`](radio-browser-m3u-limit3.m3u) | 412 | `da64a6b7de05c9b2885a96bf58178fbbb391ed0816258f4f04838cedf53e16f9` | Radio Browser **M3U** export (3 MP3 entries; LF stored (captured CRLF), `#EXTINF:1`, `#RADIOBROWSERUUID`, one URL is a nested `.pls`, one semicolon path) | `https://de1.api.radio-browser.info/m3u/stations/search?codec=MP3&limit=3&hidebroken=true` (HTTP 200, `audio/mpegurl`) | Radio Browser directory data: public domain (metadata only; streams/logos remain stations'); no station audio copied |
| [`radio-browser-pls-limit3.pls`](radio-browser-pls-limit3.pls) | 277 | `02ee4ac2c67e86f306a1edef5856ec57a80ea5eafaea16c9241450f7c5c06726` | Radio Browser **PLS** export (3 entries; `[playlist]`, `TitleN`/`FileN`, no `LengthN`) | `https://de1.api.radio-browser.info/pls/stations/search?codec=MP3&limit=3&hidebroken=true` (200, `audio/x-scpls`) | Radio Browser public-domain data; no audio copied |
| [`radio-browser-xspf-limit3.xspf`](radio-browser-xspf-limit3.xspf) | 1,008 | `1179d27c6acaa0df744195a2342bca6556ae0e45de00f55f5a919de48a064b8e` | Radio Browser **XSPF** export (3 tracks; UTF-8 XML; leading tab in titles; empty image possible) | `https://de1.api.radio-browser.info/xspf/stations/search?codec=MP3&limit=3&hidebroken=true` (200, `application/xspf+xml`) | Radio Browser public-domain data; no audio copied |
| [`radio-browser-json-limit3.json`](radio-browser-json-limit3.json) | 3,532 | `0240eeba392eb3982794998c7d676539549ea2a42f41c4d492230ce97a033409` | Radio Browser **JSON** export (top-level array of 3 station objects, 37 fields; `url_resolved`, `favicon`, `codec`, `hls`, `country`…) | `https://de1.api.radio-browser.info/json/stations/search?codec=MP3&limit=3&hidebroken=true` (200, `application/json`) | Radio Browser public-domain data; no audio copied |
| [`alondrilich-hk.m3u`](alondrilich-hk.m3u) | 19,158 | `d51ad25db09932bf7d2ec4377da718671fac07eba3570b9837fe8986225e451f` | AlonDrilich `countries/hk.m3u` — extended M3U, 69 entries (HLS + MP3; `tvg-logo`/`group-title`/`radio="true"`, 72FM comment) | `.tools/tmp/radio-playlists/countries/hk.m3u`; repo main `eedd3c4` (2026-12-14) | **CC0 1.0 data** (`LICENSE-DATA`); code MIT (`LICENSE`, (c) 2026 Alon Drilich / 72FM) — data only copied |
| [`alondrilich-cn.m3u`](alondrilich-cn.m3u) | 67,367 | `ce05cc12cb4a7396947079496d9c761dcfe26f528dc18c1978f535f50c0812fc` | AlonDrilich `countries/cn.m3u` — extended M3U, 300 entries | `.tools/tmp/radio-playlists/countries/cn.m3u`; repo main `eedd3c4` (2026-12-14) | **CC0 1.0 data**; code MIT — data only copied |
| [`alondrilich-hk-radio_pls.txt`](alondrilich-hk-radio_pls.txt) | 2,259 | `30f75939882ac070e709b43b9a11eb6367efaf7f0efaf503bc53f51a5a0417c0` | AlonDrilich `garrys-mod/hk-radio_pls.txt` — PLS (24 entries; `Version=2`, `LengthN=-1`) | `.tools/tmp/radio-playlists/garrys-mod/hk-radio_pls.txt`; repo main `eedd3c4` (2026-12-14) | **CC0 1.0 data**; code MIT — data only copied |
| [`plain-text-radio-browser-limit3.txt`](plain-text-radio-browser-limit3.txt) | 532 | `d1b675ab8440421b6d6c267ff9b752ba74c89bc842dd95ee3c8ac261da4b9ffd` | **Derived** plain-text fixture: 2 × `name,url` (no space) + 1 bare URL + `#` comments; same 3 public-domain stations as the JSON export | Derived from `radio-browser-json-limit3.json`; not a verbatim external capture | Radio Browser public-domain data; proposed acceptance fixture |
| [`capture-metadata.json`](capture-metadata.json) | 6084 | `5bda698538004e0867b68e3055955467e305f7635c0e39df2494e51c3dbe2ff0` | Machine-readable capture log (URLs, status, content types, timestamps, bytes, SHA-256, UUIDs; includes 2 reference-only entries) | This capture session | Metadata only |

### Format details useful to an adapter

- **M3U:** captured CRLF + blank lines (stored here normalized to LF); ignore unknown `#` lines; `#EXTINF` attributes (`tvg-logo`, `group-title`, `radio="true"`); duration may be `-1` or `1`; names may start with a tab; HLS `.m3u8` URLs and one nested `.pls` URL appear; a URL contains a semicolon path (`/;listen.mp3`).
- **PLS:** case-insensitive `[playlist]` keys; `TitleN`/`FileN` numeric order; ignore `LengthN`/ordering; accept `Version=2` and no `Version`; only http(s) after resolution.
- **XSPF:** XML namespaces; `<track>`/`<location>`/`<title>`/`<image>`/`<identifier>`; leading tabs; unescape entities; missing/empty image is normal.
- **JSON:** top-level **array** here; future adapter should accept both an array and `{"stations":[...]}`; prefer `url_resolved`; trim names; tolerate missing fields; cap size.
- **Plain text:** bare `http(s)` URL or `name,url`; `#` comments/blank lines skipped. HiBy-style examples may put a space after the comma; this derived fixture does not.
- **ASX (not stored):** real `http://www.raadio7.ee/raadio7.asx` is ASX 3.0, HTTP 200, Latin-1/Windows-1252, with `mms://` and `http://` refs; an adapter should take the first http(s) ref per entry, skip `mms://`, decode Latin-1 fallback, and not scrape every `href`. Playlist copyright **MTÜ Raadio 7**; **do not copy/ship/redistribute**; reference URL only.

## Not copied (reference only)

| Item | Reference URL | Why not here |
|---|---|---|
| `raadio7.asx` (real ASX 3.0, 1,140 B, sha `c4b6065a…87482`) | `http://www.raadio7.ee/raadio7.asx` | Public station playlist; copyright **MTÜ Raadio 7** / station content; **no copy** (parser acceptance only) |
| hi5/RPyRadio `stations.txt` (127 B, tab-separated, no explicit licence) | `https://raw.githubusercontent.com/hi5/RPyRadio/master/stations.txt` | GitHub API licence **null**; README has no licence statement — **do not ship/redistribute** |
| gaotianliuyun/gao `radio.txt` (comma list + `#genre#` headers; no explicit licence) | `https://github.com/gaotianliuyun/gao/blob/master/radio.txt` | GitHub API licence **null**; observed only, **not copied** |
| Radio Browser `/asx/` export | `https://de1.api.radio-browser.info/asx/stations/search?codec=MP3&limit=3&hidebroken=true` | HTTP **406**, empty body — there is **no** ASX export endpoint |
| jiexiang-radio code/presets | `https://github.com/haonanren118/jiexiang-radio` (main `7c65a2a`) | README/package.json say MIT but **no LICENSE file**, no copyright holder, GitHub API licence **null** — reference/format evidence only; do not copy code or presets |

## Licences and provenance (short form)

- **Radio Browser** (https://www.radio-browser.info/): collected station metadata is public domain; streams, logos and programme content stay with the stations. Use a descriptive User-Agent; the API host's `robots.txt` disallows crawlers; use `/json/servers` for mirrors. Capture used `de1`; `/asx/` is not an export.
- **AlonDrilich/radio-playlists** (https://github.com/AlonDrilich/radio-playlists): snapshot main `eedd3c4c2934623d577865780b4e03685dbad8d3` (2026-12-14); **MIT code** (`LICENSE`, (c) 2026 Alon Drilich / 72FM) and **CC0 1.0 generated data** (`LICENSE-DATA`); README reports 68,082 stations / 185 countries / 60 genres, rebuilt weekly. Only CC0 playlist data copied; no code copied; streams/logos remain the stations'.
- **jiexiang-radio** (`haonanren118/jiexiang-radio`, main `7c65a2a`, 2026-09-27): MIT declared in README/package.json only; **no LICENSE file**, no copyright holder, GitHub API licence null. **No code or presets copied**; format/parser evidence only (its dispatcher returns 0 for a top-level JSON array).
- **raadio7.ee ASX / hi5 RPyRadio / gaotianliuyun gao:** public/reference material with no permissive licence for redistribution; **not copied** — URLs only.

## Status / limitations

- **Not shipped:** `tests/` and `docs/` are repo-only; release zips exclude both. These fixtures are not in the app.
- **Not app tests yet:** no parser, radio mode or test currently reads this directory; they are input material for future adapter tests.
- **Not a playback test:** fixtures exercise playlist syntax only; no stream was played and codecs were not matrix-tested against these files. Streams/URLs can move, go offline or be geo-blocked; the corpus itself is link-only.
- **Future use:** read a fixture, run the future parser/import path, assert accepted entry count/names/URLs/groups per the format notes above; keep the SHA-256 check so fixtures cannot drift silently. For the radio acceptance list and checklist use [`docs/radio-acceptance.md`](../../../docs/radio-acceptance.md).

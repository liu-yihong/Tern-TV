# Tern TV

**Tern TV** is a standalone TV app for the **XIFAN NGP45HT** (RK3562 · EmuELEC 4.7 · 1024×768).
It puts the channel list, settings and playback UI inside **one long-lived mpv process** with a Lua UI, so there is no screen handoff and no player restart when zapping.

![Tern TV boot and About screens across the five themes](docs/img/sheet-boot-about.png)

_Five themes: modern, amber, mono, green and dos386._

## What you get

- IPTV / M3U playlists with channel groups, search, favourites, recents and resume.
- Hardware decode on the full build (RKMPP; optional, default off), or a light lean build.
- Remote and controller navigation, on-screen hints, and five themes.
- Radio listening mode for audio-only playlists: a filename containing `radio`, `电台` or `广播` opens the full-screen radio view (now-playing, status/levels, station info, address wording).
- Watch-time stats, What's New notes, and in-app updates from GitHub Releases.
- A built-in licence/credits viewer and diagnostic export in About.

## Quick install

1. Download the latest **`-full.zip`** (recommended; includes hardware decode) or **`-lean.zip`** from [GitHub Releases](https://github.com/liu-yihong/Tern-TV/releases).
2. Extract it into `/storage/roms` (merge `ports/` and `ports_scripts/`).
3. Run `chmod 755 /storage/roms/ports_scripts/tern-tv.sh`.
4. If `ports_scripts/gamelist.xml` has no `./tern-tv.sh` entry, add the block from `gamelist-entry.xml` and restart EmulationStation.
5. Start **Ports → Tern TV**. On first run, add a playlist from the on-screen 添加节目源 prompts (download a recommended source or enter a local `.m3u` path / http(s) link). A filename containing `radio`, `电台` or `广播` opens radio mode.

Full user steps — install, full vs lean, updates, rollback, where settings live: **[deploy/INSTALL.txt](deploy/INSTALL.txt)**.

## Updating

uiux18 and newer update in place: **设置 → 维护 → 检查新版本**, or press **A** on the About overview. Downloads come from GitHub Releases; after a check, press **A** to download and choose **下次启动时** or **立即重启**. Automatic checks run once after boot (at most once a day) and never show a dialog.

`uiux17` and older need one manual zip install. To roll back, use **设置 → 维护 → 回退到上一版本** when an older copy exists, or reinstall a previous zip (remove `ports/tern-tv/app/` to return to the manual base install). See [docs/selfupdate.md](docs/selfupdate.md) for details.

## Licence

Tern TV is free software: you can redistribute it and/or modify it under the terms of the **GNU General Public License** as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See [LICENSE](LICENSE) for the full text (GPL-3.0); the SPDX identifier is `GPL-3.0-or-later`.

中文：Tern TV 以 GNU GPL 第 3 版或更高版本授权发布。字形数据遵循 SIL OFL 1.1，拼音数据遵循 MIT，第三方组件见下文。

The GPL-3.0-or-later licence covers Tern TV's own code (`src/*.lua` except generated data, `deploy/*`, `tools/*`, `tests/*`); generated glyph atlases stay under SIL OFL 1.1 and `src/pinyin_data.lua` keeps its MIT notice. Third-party components, modifications and source availability are in [THIRD_PARTY.md](THIRD_PARTY.md); adoption status is in [docs/licensing.md](docs/licensing.md).

## Third-party licence notices

[THIRD_PARTY.md](THIRD_PARTY.md) documents the third-party components and ships with the release. The full build includes the hardware-decode bundle with its runtime licence texts (`LIBRARIES.tsv` and per-package `.copyright` files); the companion source archive is attached to the releases. The modified vendor gptokeyb is not shipped — the launcher uses PortMaster's or firmware gptokeyb. See [THIRD_PARTY.md](THIRD_PARTY.md) and [docs/licensing.md](docs/licensing.md) for details.

## Documentation

- **[CHANGELOG.md](CHANGELOG.md)** — all changes and release notes, newest first.
- **[docs/releases/README.md](docs/releases/README.md)** — release-history index + archived old README/INSTALL logs.
- **[docs/versioning.md](docs/versioning.md)** — 26.12.20 flight scheme/records; [release/README.md](release/README.md) — artifacts and publish state.
- **[docs/release-notes-style.md](docs/release-notes-style.md)** — how short user-facing update notes are written.
- **[docs/selfupdate.md](docs/selfupdate.md)** — how in-app updates work; **[docs/architecture.md](docs/architecture.md)** — design.
- **[docs/licensing.md](docs/licensing.md)** and **[THIRD_PARTY.md](THIRD_PARTY.md)** — licences, third-party notices and source availability.
- **[tests/README.md](tests/README.md)** — test suite and how to run it.

Project home: [github.com/liu-yihong/Tern-TV](https://github.com/liu-yihong/Tern-TV).

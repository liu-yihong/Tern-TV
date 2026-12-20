# Reports

Audits, design guides and investigations for Tern TV, with the screenshots and evidence they cite. Nothing here is shipped in a release zip, and no app code reads it.

## Audits

| Report | Build audited | Evidence |
|---|---|---|
| [AUDIT.md](AUDIT.md) | first audit | — |
| [AUDIT-2.md](AUDIT-2.md) | V2 | `audit2-ui-evidence.png`, `audit2-playback-hints.png` |
| [AUDIT-3.md](AUDIT-3.md) | V3 | `audit3-ui-evidence.png` |
| [AUDIT-4.md](AUDIT-4.md) | V4 | `audit4-ui-evidence.png` |
| [AUDIT-5.md](AUDIT-5.md) | V5, licence and release variants | `audit5-ui-evidence.png` |
| [AUDIT-6.md](AUDIT-6.md) | uiux23 | `audit6-ui-evidence.png`, `audit6-evidence/` |
| [AUDIT-7.md](AUDIT-7.md) | uiux29 | `audit7-ui-evidence.png`, `audit7-evidence/` |
| [AUDIT-8.md](AUDIT-8.md) | uiux33, radio mode | `audit8-ui-evidence.png`, `audit8-evidence/` |
| [AUDIT-9.md](AUDIT-9.md) | 26.12.20b, versioning, memory | `audit9-ui-evidence.png`, `audit9-evidence/` |

**AUDIT-9 remediation (26.12.20c, PUBLISHED 2026-12-20T23:46:08Z — release 490515773; tag/main `v26.12.20c` = `9969790`; CI green at `9969790`: tag 50696451646, main 50696448810; 7 uploaded assets; anonymous verification PASSED):** [docs/audit9-remediation.md](../docs/audit9-remediation.md) — W1 radio title filter, W3 retro 20 px hints and W4 START radio screen-off fixed; W2 accepted/deferred; W4 audio-only detection deferred; tests 854 OK / 30 skipped; **device validation Task-163 is PENDING/in progress — no 26.12.20c PASS claimed**.

## Guides and investigations

| Document | Topic |
|---|---|
| [UI-UX.md](UI-UX.md) | UI and UX rules for all five themes; mockups in `ui-ux-mockups/` |
| [APP-UPDATE-GUIDE.md](APP-UPDATE-GUIDE.md) | In-app update from GitHub Releases |
| [LAUNCH-ABOUT-MUTE.md](LAUNCH-ABOUT-MUTE.md) | Boot and quit animations, sounds, About tabs, mute chord; assets and prototypes in `launch-about-mute/` |
| [VERSIONING.md](VERSIONING.md) | Flight numbers: date-based versions |
| [MEMORY-USAGE.md](MEMORY-USAGE.md) | Where memory goes and how to lower it |
| [memory-efficiency/](memory-efficiency/README.md) | Real-device memory measurements and which efficiency levers keep full capability (2026-12-20) |
| [licensing-proposal/](licensing-proposal/) | GPL-3.0-or-later adoption package |
| [epg-investigation/](epg-investigation/) | Programme-guide availability in IPTV sources (deferred) |
| `radio-stations.m3u` | Suggested internet radio stations |

**Kept elsewhere:** the mascot art stays in [`../mascot/`](../mascot/), because the icon build (`deploy/make_icon.py`) and `tests/test_mascot.py` read it from there.

**Note:** the old prototype scripts in `launch-about-mute/prototype/` load `../../src/mascot.lua` and will not run from this folder without adjusting that path. They are kept for reference only.

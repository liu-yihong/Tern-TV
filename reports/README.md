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
| [AUDIT-10.md](AUDIT-10.md) | 26.12.20c, radio titles and screen-off | `audit10-ui-evidence.png`, `audit10-evidence/` |
| [AUDIT-11.md](AUDIT-11.md) | 26.12.21, START double-tap, Ogg titles | `audit11-ui-evidence.png`, `audit11-evidence/` |

**AUDIT-9 remediation (26.12.20c, PUBLISHED 2026-12-20T23:46:08Z — release 490515773; tag/main `v26.12.20c` = `9969790`; CI green at `9969790`: tag 50696451646, main 50696448810; 7 uploaded assets; anonymous verification PASSED):** [docs/audit9-remediation.md](../docs/audit9-remediation.md) — W1 radio title filter, W3 retro 20 px hints and W4 START radio screen-off fixed; W2 accepted/deferred; W4 audio-only detection deferred; tests 854 OK / 30 skipped; **device validation Task-163 is PASS with limits (2026-12-20) — update PASS (actual slots app/b 26.12.20c + app/a 26.12.20b); W3 PASS; W4 PASS with limits; W1 real classical/& positive NOT obtained (limitation; harness proves filter); terminal fail_list PASS; real Wi-Fi radio-off not tested; no 2h soak**.

**AUDIT-10 remediation (26.12.21, PUBLISHED 2026-12-21T02:14:18Z — release 490611535; tag/main `v26.12.21` = `7e08ac4`; CI 50712683979/50712680084; 7 uploaded assets; anonymous verification PASSED):** [docs/audit10-remediation.md](../docs/audit10-remediation.md) — X1 FIXED via tap-only double-tap START (single 0.35 s = 上一台, double = 熄屏; hold infeasible on HW mpv 0.42); X2 FIXED Ogg artist-title (real streams no separate tags — device limitation); X3 device FLAC titles ABSENT not stale → no guard (1 change/station, stock identical); X4 FIXED wake texts / info-card mute chord / hint padding; tests 890 OK / 30 skipped; **device validation Task-170 is PASS with limits (Task-170, 2026-12-21) — update PASS (actual slots app/a 26.12.21 + app/b 26.12.20c); X1 double-tap PASS; X4 warnings/info-card/padding/TV-hints PASS; multi-address radio hints PASS; X2 normal ICY quick PASS; limits: uinput input not physical gamepad, double-tap tested 0.18 s gap, Ogg composition/FLAC not re-run, real Wi-Fi radio-off open, no 2h soak.** Task-167 checks: [audit10-device-checks-20261221.md](audit10-device-checks-20261221.md) + [audit10-device-evidence-20261221/](audit10-device-evidence-20261221/). **Task-170 device validation PASS with limits:** [audit10-device-validation-26.12.21.md](audit10-device-validation-26.12.21.md) + [audit10-device-evidence-26.12.21/](audit10-device-evidence-26.12.21/) — actual slots app/a 26.12.21 + app/b 26.12.20c; uinput not physical gamepad; double-tap 0.18 s; Ogg composition/FLAC not re-run; real Wi-Fi off open; no 2h soak.

**AUDIT-11 device validation (Task-177, 26.12.21b):** [audit11-device-validation-26.12.21b.md](audit11-device-validation-26.12.21b.md) + [audit11-device-evidence-26.12.21b/](audit11-device-evidence-26.12.21b/) — **PASS with limits**: update app/b 26.12.21b + app/a 26.12.21; Y2 8-run card bounds; Y3 radio listen-only START; normal X1 regression; actual user state restored (`7536f79d…5032a`, vol100, watch566); limits uinput/screenshot threshold/synthetic sleep; X2/X3 not re-run; Wi-Fi off open; no 2h soak.

**Volume master read-only evidence (Task-182, 26.12.21c PUBLISHED 2026-12-21T04:28:23Z — release 490703004; tag/main `db52e2b`; CI 50728075506/50728066818; 7 assets; anonymous verification PASSED; device device PASS with limits — Task-187):** [volume-master-readonly-20261221.md](volume-master-readonly-20261221.md) — saved app volume 100 vs ALSA Master 40%; asound.conf softvol Master; one ALSA stage; no Pulse/wpctl; feature docs [docs/volume-master.md](../docs/volume-master.md).

**Volume master device validation (Task-187, 26.12.21c):** [volume-master-device-validation-26.12.21c.md](volume-master-device-validation-26.12.21c.md) + [volume-master-device-evidence-26.12.21c/](volume-master-device-evidence-26.12.21c/) — **PASS with limits**: startup ALSA40/saved100→settings40+mpv100; keys 45/40/35/40, 0% ALSA0+mpv0, UP→5/mpv100; mute chord ALSA unchanged; boot/quit --volume=60 once at 40/20, zero at 0; sleep fade mpv-only; limits uinput/ES keys not demonstrated/no ear-test/no 2h; actual baseline restored (settings 7536f79d, vol100, watch566, ALSA40; app/a c, app/b b).

**AUDIT-9 device validation (Task-163, 26.12.20c):** [audit9-device-validation-26.12.20c.md](audit9-device-validation-26.12.20c.md) — **PASS with limits**; evidence [audit9-device-evidence-26.12.20c/](audit9-device-evidence-26.12.20c/); actual slots app/b 26.12.20c + app/a 26.12.20b; W1 real classical/`&` positive NOT obtained (limitation; harness proves filter); W3 PASS; W4 PASS with limits (no true EOF reconnect while dark; no multi-address radio); terminal fail_list PASS; real Wi-Fi radio-off not tested; no 2h soak.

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

# Volume master — Task-182 read-only device evidence (2026-12-21)

**Read-only ALSA investigation before 26.12.21c.** No repo/git edits by this check. Device: NGP45HT. **Finding: saved in-app `settings.volume=100` while system ALSA Master was 40% — the app had never touched ALSA. 26.12.21c makes ALSA Master the single master and mirrors it.**

- `/etc/asound.conf` **absent**; `/storage/.config/asound.conf` defines default **asym → plug → softvol → dmix → hw:0,0**; softvol control name **`Master Playback Volume`**, card 0, min **−40**, max **0**, res **101**.
- `amixer` = `/usr/bin/amixer`; **no Pulse server**; `wpctl` absent.
- `amixer -c 0 sget Master` → Simple mixer control 'Master',0; pvolume; limits 0–100; Front Left/Right Playback **40 [40%] [-24.00 dB]**.
- `numid=47` is the **same element** as simple Master — only Master; no SoftMaster/PCM/hardware Master; **one ALSA stage**. `cget numid=47`: values=40,40, dB min −40 step 0.40, mute=0.
- ES active, no mpv; saved app settings.volume=**100**.

**Interpretation:** the mismatch was between app-saved 100 and system Master 40. 26.12.21c startup reads Master → mirror; 0% sets mpv digital zero floor (Master 0 alone is −40 dB); mpv 100 for any Master >0; mute/boot/quit/sleep details in [docs/volume-master.md](../docs/volume-master.md).

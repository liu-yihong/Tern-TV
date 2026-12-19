#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthesise Tern TV's boot-animation sounds (one clip per theme and speed).

Everything is generated from code: no recordings, no samples, no third-party
audio. Event times match the boot scripts (standard speed, in ms) and are
multiplied by the speed factor; the sounds themselves keep their length.
A 150 ms silent lead-in absorbs the player's start-up latency.

  python make_boot_sounds.py OUT_DIR [--wav]     (needs numpy; ffmpeg for .ogg)
"""
import sys, subprocess, numpy as np
from pathlib import Path

SR = 48000          # the handheld's ALSA output runs at 48 kHz: no resampling
LEAD_MS = 150
SPEEDS = {"fast": 0.5, "standard": 1.0, "retro": 2.0}
END_MS = 3000       # standard-speed script length

def env(n, a_ms=2, r_ms=10):
    e = np.ones(n); a = int(SR * a_ms / 1000); r = int(SR * r_ms / 1000)
    if a: e[:a] = np.linspace(0, 1, a)
    if r: e[-r:] *= np.linspace(1, 0, r)
    return e

def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR); y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s = (1 - a) * v + a * s; y[i] = s
    return y

def square(f, ms, amp=0.25, duty=0.5):
    n = int(SR * ms / 1000); t = np.arange(n) / SR
    w = np.where((t * f) % 1 < duty, 1.0, -1.0)
    return lowpass(w, 6000) * amp * env(n, 1, 8)

def sine(f, ms, amp=0.3, decay=None, a_ms=5):
    n = int(SR * ms / 1000); t = np.arange(n) / SR
    y = np.sin(2 * np.pi * f * t) * amp
    if decay: y *= np.exp(-t / decay)
    return y * env(n, a_ms, 20)

def noise(ms, rng, amp=0.2, cutoff=4000, decay=None):
    n = int(SR * ms / 1000); y = lowpass(rng.uniform(-1, 1, n), cutoff) * amp
    if decay: y *= np.exp(-np.arange(n) / SR / decay)
    return y * env(n, 1, 3)

def click(rng, amp=0.25, tone=2400, ms=12):
    n = int(SR * ms / 1000); t = np.arange(n) / SR
    ping = np.sin(2 * np.pi * tone * t) * np.exp(-t / 0.0025)
    return (ping * 0.7 + noise(ms, rng, 1.0, 7000, 0.0015)[:n] * 0.5) * amp

def thump(amp=0.5):
    n = int(SR * 0.22); t = np.arange(n) / SR
    f = 70 * np.exp(-t / 0.12) + 38
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.06) * amp

def degauss(amp=0.18):                      # CRT power-on "bwoong" hum
    n = int(SR * 0.9); t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * 50 * k * t) / k for k in (1, 2, 3, 5))
    return y * np.exp(-t / 0.28) * env(n, 30, 80) * amp

def chirp(f0, f1, ms, amp=0.2):             # triangle-wave sweep, softened
    n = int(SR * ms / 1000); f = np.linspace(f0, f1, n)
    ph = np.cumsum(f) / SR
    tri = 2 * np.abs(2 * (ph % 1) - 1) - 1
    return lowpass(tri, 5000) * amp * env(n, 4, 30)

def chime(f, ms=700, amp=0.18):             # soft bell: a few decaying partials
    return sum(sine(f * p, ms, amp * g, decay=d) for p, g, d in ((1, 1, .35), (2, .35, .18), (3.01, .12, .1)))

def whoosh(ms, rng, amp=0.16, pan=None):
    n = int(SR * ms / 1000); u = np.linspace(0, 1, n)
    x = rng.uniform(-1, 1, n); y = np.empty(n); s = 0.0
    for i in range(n):                       # rising, then falling lowpass sweep
        c = 300 + 3500 * np.sin(np.pi * u[i]) ** 2
        a = np.exp(-2 * np.pi * c / SR); s = (1 - a) * x[i] + a * s; y[i] = s
    y *= np.sin(np.pi * u) ** 1.5 * amp * 3
    if pan is None: return y
    l = y * np.cos(np.pi / 4 * (1 + pan(u))); r = y * np.sin(np.pi / 4 * (1 + pan(u)))
    return np.stack([l, r], 1)

class Track:
    def __init__(self, speed):
        self.k = speed; self.buf = np.zeros((int(SR * (LEAD_MS + END_MS * speed + 900) / 1000), 2))
    def at(self, ms, snd, pan=0.0):
        i = int(SR * (LEAD_MS + ms * self.k) / 1000)
        if snd.ndim == 1:
            snd = np.stack([snd * np.cos(np.pi / 4 * (1 + pan)), snd * np.sin(np.pi / 4 * (1 + pan))], 1)
        j = min(len(self.buf), i + len(snd)); self.buf[i:j] += snd[: j - i]
    def typing(self, start, chars, cps, rng, amp=0.16):
        for c in range(chars):
            self.at(start + c * 1000 / cps, click(rng, amp * rng.uniform(.7, 1), rng.uniform(1800, 2600)))
    def finish(self):
        y = self.buf; peak = np.max(np.abs(y)) or 1
        return y / peak * 10 ** (-6 / 20)    # peak -6 dBFS; the app's volume applies on top

def dos386(T, rng):
    T.at(0, thump(0.35))
    for ms in range(150, 800, 50): T.at(ms, click(rng, 0.05, 3200, 6))          # memory count
    T.at(800, square(988, 160, 0.3))                                            # the POST beep
    for ms in (850, 980, 1110, 1240): T.at(ms, click(rng, 0.2, 900, 18)); T.at(ms + 40, click(rng, 0.12, 700, 14))
    for k in range(9):                                                          # drive seek while starting
        T.at(1500 + k * 48, square(110 + 20 * (k % 3), 36, 0.12, 0.3))
    T.typing(1650, 15, 100, rng); T.typing(2040, 27, 100, rng)
    for ms in range(2330, 2470, 35): T.at(ms, click(rng, 0.15, 800, 16))          # loading chatter
    T.at(2700, square(1320, 40, 0.12))

def amber(T, rng):
    T.at(0, thump(0.3)); T.at(20, degauss())
    T.at(520, square(880, 140, 0.14, 0.4))                                      # terminal bell after self test
    T.at(700, click(rng, 0.18, 600, 20))                                        # relay: host connected
    T.typing(1050, 4, 12, rng, 0.22); T.at(1340, click(rng, 0.25, 1500, 20))   # "tern" + return
    T.typing(1650, 36, 60, rng, 0.12); T.at(2270, click(rng, 0.25, 1500, 20))
    T.at(2650, whoosh(350, rng, 0.07))

def green(T, rng):
    for ms in (0, 120, 240, 360): T.at(ms, click(rng, 0.06, 3000, 8))
    for ms in (520, 720, 920, 1120, 1320): T.at(ms, click(rng, 0.16, 1000, 16)); T.at(ms + 30, click(rng, 0.08, 1200, 10))
    for _ in range(14): T.at(1520 + rng.uniform(0, 560), click(rng, rng.uniform(.05, .12), rng.uniform(700, 1300), 12))
    T.at(2100, square(660, 80, 0.16)); T.at(2190, square(990, 110, 0.16))      # job done: double beep

def mono(T, rng):
    T.at(0, thump(0.25))
    T.at(700, chirp(2200, 3200, 60, 0.18)); T.at(765, chirp(3000, 1800, 150, 0.16))   # stylised tern call
    for i, f in enumerate((523, 587, 659, 784, 880, 1047, 1175)):              # one pop per icon
        T.at(900 + i * 220, sine(f, 90, 0.12, decay=0.03, a_ms=1))
    T.at(2600, click(rng, 0.14, 1800, 10))

def modern(T, rng):
    T.at(0, whoosh(900, rng, 0.12, pan=lambda u: -0.8 + 0.8 * u))              # glide in from the left
    T.at(900, chime(659.3)); T.at(1020, chime(987.8, 900, 0.14))               # landing: a soft fifth
    T.at(2300, sine(1975, 120, 0.05, decay=0.05))

THEMES = {"dos386": dos386, "amber": amber, "green": green, "mono": mono, "modern": modern}

def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    keep_wav = "--wav" in sys.argv
    for name, fn in THEMES.items():
        for sp, k in SPEEDS.items():
            T = Track(k); fn(T, np.random.default_rng(7)); y = T.finish()
            pcm = (np.clip(y, -1, 1) * 32767).astype("<i2")
            wav = out / f"boot-{name}-{sp}.wav"
            import wave
            with wave.open(str(wav), "wb") as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
            ogg = wav.with_suffix(".ogg")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "libvorbis", "-q:a", "3", str(ogg)], check=True)
            if not keep_wav: wav.unlink()
            print(ogg.name, ogg.stat().st_size)

if __name__ == "__main__":
    main()

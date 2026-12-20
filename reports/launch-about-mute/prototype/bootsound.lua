-- SPDX-License-Identifier: GPL-3.0-or-later
-- Tern TV boot sounds, synthesised on the device (no audio files shipped).
-- M.render(name, speed, path) writes a 16-bit mono WAV and returns its length in ms.
-- name: a theme ("dos386", "amber", "green", "mono", "modern") for the boot sound,
-- or "quit_<theme>" for the goodbye sound.
local ffi, bit = require("ffi"), require("bit")
local M = {}
local SR, LEAD, END = 24000, 150, 3000      -- 24 kHz is plenty for beeps and clicks
local pi, sin, exp, abs, floor = math.pi, math.sin, math.exp, math.abs, math.floor

-- Tiny deterministic RNG (xorshift32): the same sound on every launch.
local function rng(seed)
  local s = seed
  return function(a, b)
    s = bit.bxor(s, bit.lshift(s, 13)); s = bit.bxor(s, bit.rshift(s, 17)); s = bit.bxor(s, bit.lshift(s, 5))
    local u = (s % 1000003) / 1000003
    return a + (b - a) * u
  end
end

local function new_track(k)
  local n = floor(SR * (LEAD + END * k + 900) / 1000)
  return { k = k, n = n, buf = ffi.new("float[?]", n) }
end
-- Add a generated sound: gen(i, t) returns the sample at sample index i / time t (s).
local function add(T, ms, dur_ms, gen, a_ms, r_ms)
  local i0 = floor(SR * (LEAD + ms * T.k) / 1000)
  local n = floor(SR * dur_ms / 1000)
  local a, r = floor(SR * (a_ms or 2) / 1000), floor(SR * (r_ms or 8) / 1000)
  local buf = T.buf
  for i = 0, n - 1 do
    local j = i0 + i
    if j >= T.n then break end
    local e = 1
    if i < a then e = i / a elseif i > n - r then e = (n - i) / r end
    buf[j] = buf[j] + gen(i, i / SR) * e
  end
end
local function lp(cut) local a = exp(-2 * pi * cut / SR); local s = 0; return function(x) s = (1 - a) * x + a * s; return s end end

local function square(T, ms, f, dur, amp, duty)
  duty = duty or 0.5; local f1 = lp(6000)
  add(T, ms, dur, function(_, t) return f1(((t * f) % 1 < duty) and amp or -amp) end, 1, 8)
end
local function sine(T, ms, f, dur, amp, decay, a_ms)
  add(T, ms, dur, function(_, t) local y = sin(2 * pi * f * t) * amp; if decay then y = y * exp(-t / decay) end; return y end, a_ms or 5, 20)
end
local function click(T, ms, R, amp, tone, dur)
  dur = dur or 12; local f1 = lp(7000)
  add(T, ms, dur, function(_, t)
    return (sin(2 * pi * tone * t) * exp(-t / 0.0025) * 0.7 + f1(R(-1, 1)) * exp(-t / 0.0015) * 0.5) * amp end, 0, 3)
end
local function thump(T, ms, amp)
  local ph = 0
  add(T, ms, 220, function(_, t) ph = ph + (70 * exp(-t / 0.12) + 38) / SR; return sin(2 * pi * ph) * exp(-t / 0.06) * amp end, 1, 10)
end
local function degauss(T, ms, amp)
  add(T, ms, 900, function(_, t)
    local y = sin(2*pi*50*t) + sin(2*pi*100*t) / 2 + sin(2*pi*150*t) / 3 + sin(2*pi*250*t) / 5
    return y * exp(-t / 0.28) * amp end, 30, 80)
end
local function chirp(T, ms, f0, f1, dur, amp)
  local ph, n, fl = 0, SR * dur / 1000, lp(5000)
  add(T, ms, dur, function(i) ph = ph + (f0 + (f1 - f0) * i / n) / SR; return fl((2 * abs(2 * (ph % 1) - 1) - 1) * amp) end, 4, 30)
end
local function chime(T, ms, f, dur, amp)
  dur = dur or 700; amp = amp or 0.18
  sine(T, ms, f, dur, amp, 0.35); sine(T, ms, f * 2, dur, amp * 0.35, 0.18); sine(T, ms, f * 3.01, dur, amp * 0.12, 0.1)
end
local function whoosh(T, ms, dur, R, amp)
  local n, s = SR * dur / 1000, 0
  add(T, ms, dur, function(i)
    local u = i / n; local c = 300 + 3500 * sin(pi * u) ^ 2; local a = exp(-2 * pi * c / SR)
    s = (1 - a) * R(-1, 1) + a * s; return s * sin(pi * u) ^ 1.5 * amp * 3 end, 0, 10)
end
local function typing(T, start, chars, cps, R, amp)
  for c = 0, chars - 1 do click(T, start + c * 1000 / cps, R, (amp or 0.16) * R(0.7, 1), R(1800, 2600)) end
end

local S = {}
function S.dos386(T, R)
  thump(T, 0, 0.35)
  for ms = 150, 799, 50 do click(T, ms, R, 0.05, 3200, 6) end
  square(T, 800, 988, 160, 0.3)
  for _, ms in ipairs({ 850, 980, 1110, 1240 }) do click(T, ms, R, 0.2, 900, 18); click(T, ms + 40, R, 0.12, 700, 14) end
  for k = 0, 8 do square(T, 1500 + k * 48, 110 + 20 * (k % 3), 36, 0.12, 0.3) end
  typing(T, 1650, 15, 100, R); typing(T, 2040, 27, 100, R)
  for ms = 2330, 2469, 35 do click(T, ms, R, 0.15, 800, 16) end
  square(T, 2700, 1320, 40, 0.12)
end
function S.amber(T, R)
  thump(T, 0, 0.3); degauss(T, 20, 0.18)
  square(T, 520, 880, 140, 0.14, 0.4); click(T, 700, R, 0.18, 600, 20)
  typing(T, 1050, 4, 12, R, 0.22); click(T, 1340, R, 0.25, 1500, 20)
  typing(T, 1650, 36, 60, R, 0.12); click(T, 2270, R, 0.25, 1500, 20)
  whoosh(T, 2650, 350, R, 0.07)
end
function S.green(T, R)
  for _, ms in ipairs({ 0, 120, 240, 360 }) do click(T, ms, R, 0.06, 3000, 8) end
  for _, ms in ipairs({ 520, 720, 920, 1120, 1320 }) do click(T, ms, R, 0.16, 1000, 16); click(T, ms + 30, R, 0.08, 1200, 10) end
  for _ = 1, 14 do click(T, 1520 + R(0, 560), R, R(0.05, 0.12), R(700, 1300), 12) end
  square(T, 2100, 660, 80, 0.16); square(T, 2190, 990, 110, 0.16)
end
function S.mono(T, R)
  thump(T, 0, 0.25)
  chirp(T, 700, 2200, 3200, 60, 0.18); chirp(T, 765, 3000, 1800, 150, 0.16)
  for i, f in ipairs({ 523, 587, 659, 784, 880, 1047, 1175 }) do sine(T, 900 + (i - 1) * 220, f, 90, 0.12, 0.03, 1) end
  click(T, 2600, R, 0.14, 1800, 10)
end
function S.modern(T, R)
  whoosh(T, 0, 900, R, 0.12)
  chime(T, 900, 659.3); chime(T, 1020, 987.8, 900, 0.14)
  sine(T, 2300, 1975, 120, 0.05, 0.05)
end

-- Goodbye sounds (quit), all under ~1.1 s. Times in ms after A on 退出.
local function crt_off(T, ms, R, amp)            -- CRT power-off: falling whine + thump + static
  local ph = 0
  add(T, ms, 300, function(i, t) ph = ph + (1800 * exp(-t / 0.07) + 120) / SR; return sin(2 * pi * ph) * amp * exp(-t / 0.12) end, 2, 40)
  thump(T, ms + 20, amp * 1.2)
  for k = 1, 5 do click(T, ms + 40 + R(0, 260), R, amp * 0.4, R(2500, 4000), 6) end
end
function S.quit_dos386(T, R)
  click(T, 0, R, 0.2, 1500, 20)
  typing(T, 350, 8, 40, R)
  square(T, 650, 880, 80, 0.22); square(T, 740, 587, 120, 0.22)
end
function S.quit_amber(T, R)
  typing(T, 0, 6, 30, R, 0.18); click(T, 220, R, 0.22, 1500, 20)
  crt_off(T, 520, R, 0.22)
end
function S.quit_green(T, R)
  for _, ms in ipairs({ 0, 110, 220 }) do click(T, ms, R, 0.1, 1000, 14) end
  crt_off(T, 420, R, 0.16)
end
function S.quit_mono(T, R)
  click(T, 0, R, 0.12, 1800, 10)
  chirp(T, 300, 3000, 1800, 140, 0.15); chirp(T, 460, 2400, 1500, 180, 0.12)   -- the boot call, falling
  thump(T, 860, 0.12)
end
function S.quit_modern(T, R)
  chime(T, 0, 987.8, 700, 0.14); chime(T, 140, 659.3, 900, 0.16)              -- the boot fifth, descending
  whoosh(T, 200, 700, R, 0.08)
end

local SPEED = { fast = 0.5, standard = 1.0, retro = 2.0 }

function M.render(theme, speed, path)
  local T = new_track(SPEED[speed] or 1)
  S[theme](T, rng(20261219))
  local peak = 1e-9
  for i = 0, T.n - 1 do local v = abs(T.buf[i]); if v > peak then peak = v end end
  local last = 0                                         -- trim the silent tail
  for i = T.n - 1, 0, -1 do if abs(T.buf[i]) > 0.001 * peak then last = i; break end end
  local n = math.min(T.n, last + floor(SR * 0.05))
  local pcm = ffi.new("int16_t[?]", n)
  local g = 0.5 / peak                                   -- peak -6 dBFS
  for i = 0, n - 1 do pcm[i] = floor(T.buf[i] * g * 32767 + 0.5) end
  local function u32(v) return string.char(v % 256, floor(v / 256) % 256, floor(v / 65536) % 256, floor(v / 16777216) % 256) end
  local function u16(v) return string.char(v % 256, floor(v / 256) % 256) end
  local f = assert(io.open(path, "wb"))
  f:write("RIFF", u32(36 + n * 2), "WAVEfmt ", u32(16), u16(1), u16(1), u32(SR), u32(SR * 2), u16(2), u16(16), "data", u32(n * 2))
  f:write(ffi.string(pcm, n * 2)); f:close()
  return floor(n * 1000 / SR)
end

return M

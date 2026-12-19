-- SPDX-License-Identifier: GPL-3.0-or-later
-- Volume keys with an L2+R2 chord for mute. `P` stands in for mpv properties.
local P = { volume = 80, mute = false }
local CHORD_MS = 200
local last = nil          -- first half of a possible chord
local function step(delta) P.volume = math.max(0, math.min(100, P.volume + delta)) end
local function volume_key(k, now)
  if last and last.key ~= k and now - last.at <= CHORD_MS then
    P.volume = last.volume; P.mute = not last.muted   -- undo the first half, then toggle
    last = nil
    return P.mute and "静音" or ("取消静音 · 音量 " .. P.volume .. "%")
  end
  last = { key = k, at = now, volume = P.volume, muted = P.mute }
  P.mute = false                                       -- any volume key unmutes, like a TV
  step(k == "v" and -5 or 5)
  return "音量 " .. P.volume .. "%"
end
local function check(name, cond) print((cond and "PASS " or "FAIL ") .. name) end
volume_key("b", 0); check("R2 alone: +5", P.volume == 85 and not P.mute)
volume_key("v", 1000); volume_key("b", 1080); check("L2+R2 within 200 ms mutes, volume unchanged", P.mute and P.volume == 85)
volume_key("b", 3000); volume_key("v", 3050); check("chord again unmutes, volume unchanged", (not P.mute) and P.volume == 85)
volume_key("v", 5000); volume_key("b", 5000); check("chord at the same instant", P.mute and P.volume == 85)
volume_key("b", 7000); check("single R2 while muted unmutes and raises", (not P.mute) and P.volume == 90)
volume_key("v", 9000); volume_key("v", 9100); check("L2 twice is not a chord", (not P.mute) and P.volume == 80)
volume_key("v", 11000); volume_key("b", 11300); check("too slow is two steps", (not P.mute) and P.volume == 80)

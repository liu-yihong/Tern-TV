-- SPDX-License-Identifier: GPL-3.0-or-later
-- Pure boot/quit settings migration + validation (LAUNCH-ABOUT-MUTE 1.7).
-- Kept out of tv.lua to respect the 2400-line guard; no state or UI here.
local Config = require('config')
local M = {}

function M.apply(settings, saw)
  saw = saw or {}
  if settings.splash_seconds ~= 1 and settings.splash_seconds ~= 2 and settings.splash_seconds ~= 3 and settings.splash_seconds ~= 5 then settings.splash_seconds = 1 end
  if settings.splash_detail ~= true then settings.splash_detail = false end
  -- old splash=0 -> off; splash=1+detail=0 -> simple; splash=1 -> animation.
  -- A legacy fixture with only splash_seconds/splash_detail (no splash key)
  -- stays today's simple card; a fresh install defaults to the animation.
  if not saw.boot_anim then
    if saw.splash then
      if not settings.splash then settings.boot_anim = 'off'
      elseif settings.splash_detail == false then settings.boot_anim = 'simple'
      else settings.boot_anim = 'anim' end
    elseif saw.splash_seconds or saw.splash_detail then
      settings.boot_anim = 'simple'
    else
      settings.boot_anim = 'anim'
    end
  end
  if not Config.BOOT_ANIM_NAMES[settings.boot_anim] then settings.boot_anim = 'anim' end
  if not Config.BOOT_SPEED_NAMES[settings.boot_speed] then settings.boot_speed = 'standard' end
  if not Config.BOOT_FREQ_NAMES[settings.boot_freq] then settings.boot_freq = 'always' end
  if not Config.BOOT_SOUND_NAMES[settings.boot_sound] then settings.boot_sound = 'off' end
  if settings.quit_anim ~= true then settings.quit_anim = false end
  return settings
end

return M
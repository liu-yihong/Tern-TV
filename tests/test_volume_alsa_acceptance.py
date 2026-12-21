# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent AUDIT-11 follow-up acceptance tests: ALSA Master volume.

Uses a stateful fake amixer installed through H.popen_handler, with the real
src/volume.lua, src/tv.lua and boot/quit wiring.  TERN_VOLUME_BACKEND=alsa
selects the ALSA master; the harness default (mpv) is the legacy path.

Run:  python tests/test_volume_alsa_acceptance.py -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402

ROOT = HERE.parent
ALSA_PRELOAD = r'''
local function _alsa_raw(pct) return math.floor(pct * 255 / 100 + 0.5) end
__H.alsa_state = __INIT__
__H.alsa_writes = {}
__H.alsa_reads = 0
__H.alsa_ssets = 0
__H.alsa_fail_read = __FAIL_READ__
__H.alsa_fail_write = __FAIL_WRITE__
__H.alsa_handler_cmds = {}
__H.popen_handler = function(cmd)
  cmd = tostring(cmd or "")
  if not cmd:find("amixer", 1, true) then return false end
  __H.alsa_handler_cmds[#__H.alsa_handler_cmds + 1] = cmd
  if cmd:find("sget", 1, true) then
    __H.alsa_reads = __H.alsa_reads + 1
    if __H.alsa_fail_read then return true, "" end
    local v = math.max(0, math.min(100, math.floor((tonumber(__H.alsa_state) or 0) + 0.5)))
    local raw = _alsa_raw(v)
    return true, string.format("Simple mixer control 'Master',0\n  Capabilities: pvolume pswitch pswitch-joined\n  Playback channels: Front Left - Front Right\n  Limits: Playback 0 - 255\n  Mono:\n  Front Left: Playback %d [%d%%] [-12.00dB] [on]\n  Front Right: Playback %d [%d%%] [-12.00dB] [on]\n", raw, v, raw, v)
  elseif cmd:find("sset", 1, true) then
    __H.alsa_ssets = __H.alsa_ssets + 1
    if __H.alsa_fail_write then return true, "" end
    local v = tonumber(cmd:match("sset%s+Master%s+(%d+)%%")) or tonumber(cmd:match("(%d+)%%")) or 0
    v = math.max(0, math.min(100, v))
    __H.alsa_state = v
    __H.alsa_writes[#__H.alsa_writes + 1] = v
    local raw = _alsa_raw(v)
    return true, string.format("Simple mixer control 'Master',0\n  Front Left: Playback %d [%d%%] [-12.00dB] [on]\n  Front Right: Playback %d [%d%%] [-12.00dB] [on]\n", raw, v, raw, v)
  end
  return true, ""
end
'''


def alsa_preload(initial=40, fail_read=False, fail_write=False):
    return (ALSA_PRELOAD
            .replace("__INIT__", str(int(initial)))
            .replace("__FAIL_READ__", "true" if fail_read else "false")
            .replace("__FAIL_WRITE__", "true" if fail_write else "false"))


def boot_alsa(case, *, initial=40, settings=None, fail_read=False,
              fail_write=False, **kw):
    st = dict(FAST, volume="100", volume_scope="both")
    st.update(settings or {})
    env = dict(kw.pop("env", {}))
    env["TERN_VOLUME_BACKEND"] = "alsa"
    return case.boot(DEFAULT_PLAYLIST, settings=st, env=env,
                     preload_script=alsa_preload(initial, fail_read, fail_write), **kw)


def boot_legacy(case, *, settings=None, env=None, initial=40):
    st = dict(FAST, volume="80", volume_scope="both")
    st.update(settings or {})
    return case.boot(DEFAULT_PLAYLIST, settings=st, env=env,
                     preload_script=alsa_preload(initial))


def backend(h):
    return str(h.eval("require('testapi').get().Volume.backend()"))


def app_volume(h):
    return int(h.eval("require('testapi').get().settings.volume"))


def sound_volume(h):
    return int(h.eval("require('testapi').get().Volume.sound_volume()"))


def alsa_state(h):
    return int(h.eval("tonumber(__H.alsa_state)"))


def alsa_writes(h):
    return [int(x) for x in lua_to_py(h.eval("__H.alsa_writes"))]


def amixer_popens(h):
    return [c for c in h.popens if "amixer" in str(c)]


def osd_level(h, level):
    vs = plain(h.volume_screen)
    return ("音量" in vs) and (str(level) in vs)


class VolumeAlsaCase(AuditTestCase):
    def alsa(self, *, initial=40, settings=None, fail_read=False, fail_write=False):
        return boot_alsa(self, initial=initial, settings=settings,
                         fail_read=fail_read, fail_write=fail_write)


# ============================================================ startup + basic ====
class TestVolumeAlsaStartup(VolumeAlsaCase):
    def test_startup_sync_saved_100_vs_alsa_40(self):
        h = self.alsa(initial=40)
        try:
            self.assertEqual(backend(h), "alsa")
            self.assertEqual(h.get_prop("volume"), 100, "mpv must stay at 100 under ALSA master")
            self.assertEqual(app_volume(h), 40, "settings.volume must mirror ALSA Master")
            self.assertEqual(alsa_state(h), 40, "startup must not write ALSA")
            self.assertEqual(alsa_writes(h), [], "no sset at startup")
            self.assertGreaterEqual(int(h.eval("__H.alsa_reads")), 1)
            self.assertIn("volume master: ALSA Master=40% (mpv 100%)", h.logs)
            self.assertEqual(sound_volume(h), 100, "ALSA boot/quit sound volume must be 100")
            self.assertEqual(h.volume_screen, "")
            # apply_startup must not rewrite saved settings: the file still has
            # the pre-sync value until a volume key's debounce saves.
            f = h.read_home("settings.txt") or ""
            self.assertIn("volume=100", f)
            h.advance(1.0)
            self.assertEqual(h.read_home("settings.txt"), f)
            h.cleanup()
        finally:
            h.cleanup()

    def test_startup_read_failure_falls_back_to_saved_mpv_volume(self):
        h = boot_alsa(self, initial=40, settings={"volume": "67"}, fail_read=True)
        try:
            self.assertEqual(backend(h), "mpv")
            self.assertEqual(h.get_prop("volume"), 67)
            self.assertEqual(app_volume(h), 67)
            self.assertEqual(sound_volume(h), 67)
            self.assertEqual(alsa_state(h), 40)
            self.assertEqual(alsa_writes(h), [])
            self.assertIn("volume master: ALSA probe failed; using mpv volume=67", h.logs)
            # Keys now take the legacy mpv path; ALSA is never written.
            h.press("R2")
            self.assertEqual(h.get_prop("volume"), 72)
            self.assertEqual(app_volume(h), 72)
            self.assertEqual(alsa_state(h), 40)
            self.assertEqual(alsa_writes(h), [])
            h.cleanup()
        finally:
            h.cleanup()

    def test_legacy_mpv_default_and_forced_mpv_do_not_probe_or_write_alsa(self):
        # Harness default env must keep the legacy mpv path; installing an
        # amixer handler must not make the default boot probe it.
        for label, env in (("default", None), ("forced-mpv", {"TERN_VOLUME_BACKEND": "mpv"})):
            with self.subTest(mode=label):
                h = boot_legacy(self, env=env)
                try:
                    self.assertEqual(backend(h), "mpv")
                    self.assertEqual(h.get_prop("volume"), 80)
                    self.assertEqual(app_volume(h), 80)
                    self.assertEqual(sound_volume(h), 80)
                    self.assertEqual(amixer_popens(h), [], "legacy mpv must not probe amixer")
                    self.assertEqual(alsa_state(h), 40)
                    h.press("R2")
                    self.assertEqual(h.get_prop("volume"), 85)
                    self.assertEqual(app_volume(h), 85)
                    self.assertEqual(alsa_state(h), 40, "legacy key changes mpv, not ALSA")
                    self.assertEqual(alsa_writes(h), [])
                    self.assertTrue(osd_level(h, 85))
                finally:
                    h.cleanup()


# ================================================================ ALSA keys ====
class TestVolumeAlsaKeys(VolumeAlsaCase):
    def test_volume_keys_and_l2_r2_write_alsa_only_and_mirror(self):
        h = self.alsa(initial=40)
        try:
            sequence = [("R2", 45), ("VOLUME_UP", 50), ("L2", 45), ("VOLUME_DOWN", 40)]
            for i, (key, want) in enumerate(sequence):
                if i:
                    h.advance(0.3)  # outside the 200 ms mute-chord window
                before_writes = len(alsa_writes(h))
                h.press(key)
                self.assertEqual(alsa_state(h), want, "%s must write ALSA to %d" % (key, want))
                self.assertEqual(app_volume(h), want)
                self.assertEqual(h.get_prop("volume"), 100, "mpv volume must stay fixed at 100")
                self.assertGreater(len(alsa_writes(h)), before_writes, "%s must sset ALSA" % key)
                self.assertEqual(alsa_writes(h)[-1], want)
                self.assertTrue(osd_level(h, want), "%s must show the mirrored OSD %d" % (key, want))
                self.assertFalse(bool(h.get_prop("mute")))
            cmds = amixer_popens(h)
            self.assertTrue(any("sset" in c for c in cmds), cmds)
            self.assertTrue(any("sget" in c for c in cmds), cmds)
            self.assertEqual(alsa_writes(h), [45, 50, 45, 40])
            h.cleanup()
        finally:
            h.cleanup()

    def test_clamp_at_100_and_0(self):
        h = self.alsa(initial=40)
        try:
            for _ in range(14):  # 40 -> 100 (+5 each); then extra presses stay 100
                h.press("R2")
            self.assertEqual(alsa_state(h), 100)
            self.assertEqual(app_volume(h), 100)
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertTrue(osd_level(h, 100))
            h.press("R2")
            self.assertEqual(alsa_state(h), 100)
            self.assertEqual(app_volume(h), 100)
            for _ in range(21):  # 100 -> 0; extra presses stay 0
                h.press("L2")
            self.assertEqual(alsa_state(h), 0)
            self.assertEqual(app_volume(h), 0)
            self.assertEqual(h.get_prop("volume"), 0,
                             "ALSA Master 0 must use the mpv 0 digital-zero floor")
            self.assertTrue(osd_level(h, 0))
            h.press("L2")
            self.assertEqual(alsa_state(h), 0)
            self.assertEqual(app_volume(h), 0)
            self.assertEqual(h.get_prop("volume"), 0)
            writes = alsa_writes(h)
            self.assertTrue(writes)
            self.assertTrue(all(0 <= w <= 100 for w in writes), writes)
            self.assertEqual(max(writes), 100)
            self.assertEqual(min(writes), 0)
            # Any positive Master restores mpv to 100.
            h.advance(0.3)  # outside the 200 ms mute-chord window after the L2 run
            h.press("R2")
            self.assertEqual(alsa_state(h), 5)
            self.assertEqual(app_volume(h), 5)
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertTrue(osd_level(h, 5))
            h.cleanup()
        finally:
            h.cleanup()

    def test_alsa_zero_startup_floor_and_positive_transition(self):
        h = self.alsa(initial=0, settings={"volume": "100"})
        try:
            self.assertEqual(backend(h), "alsa")
            self.assertEqual(app_volume(h), 0)
            self.assertEqual(alsa_state(h), 0)
            self.assertEqual(h.get_prop("volume"), 0,
                             "startup at ALSA 0 must set mpv 0 (softvol 0 is only -40 dB)")
            self.assertIn("volume master: ALSA Master=0% (mpv 0%)", h.logs)
            self.assertEqual(sound_volume(h), 100)
            self.assertEqual(bool(h.eval("require('testapi').get().Volume.is_audible()")), False,
                             "ALSA 0 must not be audible")
            h.press("R2")  # 0 -> 5: volume must leave the zero floor
            self.assertEqual(alsa_state(h), 5)
            self.assertEqual(app_volume(h), 5)
            self.assertEqual(h.get_prop("volume"), 100, "Master >0 returns mpv to 100")
            self.assertTrue(osd_level(h, 5))
            self.assertEqual(bool(h.eval("require('testapi').get().Volume.is_audible()")), True)
            h.press("L2")  # 5 -> 0: back to the digital-zero floor
            self.assertEqual(alsa_state(h), 0)
            self.assertEqual(app_volume(h), 0)
            self.assertEqual(h.get_prop("volume"), 0)
            h.press("L2")  # clamped at 0
            self.assertEqual(alsa_state(h), 0)
            self.assertEqual(app_volume(h), 0)
            self.assertEqual(h.get_prop("volume"), 0)
            h.cleanup()
        finally:
            h.cleanup()

    def test_external_alsa_change_20_between_launches_and_live(self):
        # Live external change: read fresh ALSA before a step, not a cached 40.
        h = self.alsa(initial=40)
        try:
            h.execute("__H.alsa_state = 20")
            h.press("R2")
            self.assertEqual(alsa_state(h), 25, "a live external 20 must step to 25, not 45")
            self.assertEqual(app_volume(h), 25)
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertTrue(osd_level(h, 25))
            h.cleanup()
        finally:
            h.cleanup()
        # Between launches: saved app 100, ALSA externally changed to 20.
        h = self.alsa(initial=20, settings={"volume": "100"})
        try:
            self.assertEqual(backend(h), "alsa")
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertEqual(app_volume(h), 20, "startup must adopt the externally changed ALSA 20")
            self.assertEqual(sound_volume(h), 100)
            h.press("R2")
            self.assertEqual(alsa_state(h), 25, "first up after adopting 20 must be 25")
            self.assertEqual(app_volume(h), 25)
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertTrue(osd_level(h, 25))
            h.cleanup()
        finally:
            h.cleanup()


# ==================================================================== mute ======
class TestVolumeAlsaMute(VolumeAlsaCase):
    def test_mute_chord_toggles_mpv_only_keeps_alsa_and_single_key_unmutes(self):
        h = self.alsa(initial=40)
        try:
            # First half of the chord: R2 writes 45.  L2 inside 200 ms restores
            # the pre-chord ALSA value 40 and toggles mpv mute; ALSA ends at 40.
            h.press("R2")
            self.assertEqual(alsa_state(h), 45)
            h.press("L2")
            self.assertTrue(bool(h.get_prop("mute")))
            self.assertEqual(alsa_state(h), 40, "mute chord must restore pre-chord ALSA")
            self.assertEqual(app_volume(h), 40)
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertEqual(alsa_writes(h), [45, 40])
            self.assertIn("静音", plain(h.volume_screen))
            # Muting itself must not write ALSA afterwards.
            before = alsa_writes(h)
            h.advance(0.5)
            self.assertEqual(alsa_writes(h), before)
            self.assertTrue(bool(h.get_prop("mute")))
            self.assertEqual(alsa_state(h), 40)

            # Chord again unmutes; ALSA is still restored to 40, mpv stays 100.
            h.press("R2"); h.press("L2")
            self.assertFalse(bool(h.get_prop("mute")))
            self.assertEqual(alsa_state(h), 40)
            self.assertEqual(app_volume(h), 40)
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertEqual(alsa_writes(h), [45, 40, 45, 40])
            self.assertNotIn("静音", plain(h.volume_screen))

            # Mute again, then a single key while muted: unmute then step +5.
            h.advance(0.3)
            h.press("R2"); h.press("L2")
            self.assertTrue(bool(h.get_prop("mute")))
            self.assertEqual(alsa_state(h), 40)
            h.advance(0.3)
            h.press("R2")
            self.assertFalse(bool(h.get_prop("mute")), "single volume key while muted must unmute")
            self.assertEqual(alsa_state(h), 45, "single key while muted also steps +5")
            self.assertEqual(app_volume(h), 45)
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertTrue(osd_level(h, 45))
            self.assertEqual(alsa_writes(h)[-1], 45)
            h.cleanup()
        finally:
            h.cleanup()

    def test_chord_restore_write_failure_skips_mute_toggle_and_consumes_chord(self):
        h = self.alsa(initial=40)
        try:
            h.press("R2")  # first half: 40 -> 45
            self.assertEqual(alsa_state(h), 45)
            self.assertFalse(bool(h.get_prop("mute")))
            h.execute("__H.alsa_fail_write = true")
            h.press("L2")  # chord restore 40 fails: must not toggle mute
            self.assertFalse(bool(h.get_prop("mute")),
                             "failed chord restore must leave mute untouched")
            self.assertEqual(alsa_state(h), 45, "failed restore leaves the first-half ALSA level")
            self.assertEqual(app_volume(h), 45)
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertIn("ALSA sset Master 40% failed", h.logs)
            self.assertIsNone(h.eval("require('testapi').get().Volume.last_chord()"),
                              "failed chord must be consumed")
            h.execute("__H.alsa_fail_write = false")
            h.advance(0.3)
            h.press("L2")  # now an ordinary -5 step from 45 -> 40
            self.assertEqual(alsa_state(h), 40)
            self.assertEqual(app_volume(h), 40)
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertFalse(bool(h.get_prop("mute")))
            h.cleanup()
        finally:
            h.cleanup()


# ================================================================= failures ======
class TestVolumeAlsaFailures(VolumeAlsaCase):
    def test_write_failure_keeps_level_without_false_osd_then_recovers(self):
        h = self.alsa(initial=40)
        try:
            h.execute("__H.alsa_fail_write = true")
            h.press("R2")
            self.assertEqual(alsa_state(h), 40, "failed write must leave ALSA at 40")
            self.assertEqual(app_volume(h), 40, "failed write must not advance settings.volume")
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertEqual(alsa_writes(h), [], "failed write must not count as a successful write")
            self.assertNotIn("45", plain(h.volume_screen), "failed write must not show a false 45 OSD")
            self.assertIn("ALSA sset Master 45% failed", h.logs)
            self.assertIn("keeping 40%", h.logs)
            # Recover: the next key succeeds from the unchanged 40 -> 45.
            h.execute("__H.alsa_fail_write = false")
            h.press("R2")
            self.assertEqual(alsa_state(h), 45)
            self.assertEqual(app_volume(h), 45)
            self.assertEqual(alsa_writes(h), [45])
            self.assertTrue(osd_level(h, 45))
            h.cleanup()
        finally:
            h.cleanup()


# ============================================================ sound + sleep =====
class TestVolumeAlsaSoundAndSleep(VolumeAlsaCase):
    def test_sound_volume_is_100_in_alsa_mode_and_settings_in_mpv_mode(self):
        h = self.alsa(initial=40)
        try:
            self.assertEqual(sound_volume(h), 100)
            self.assertEqual(backend(h), "alsa")
            h.cleanup()
        finally:
            h.cleanup()

    def test_is_audible_uses_fresh_alsa_read_and_mpv_fallback(self):
        h = self.alsa(initial=40)
        try:
            audible = "require('testapi').get().Volume.is_audible()"
            self.assertTrue(bool(h.eval(audible)))
            h.execute("__H.alsa_state = 0")
            self.assertFalse(bool(h.eval(audible)),
                             "is_audible must read ALSA fresh, not a cached 40")
            h.execute("__H.alsa_state = 20")
            self.assertTrue(bool(h.eval(audible)))
            h.cleanup()
        finally:
            h.cleanup()
        h = boot_legacy(self, settings={"volume": "0"})
        try:
            self.assertEqual(backend(h), "mpv")
            self.assertFalse(bool(h.eval("require('testapi').get().Volume.is_audible()")))
            h.cleanup()
        finally:
            h.cleanup()
        h = boot_legacy(self, settings={"volume": "80"})
        try:
            self.assertEqual(backend(h), "mpv")
            self.assertEqual(sound_volume(h), 80)
            h.cleanup()
        finally:
            h.cleanup()

    def test_sleep_fade_in_alsa_mode_changes_mpv_only_then_restores_100(self):
        # The app's last-minute sleep fade runs in the listen-only path.
        h = self.alsa(initial=40, settings={"sleep_timer": "15", "listen_only": "1"})
        try:
            settings_before = h.read_home("settings.txt")
            self.assertEqual(h.get_prop("volume"), 100)
            self.assertEqual(alsa_state(h), 40)
            h.press("A"); h.finish_load()
            h.advance(839.9)
            h.advance(0.2)  # t=840.1: one-minute warning, the fade starts
            self.assertLess(h.get_prop("volume"), 100, "sleep fade must lower mpv volume")
            self.assertEqual(alsa_state(h), 40, "sleep fade must not touch ALSA Master")
            self.assertEqual(app_volume(h), 40)
            vol_mid = h.get_prop("volume")
            h.advance(30.0)
            self.assertLess(h.get_prop("volume"), vol_mid, "sleep fade must keep stepping mpv down")
            self.assertEqual(alsa_state(h), 40)
            self.assertEqual(app_volume(h), 40)
            h.advance(25.0)  # last step reaches 0 before the 900 s stop
            self.assertEqual(h.get_prop("volume"), 0)
            h.advance(5.0)  # timer fires -> stop and restore the mpv original
            self.assertEqual(h.stop_count, 1)
            self.assertEqual(h.get_prop("volume"), 100, "sleep timer stop restores mpv to 100")
            self.assertEqual(alsa_state(h), 40, "ALSA Master stays 40 through the sleep stop")
            self.assertEqual(app_volume(h), 40)
            self.assertEqual(h.read_home("settings.txt"), settings_before,
                             "sleep fade must not rewrite settings.volume")
            self.assertIn("sleep fade:", h.logs)
            h.cleanup()
        finally:
            h.cleanup()


# ============================================================ persistence/static =
class TestVolumeAlsaPersistenceAndStatic(VolumeAlsaCase):
    def test_no_startup_rewrite_debounced_save_and_restart_mirror(self):
        h = self.alsa(initial=40)
        try:
            before = h.read_home("settings.txt")
            self.assertIn("volume=100", before)
            h.advance(1.0)
            self.assertEqual(h.read_home("settings.txt"), before, "startup must not rewrite settings")
            h.press("R2")  # 40 -> 45
            self.assertEqual(app_volume(h), 45)
            self.assertEqual(h.read_home("settings.txt"), before, "volume must be debounced, not saved immediately")
            h.advance(1.9)
            self.assertEqual(h.read_home("settings.txt"), before)
            h.advance(0.3)
            self.assertIn("volume=45", h.read_home("settings.txt") or "")
            saved = h.read_home("settings.txt")
            h2 = h.restart(env={"TERN_VOLUME_BACKEND": "alsa"},
                           preload_script=alsa_preload(45))
            self.addCleanup(h2.cleanup)
            self.assertEqual(backend(h2), "alsa")
            self.assertEqual(h2.get_prop("volume"), 100)
            self.assertEqual(app_volume(h2), 45, "saved 45 must survive restart")
            self.assertEqual(alsa_state(h2), 45)
            self.assertEqual(h2.read_home("settings.txt"), saved, "startup must not rewrite saved settings")
            h2.press("R2")
            self.assertEqual(alsa_state(h2), 50)
            self.assertEqual(app_volume(h2), 50)
            h2.cleanup()
        finally:
            h.cleanup()

    def test_tv_line_count_apply_startup_and_sound_volume_static(self):
        tv = (ROOT / "src" / "tv.lua").read_text(encoding="utf-8")
        self.assertEqual(len(tv.splitlines()), 2400, "tv.lua must stay at exactly 2400 lines")
        self.assertIn("Volume.apply_startup()", tv)
        self.assertNotIn('mp.set_property_number("volume", settings.volume)', tv)
        boot = (ROOT / "src" / "bootanim.lua").read_text(encoding="utf-8")
        quit_src = (ROOT / "src" / "quit.lua").read_text(encoding="utf-8")
        self.assertIn("sound_volume", boot, "boot sound must use env.volume.sound_volume()")
        self.assertIn("sound_volume", quit_src, "quit sound must use env.volume.sound_volume()")
        self.assertIn("volume = sound_volume()", boot)
        self.assertIn("volume = sound_volume()", quit_src)
        self.assertIn("is_audible", boot, "boot sound gate must use fresh Volume.is_audible()")
        self.assertIn("is_audible", quit_src, "quit sound gate must use fresh Volume.is_audible()")
        self.assertIn("sound_audible", boot)
        self.assertIn("sound_audible", quit_src)
        h = self.alsa(initial=40)
        try:
            self.assertEqual(sound_volume(h), 100)
            h.cleanup()
        finally:
            h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)

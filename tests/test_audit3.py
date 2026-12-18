"""AUDIT-3 / user-feedback regressions for Tern TV (drives the real src/tv.lua).

Covers the follow-up issues reported after uiux6:
  * settings-tab underline clearance in the retro bitmap renderer (label raised,
    underline y46-47); channel tabs were fixed earlier.
  * the `end-file reason=stop` log line is explicitly marked as a normal,
    requested stop with an empty error as `none` (it is not an error).
  * configurable splash duration (default 1 s, options 1/2/3/5 s) and the
    `启动画面详情` option; AUDIT-3 UX-E: the checklist/progress shows the real
    already-loaded state from the first frame (no timer-driven staging).
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, plain, FAST  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402
from test_extras import open_settings, lines  # noqa: E402

SPLASH_RECORDER = BITMAP_RECORDER + r"""
_BITMAP_FILLS = {}
if ok and B and B.Canvas and not _BITMAP_FILLS_WRAPPED then
  _BITMAP_FILLS_WRAPPED = true
  local orig_fill = B.Canvas.fill
  B.Canvas.fill = function(self, x, y, w, h, key, ...)
    _BITMAP_FILLS[#_BITMAP_FILLS + 1] = { x = x, y = y, w = w, h = h, key = tostring(key) }
    return orig_fill(self, x, y, w, h, key, ...)
  end
end
"""


class TestSettingsTabUnderline(AuditTestCase):
    def test_amber_settings_tab_label_sits_above_the_underline(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "amber", "splash": "0", "timeout": 10},
                      preload_script=SPLASH_RECORDER)
        open_settings(h, "appearance")
        # Clear the recorder after navigation, then force one fresh settings frame.
        h.execute("_BITMAP_TEXTS = {}; _BITMAP_FILLS = {}")
        h.press("DOWN")
        texts = lua_to_py(h.eval("_BITMAP_TEXTS")) or []
        fills = lua_to_py(h.eval("_BITMAP_FILLS")) or []
        # The selected settings tab is 外观 at this point.
        sel = [t for t in texts if str(t.get("s")) == "外观"]
        self.assertTrue(sel, "selected settings tab label was not drawn")
        self.assertEqual(int(sel[0]["y"]), 30, "settings tab label must be raised to y30 (glyph rows 30-45)")
        under = [f for f in fills if int(f.get("y", -1)) == 47 and int(f.get("h", -1)) == 2
                 and str(f.get("key")) == "accent"]
        self.assertTrue(under, "selected settings tab underline missing at y47-48")
        # 16 px glyph rows 30..45; row 46 clear; underline rows 47..48.
        self.assertGreaterEqual(int(under[0]["y"]), int(sel[0]["y"]) + 17)


class TestEndFileStopLog(AuditTestCase):
    def test_requested_stop_is_logged_as_none_error_and_normal(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("A")
        h.finish_load()
        eid = h.entry_id()
        h.emit_end_file("stop", entry_id=eid)
        log = h.logs
        self.assertIn("end-file reason=stop error=none (stop requested; normal)", log)
        self.assertNotIn("end-file reason=stop error=\n", log,
                         "the old empty error= field read like stop=error")
        self.assertIn("end-file reason=stop", log)


class TestSplashFeedback(AuditTestCase):
    def _splash(self, extra=None):
        s = {"theme": "amber", "timeout": 10, "splash_seconds": "1"}
        if extra:
            s.update(extra)
        return self.boot(DEFAULT_PLAYLIST, settings=s,
                         env={"TERN_SPLASH_MS": None},  # empty => use settings duration
                         preload_script=SPLASH_RECORDER)

    def test_default_one_second_splash_shows_all_checks_complete_from_first_frame(self):
        """UX-E: the splash is drawn after everything has loaded; show the real
        completed state for the 1 s branding time instead of staged progress."""
        h = self._splash()
        texts = bitmap_texts(h)
        for needle in ("读取设置", "读取节目源", "载入频道", "恢复频道", "启动进度",
                       "准备就绪", "100%", "按任意键立即进入 · 1 秒"):
            self.assertIn(needle, texts, "splash detail missing %r at t=0" % needle)
        # The real loaded values are shown from the first frame.
        for value in ("琥珀终端", "main", "6 个 · 6 行", "央视 · CCTV-1"):
            self.assertIn(value, texts, "splash should show the real loaded value %r" % value)
        # No simulated staging: none of the old "reading..." headlines appear.
        for staged in ("正在读取设置…", "正在读取节目源…", "正在载入频道…", "正在恢复频道…", "►"):
            self.assertNotIn(staged, texts, "UX-E: staged progress must be gone")
        # All four check marks are drawn (accent squares at x=38, 6x6) at t=0.
        fills = lua_to_py(h.eval("_BITMAP_FILLS")) or []
        ticks = [f for f in fills if int(f.get("x", -1)) == 38 and int(f.get("w", -1)) == 6
                 and int(f.get("h", -1)) == 6 and str(f.get("key")) == "accent"]
        self.assertEqual(len(ticks), 4, "all four checks should be ticked from the first frame: %r" % ticks)
        # They stay complete for the whole branding time (no stage or % change).
        for dt in (0.4, 0.2, 0.2):
            reset_bitmap_texts(h); h.execute("_BITMAP_FILLS = {}")
            h.advance(dt)
            texts = bitmap_texts(h)
            self.assertIn("准备就绪", texts, "ready state missing after +%.1f s" % dt)
            self.assertIn("启动进度", texts, "progress area disappeared before the 1 s timer")
            self.assertIn("100%", texts, "progress should stay at the real 100%% after +%.1f s" % dt)
            self.assertNotIn("正在读取设置…", texts, "UX-E: staging must not come back")
            self.assertNotIn("正在读取节目源…", texts, "UX-E: staging must not come back")
        reset_bitmap_texts(h)
        h.advance(0.16)  # ~0.96 s: still the splash
        texts = bitmap_texts(h)
        self.assertIn("准备就绪", texts)
        self.assertIn("启动进度", texts, "progress area disappeared before the 1 s timer")
        reset_bitmap_texts(h)
        h.advance(0.16)
        self.assertNotIn("启动进度", bitmap_texts(h), "splash did not end at 1 s")
        self.assertIn("全部分组", "\n".join(bitmap_texts(h)), "retro list should replace the splash after 1 s")

    def test_detail_off_keeps_the_compact_brand_card(self):
        h = self._splash({"splash_detail": "0"})
        texts = bitmap_texts(h)
        self.assertIn("Tern TV", texts)
        self.assertIn("准备就绪", texts, "compact card shows the real ready state, not a fake stage")
        self.assertNotIn("正在读取设置…", texts, "UX-E: no simulated stage wording on the compact card")
        self.assertFalse(any(t == "启动进度" for t in texts), "detail off must not draw the checklist/progress")
        self.assertFalse(any(t == "读取设置" for t in texts), "detail off must not draw checklist rows")
        self.assertTrue(any(t.startswith("源: main") for t in texts), "compact card keeps the source line")
        reset_bitmap_texts(h)
        h.advance(1.1)
        self.assertIn("全部分组", "\n".join(bitmap_texts(h)), "compact splash still ends after the configured 1 s")

    def test_custom_three_second_splash_stays_until_three_seconds(self):
        h = self._splash({"splash_seconds": "3", "splash_detail": "1"})
        reset_bitmap_texts(h)
        h.advance(1.2)
        self.assertIn("启动进度", bitmap_texts(h), "3 s splash ended too early")
        self.assertIn("按任意键立即进入 · 2 秒", bitmap_texts(h), "3 s countdown should still show")
        reset_bitmap_texts(h)
        h.advance(1.9)  # 3.1 s total
        self.assertIn("全部分组", "\n".join(bitmap_texts(h)), "3 s splash should have ended after 3 s")
        reset_bitmap_texts(h)
        h.advance(0.15)
        self.assertNotIn("启动进度", bitmap_texts(h), "splash kept drawing after its 3 s deadline")
        # That advance may draw nothing (the list has no periodic timer), so force
        # one fresh frame: the list - not the splash - must be what renders now.
        h.press("DOWN")
        self.assertIn("全部分组", "\n".join(bitmap_texts(h)), "the list should keep drawing after the splash")
        self.assertNotIn("启动进度", bitmap_texts(h), "splash kept drawing after its 3 s deadline")

    def test_any_key_skips_the_splash_immediately(self):
        h = self._splash({"splash_seconds": "5", "splash_detail": "1"})
        self.assertIn("启动进度", bitmap_texts(h), "detail card should be up before the key press")
        reset_bitmap_texts(h)
        h.press("B")
        h.advance(0.2)
        self.assertIn("全部分组", "\n".join(bitmap_texts(h)), "any key should dismiss the splash")
        self.assertNotIn("启动进度", bitmap_texts(h), "splash kept drawing after dismiss")

    def test_appearance_rows_cycle_and_persist(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "amber", "splash": "0", "timeout": 10},
                      preload_script=BITMAP_RECORDER)
        open_settings(h, "appearance")
        self.assertIn("启动画面时长", bitmap_texts(h))
        self.assertIn("启动画面详情", bitmap_texts(h))
        h.press("DOWN", 3)  # 主题 -> 扫描线 -> 启动画面 -> 启动画面时长
        self.assertIn("← 1 秒 →", bitmap_texts(h))
        reset_bitmap_texts(h)
        h.press("RIGHT")
        self.assertIn("← 2 秒 →", bitmap_texts(h))
        self.assertIn("splash_seconds=2", h.read_home("settings.txt") or "")
        reset_bitmap_texts(h)
        h.press("DOWN")  # 启动画面详情
        self.assertIn("← 开 →", bitmap_texts(h))
        self.assertIn("A 切换", "\n".join(bitmap_texts(h)), "toggle rows advertise A 切换")
        reset_bitmap_texts(h)
        h.press("A")
        self.assertIn("← 关 →", bitmap_texts(h))
        self.assertIn("splash_detail=0", h.read_home("settings.txt") or "")
        reset_bitmap_texts(h)
        h.press("A")
        self.assertIn("splash_detail=1", h.read_home("settings.txt") or "")
        # The duration row is a value row: no A hint (A 确定 is for action rows only).
        reset_bitmap_texts(h)
        h.press("UP")
        text = "\n".join(bitmap_texts(h))
        for hint in ("A\n切换", "A\n确定", "A\n执行"):
            self.assertNotIn(hint.replace("\n", " "), text)

    def test_modern_theme_still_omits_splash_rows(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0", "timeout": 10})
        open_settings(h, "appearance")
        text = plain(h.screen)
        for missing in ("启动画面", "启动画面时长", "启动画面详情"):
            self.assertNotIn(missing, text, "modern appearance has no bitmap splash")

if __name__ == "__main__":
    unittest.main()

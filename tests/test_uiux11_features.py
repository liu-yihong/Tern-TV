# SPDX-License-Identifier: GPL-3.0-or-later
"""uiux11: line check, pinyin/English search, volume levelling and listen-only mode."""
import json
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import MULTILINE_PLAYLIST, DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, ALPHA, plain, m3u  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts  # noqa: E402
from test_extras import open_settings  # noqa: E402

TMP = HERE / ".tmp"
SEARCH_PL = m3u([
    ("重庆卫视", "重庆", "http://example.test/cq/1.m3u8"),
    ("CCTV-5", "央视", "http://example.test/5.m3u8"),
    ("湖南卫视", "湖南", "http://example.test/hn/1.m3u8"),
    ("凤凰中文", "香港", "http://example.test/fh/1.m3u8"),
    ("音乐频道", "音乐", "http://example.test/yy/1.m3u8"),
])


class TestPinyinSearch(AuditTestCase):
    def _match(self, h, name, query):
        code = '(function() local P=require("pinyin"); return P.match(%s, %s) end)()' % (
            json.dumps(name, ensure_ascii=False), json.dumps(query))
        return lua_to_py(h.eval(code))

    def test_pinyin_matcher_full_initials_mixed_polyphone_and_english(self):
        h = self.boot(SEARCH_PL, settings=FAST)
        cases = [
            ("重庆卫视", "chongqing"), ("重庆卫视", "zhongqing"),
            ("重庆卫视", "cq"), ("重庆卫视", "cqws"), ("重庆卫视", "chongq"),
            ("湖南卫视", "hunan"), ("湖南卫视", "hnws"),
            ("音乐频道", "yinyuepindao"), ("音乐频道", "yl"),
            ("CCTV-5", "cctv5"), ("CCTV-5", "CCTV"),
        ]
        for name, q in cases:
            with self.subTest(name=name, q=q):
                self.assertGreater(self._match(h, name, q), 0, "%s should match %s" % (name, q))
        for name, q in [("重庆卫视", "zzzz"), ("CCTV-5", "cq"), ("湖南卫视", "alpha")]:
            self.assertEqual(self._match(h, name, q), 0, "%s must not match %s" % (name, q))
        self.assertGreater(self._match(h, "重庆卫视", "chong qing"), 0)

    def test_search_menu_finds_pinyin_initials_and_plays_result(self):
        h = self.boot(SEARCH_PL, settings=FAST)
        h.press("START")
        h.press("A")  # UX-A: 搜索频道 is the first menu item
        self.assertIn("搜索频道", plain(h.screen))
        # keyboard starts at a (row 1, col 1): c, c, q.
        h.press("RIGHT", 2); h.press("A")
        h.press("DOWN"); h.press("RIGHT", 4); h.press("A")
        self.assertIn("cq", plain(h.screen))
        self.assertIn("找到 1 个频道", plain(h.screen))
        h.press("START")
        self.assertIn("重庆卫视", plain(h.screen))
        self.assertIn("重庆 · 1 条线路", plain(h.screen))
        h.press("A")
        self.assertEqual(h.last_load, "http://example.test/cq/1.m3u8")

    def test_search_english_query_and_retro_renderer(self):
        h = self.boot(SEARCH_PL, settings={"theme": "mono", "splash": "0", "timeout": 10},
                      preload_script=BITMAP_RECORDER)
        h.press("START"); h.press("A")  # UX-A: 搜索频道 is first
        joined = "\n".join(bitmap_texts(h))
        self.assertIn("搜索频道", joined, "retro search input screen missing")
        # Type c c t v 5 on the 5x10 keyboard.
        h.press("RIGHT", 2); h.press("A"); h.press("A")
        h.press("DOWN"); h.press("RIGHT", 7); h.press("A")
        h.press("DOWN"); h.press("LEFT", 8); h.press("A")
        h.press("DOWN"); h.press("A")
        joined = "\n".join(bitmap_texts(h))
        self.assertIn("cctv5", joined.lower())
        self.assertIn("找到 1 个频道", joined)
        h.press("START")
        joined = "\n".join(bitmap_texts(h))
        self.assertIn("CCTV-5", joined)
        self.assertIn("搜索结果", joined)
        h.press("A")
        self.assertEqual(h.last_load, "http://example.test/5.m3u8")

    def test_search_no_result_stays_safe_and_b_returns_to_input(self):
        h = self.boot(SEARCH_PL, settings=FAST)
        h.press("START"); h.press("A")  # UX-A: 搜索频道 is first
        # 'x' (keyboard row 3 col 4) matches no name in this fixture.
        h.press("DOWN", 2); h.press("RIGHT", 3); h.press("A")
        h.press("START")
        self.assertIn("没有找到匹配的频道", plain(h.screen))
        h.press("B")
        self.assertIn("搜索频道", plain(h.screen))
        self.assertIn("拼音可输入全拼", plain(h.screen))


class TestLineCheck(AuditTestCase):
    def _open_and_probe(self, h, retro=False):
        h.press("X")
        if retro:
            # Retro screens are painted as a bitmap, so the ASS overlay is empty.
            self.assertTrue(any("线路选择" in t for t in bitmap_texts(h)),
                            "retro line picker title missing from the bitmap frame")
        else:
            self.assertIn("线路选择", plain(h.screen))
        h.press("Y")
        self.assertEqual(len(h.async_calls), 1, "Y should start the first line probe")

    def test_line_check_measures_lines_persists_and_uses_fastest_line(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        self._open_and_probe(h)
        args = h.async_calls[0]["args"]["args"]
        self.assertEqual(args[0], "curl")
        self.assertIn(ALPHA[0], args)
        self.assertIn("--max-time", args)
        # AUDIT-3 P5: probe identity matches playback (default UA; no referrer).
        self.assertEqual(args[args.index("-A") + 1], "Mozilla/5.0")
        self.assertNotIn("-e", args)
        h.complete_subprocess(status=0, stdout="1.20\n")
        h.complete_subprocess(status=0, stdout="0.45\n")
        h.complete_subprocess(status=0, stdout="1.50\n")
        text = plain(h.screen)
        self.assertIn("线路 1 · 1.2 秒", text)
        self.assertIn("线路 2 · 0.5 秒 · 最快", text, "AUDIT-3 UX-C: fastest line is marked")
        self.assertIn("线路 3 · 1.5 秒", text)
        self.assertTrue((h.home / "line_times.txt").exists())
        self.assertIn(ALPHA[1], (h.home / "line_times.txt").read_text(encoding="utf-8"))
        h.press("B")
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[1])

    def test_line_check_failure_is_marked_and_survives_restart(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        self._open_and_probe(h)
        h.complete_subprocess(status=28, stdout="")
        h.complete_subprocess(status=0, stdout="0.80\n")
        h.complete_subprocess(status=0, stdout="1.10\n")
        self.assertIn("线路 1 · 超时", plain(h.screen))
        self.assertIn("线路 2 · 0.8 秒", plain(h.screen))
        self.assertIn("· 最快", plain(h.screen))
        h2 = h.restart()
        self.addCleanup(h2.cleanup)
        h2.press("X")
        toth = plain(h2.screen)
        self.assertIn("线路 1 · 超时", toth)
        self.assertIn("线路 2 · 0.8 秒", toth)

    def test_retro_picker_shows_line_time_and_y_hint(self):
        h = self.boot(MULTILINE_PLAYLIST, settings={"theme": "mono", "splash": "0", "timeout": 10},
                      preload_script=BITMAP_RECORDER)
        self._open_and_probe(h, retro=True)
        h.complete_subprocess(status=0, stdout="0.90\n")
        h.complete_subprocess(status=0, stdout="0.40\n")
        h.complete_subprocess(status=0, stdout="1.30\n")
        joined = "\n".join(bitmap_texts(h))
        self.assertIn("线路 2 · 0.4 秒", joined)
        self.assertIn("最快", joined, "AUDIT-3 UX-C: retro picker marks the fastest line")
        self.assertIn("Y 测线", joined, "the retro picker hint should advertise Y 测线")


class TestAudioAndListenOnly(AuditTestCase):
    def _backlight(self):
        TMP.mkdir(exist_ok=True)
        p = TMP / ("uiux11-backlight-" + uuid.uuid4().hex[:10] + ".txt")
        p.write_text("204\n", encoding="utf-8")
        self.addCleanup(lambda: p.unlink(missing_ok=True))
        return p

    def test_volume_level_toggle_sets_dynaudnorm(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        open_settings(h, "play")
        h.press("DOWN", 7)
        self.assertIn("音量均衡", plain(h.screen))
        h.press("A")
        self.assertIn("volume_level=1", h.read_home("settings.txt") or "")
        self.assertIn("音量均衡: 开", plain(h.screen))
        h.press("B"); h.press("B")
        h.press("A"); h.finish_load(); h.advance(0.1)
        self.assertEqual(h.get_prop("af"), "dynaudnorm")
        h.press("B"); h.advance(0.1)
        h.press("START"); h.press("DOWN", 3); h.press("A")
        h.press("DOWN", 7); h.press("A"); h.press("B"); h.press("B")
        self.assertIn("volume_level=0", h.read_home("settings.txt") or "")
        h.press("A"); h.finish_load(); h.advance(0.1)
        self.assertEqual(h.get_prop("af"), "")

    def test_listen_only_disables_video_and_backlight_then_restores_on_stop(self):
        bl = self._backlight()
        env = {"TERN_BACKLIGHT_PATH": bl.as_posix()}
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST, env=env)
        open_settings(h, "play")
        h.press("DOWN", 8)
        self.assertIn("只听模式", plain(h.screen))
        h.press("A")
        self.assertIn("listen_only=1", h.read_home("settings.txt") or "")
        self.assertIn("只听模式: 开", plain(h.screen))
        h.press("B"); h.press("B")
        h.press("A"); h.finish_load()
        self.assertEqual(h.get_prop("vid"), "no")
        # AUDIT-3 UX-F: the backlight now goes off after a 3 s warning, not at once.
        self.assertIn("只听模式 · 3 秒后关闭屏幕 · 任意键亮屏 · B 停止", plain(h.screen))
        self.assertEqual(bl.read_text(encoding="utf-8").strip(), "204")
        h.advance(3.1)
        self.assertEqual(bl.read_text(encoding="utf-8").strip(), "0")
        h.press("B"); h.advance(0.1)
        self.assertEqual(h.get_prop("vid"), "auto")
        self.assertEqual(bl.read_text(encoding="utf-8").strip(), "204")

    def test_listen_only_off_keeps_vid_auto(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A"); h.finish_load(); h.advance(0.1)
        self.assertEqual(h.get_prop("vid"), "auto")
        self.assertEqual(h.get_prop("af"), "")


if __name__ == "__main__":
    unittest.main()

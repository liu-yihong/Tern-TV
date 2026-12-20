# SPDX-License-Identifier: GPL-3.0-or-later
"""Audit regression tests for Tern TV (drives the real src/tv.lua in LuaJIT).

Every test asserts the *desired* behaviour from tern-tv/AUDIT.md, not today's
output.  See README.md next to this file for how to run.

    $env:PYTHONPATH = "$PWD/.tools/lupa"
    python tern-tv/tests/test_audit.py -v
"""
import os
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import (  # noqa: E402
    LuaHarness,
    HarnessTestCase,
    DEFAULT_PLAYLIST,
    MULTILINE_PLAYLIST,
    INTERLEAVED_PLAYLIST,
    KEEP,
    lua_to_py,
)

# ---------------------------------------------------------------- fixtures ---
CCTV = [
    "http://example.test/live/cctv1.m3u8",
    "http://example.test/live/cctv2.m3u8",
    "http://example.test/live/cctv3.m3u8",
    "http://example.test/live/cctv4.m3u8",
]
ALPHA = [
    "http://example.test/alpha/1.m3u8",
    "http://example.test/alpha/2.m3u8",
    "http://example.test/alpha/3.m3u8",
]
BETA = ["http://example.test/beta/1.m3u8", "http://example.test/beta/2.m3u8"]
GAMMA = ["http://example.test/gamma/1.m3u8"]

FAST = {"theme": "modern", "splash": "0", "timeout": 10}

POS_RE = re.compile(r"\\pos\((\d+),(\d+)\)")
ASS_TAG_RE = re.compile(r"\{[^}]*\}")


def m3u(entries):
    """entries: iterable of (name, group, url-or-list-of-urls)."""
    out = ["#EXTM3U"]
    for name, group, urls in entries:
        if isinstance(urls, str):
            urls = [urls]
        for url in urls:
            out.append('#EXTINF:-1 tvg-name="%s" group-title="%s",%s' % (name, group, name))
            out.append(url)
    return "\n".join(out) + "\n"


def channel_urls(name, count, group="测试", prefix="multi"):
    return ["http://example.test/%s/%s/%d.m3u8" % (prefix, name.lower(), i) for i in range(1, count + 1)]


EXTRA_PLAYLIST = m3u([
    ("Extra-1", "测试", "http://example.test/extra/1.m3u8"),
    ("Extra-2", "测试", "http://example.test/extra/2.m3u8"),
])


def ass_lines(screen):
    """Parse modern ASS overlay text into [{pos:(x,y)|None, text, raw}], skipping vector shapes."""
    out = []
    for raw in screen.splitlines():
        m = POS_RE.search(raw)
        pos = (int(m.group(1)), int(m.group(2))) if m else None
        text = ASS_TAG_RE.sub("", raw).strip()
        if text.startswith("m "):
            continue  # \\p1 vector drawing primitive
        if not text:
            continue
        out.append({"pos": pos, "text": text, "raw": raw})
    return out


def plain(screen):
    return "\n".join(line["text"] for line in ass_lines(screen))


class AuditTestCase(HarnessTestCase):
    def assertVisible(self, h, msg=None):
        self.assertTrue(h.screen_visible, ("expected a visible overlay; logs tail: %r" % h.log_lines()[-6:]) + (msg or ""))

    def lineWith(self, h, needle):
        for line in ass_lines(h.screen):
            if needle in line["text"]:
                return line
        self.fail("no overlay line containing %r\ntext: %s" % (needle, plain(h.screen)[:1500]))

    def selectedTexts(self, h):
        return [l["text"] for l in ass_lines(h.screen) if r"\b1" in l["raw"]]

    def plainLines(self, h):
        return [l["text"] for l in ass_lines(h.screen)]

    def lineStarting(self, h, prefix):
        for line in ass_lines(h.screen):
            if line["text"].startswith(prefix):
                return line
        self.fail("no overlay line starting with %r\ntext: %s" % (prefix, plain(h.screen)[:1500]))

    def selectedListLabel(self, h):
        """Text of the focused channel-list row (labels are drawn at x=102)."""
        for line in ass_lines(h.screen):
            if line["pos"] and line["pos"][0] == 102 and r"\b1" in line["raw"]:
                return line["text"]
        self.fail("no focused list row label found\ntext: %s" % plain(h.screen)[:1200])


# ============================================================ F1 cache ======
class TestF1CacheInvalidation(AuditTestCase):
    def test_mtime_change_invalidates_cache_on_restart(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self.assertIn("CCTV-2", h.screen)
        old_mtime = int(h.playlist_mtime())
        new_content = DEFAULT_PLAYLIST.replace("CCTV-2", "CCTV-9")  # same size
        h.set_playlist(new_content, mtime=old_mtime + 5)
        h2 = h.restart()
        self.addCleanup(h2.cleanup)
        self.assertIn("CCTV-9", h2.screen, "changed playlist must be re-read after restart")
        self.assertNotIn("CCTV-2", h2.screen, "stale cached channel list was served")
        self.assertNotIn("缓存命中", h2.logs)
        self.assertIn("缓存失效", h2.logs)

    def test_size_change_same_mtime_invalidates_cache(self):
        h = self.boot(DEFAULT_PLAYLIST)
        old_mtime = int(h.playlist_mtime())
        new_content = DEFAULT_PLAYLIST.replace("CCTV-2", "CCTV-7-extra")  # size grows
        h.set_playlist(new_content, mtime=old_mtime)  # mtime unchanged on purpose
        h2 = h.restart()
        self.addCleanup(h2.cleanup)
        self.assertIn("CCTV-7-extra", h2.screen, "size-only change must invalidate the cache")
        self.assertNotIn("CCTV-2", h2.screen)
        self.assertNotIn("缓存命中", h2.logs)

    def test_unchanged_cache_is_still_reused(self):
        h = self.boot(DEFAULT_PLAYLIST)
        h2 = h.restart()
        self.addCleanup(h2.cleanup)
        self.assertIn("缓存命中", h2.logs, "unchanged playlist should still use the cache")
        self.assertIn("CCTV-2", h2.screen)

    def test_other_source_reread_after_file_changed(self):
        old_other = m3u([("Other-旧", "其他", "http://example.test/other/old.m3u8")])
        new_other = m3u([("Other-新", "其他", "http://example.test/other/new.m3u8")])
        # main.m3u lives inside TERN_TV_DIR so the picker lists both sources:
        # [main.m3u (index 1), other.m3u (index 2)].
        h = self.boot(DEFAULT_PLAYLIST, tv_files={"other.m3u": old_other}, playlist_in_tv=True)
        h.press("START"); h.press("DOWN"); h.press("A")  # source picker (搜索频道 is first)
        h.press("DOWN"); h.press("A")   # other.m3u
        self.assertIn("Other-旧", plain(h.screen))
        # change the other source on disk (mtime + size change)
        other = h.tv_dir / "other.m3u"
        old_mtime = int(os.stat(other).st_mtime)
        other.write_text(new_other, encoding="utf-8")
        os.utime(other, (old_mtime + 10, old_mtime + 10))
        h.refresh_sources()
        # switch to main, then back to other
        h.press("START"); h.press("DOWN"); h.press("A"); h.press("A")            # 节目源 -> index 1 = main.m3u
        self.assertIn("CCTV-2", h.screen)
        h.press("START"); h.press("DOWN"); h.press("A"); h.press("DOWN"); h.press("A")  # other.m3u again
        self.assertIn("Other-新", plain(h.screen), "source opened earlier kept stale cached channels")
        self.assertNotIn("Other-旧", plain(h.screen))


# ============================================================ F2 recovery ===
class TestF2StreamRecovery(AuditTestCase):
    def _play(self, h, row_presses=()):
        for key in row_presses:
            h.press(key)
        h.press("A")
        eid = h.emit_start_file()
        h.emit_file_loaded(eid)
        h.emit_playback_restart(eid)
        return eid

    def test_eof_reconnects_same_line_once_then_fails_over(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        eid = self._play(h)
        self.assertEqual(h.loads(), [ALPHA[0]])
        h.emit_end_file("eof", entry_id=eid)
        self.assertEqual(len(h.loads()), 2, "first eof must reconnect to the same line once")
        self.assertEqual(h.loads()[-1], ALPHA[0])
        self.assertPlayMessage(h, "播放中断", "重连")
        eid2 = h.entry_id()
        self.assertGreater(eid2, eid)
        h.emit_start_file(eid2)
        h.emit_file_loaded(eid2)
        h.emit_playback_restart(eid2)
        h.emit_end_file("eof", entry_id=eid2)
        self.assertEqual(h.loads()[-1], ALPHA[1], "second eof on the same line must fail over to line 2")
        self.assertVisible(h)

    def test_error_fails_over_to_next_line(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        eid = self._play(h)
        h.emit_end_file("error", entry_id=eid)
        self.assertEqual(h.loads(), [ALPHA[0], ALPHA[1]])
        self.assertVisible(h)

    def test_stall_shows_buffering_then_switches_line_after_timeout(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        eid = self._play(h)
        h.advance(3.2)  # let banner expire; help strip stays
        self.assertNotIn("网络较慢，正在缓冲", h.screen)
        h.set_prop("paused-for-cache", True)
        self.assertNotIn("网络较慢，正在缓冲", h.screen, "buffering card must wait ~1 s before showing")
        h.advance(0.95)
        self.assertNotIn("网络较慢，正在缓冲", h.screen)
        h.advance(0.1)
        self.assertIn("网络较慢，正在缓冲", h.screen, "stalled stream must show the buffering card after ~1 s")
        self.assertNotIn("缓冲中", h.screen, "old buffering wording should be gone")
        m = re.search(r"(\d+) 秒后自动换到线路 2", plain(h.screen))
        self.assertTrue(m, "buffering card should show the countdown to the next line: %r" % plain(h.screen)[:400])
        first = int(m.group(1))
        self.assertEqual(h.loads(), [ALPHA[0]])
        h.advance(1.8)  # countdown should tick down while the stall continues
        m = re.search(r"(\d+) 秒后自动换到线路 2", plain(h.screen))
        self.assertTrue(m)
        self.assertLess(int(m.group(1)), first, "countdown did not decrease")
        h.advance(9.1)
        self.assertEqual(h.loads(), [ALPHA[0]], "must wait ~12 s before switching away from a stalled line")
        h.advance(0.2)
        self.assertEqual(h.loads()[-1], ALPHA[1], "stall must fail over to the next line after the buffer timeout")
        self.assertNotIn("网络较慢，正在缓冲", h.screen)

    def test_stall_recovery_clears_buffering_and_keeps_same_line(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        self._play(h)
        h.advance(3.2)
        h.set_prop("paused-for-cache", True)
        h.advance(0.95)
        self.assertNotIn("网络较慢，正在缓冲", h.screen)
        h.advance(0.1)
        self.assertIn("网络较慢，正在缓冲", h.screen)
        h.advance(5.0)
        h.set_prop("paused-for-cache", False)
        self.assertNotIn("网络较慢，正在缓冲", h.screen)
        h.advance(10.0)
        self.assertEqual(h.loads(), [ALPHA[0]], "a recovered stall must not switch lines later")

    def test_stall_with_auto_failover_off_shows_failure_dialog(self):
        settings = dict(FAST, auto_failover=False)
        h = self.boot(MULTILINE_PLAYLIST, settings=settings)
        self._play(h)
        h.advance(3.2)
        h.set_prop("paused-for-cache", True)
        h.advance(12.2)
        # AUDIT-2 N4: with no other line to try the card keeps its promise: it
        # waits up to 60 s (not 12 s) and says so on the card.
        text = plain(h.screen)
        self.assertIn("网络较慢，正在缓冲", text)
        self.assertIn("正在等待信号恢复，60 秒后停止", text,
                      "the single-line / auto-failover-off card should state the 60 s wait limit")
        self.assertNotIn("Alpha 暂时无法播放", text,
                         "must not give up after 12 s while the only line is still waiting")
        self.assertNotIn("秒后自动换到线路", text, "no line-switch countdown when there is no other line to try")
        self.assertEqual(h.loads(), [ALPHA[0]])
        h.advance(48.0)  # ~60 s total
        self.assertIn("Alpha 暂时无法播放", plain(h.screen), "should give up after the 60 s wait limit")
        self.assertNotIn("网络较慢，正在缓冲", h.screen)
        for label in ("重新连接", "播放下一个频道", "返回列表"):
            self.assertIn(label, h.screen)
        self.assertIn("自动换线已关闭", h.screen)
        self.assertEqual(h.loads(), [ALPHA[0]])

    def test_initial_connection_watchdog_still_fails_over(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        self.assertEqual(h.loads(), [ALPHA[0]])
        h.advance(10.2)
        self.assertEqual(h.loads()[-1], ALPHA[1])
        self.assertIn("watchdog timeout line 1", h.logs)

# ============================================================ F3 resilience =
class TestF3MalformedPlaylist(AuditTestCase):
    def test_lone_truncated_utf8_byte_does_not_crash_startup(self):
        bad_name = "坏频道".encode("utf-8") + b"\xe2"  # cut-off 3-byte UTF-8 character at EOL
        playlist = (b'#EXTM3U\n#EXTINF:-1 tvg-name="Bad" group-title="Test",' + bad_name +
                    b'\nhttp://example.test/bad.m3u8\n'
                    b'#EXTINF:-1 tvg-name="Good" group-title="Test",Good\n'
                    b'http://example.test/good.m3u8\n')
        h = self.boot(playlist)
        self.assertVisible(h)
        self.assertIn("坏频道", h.screen)
        self.assertIn("Good", h.screen)
        # keys were bound: the list is usable
        h.press("DOWN")
        h.press("A")
        self.assertEqual(h.loads(), ["http://example.test/good.m3u8"])

    def test_cleanText_handles_every_truncated_sequence(self):
        h = self.boot(DEFAULT_PLAYLIST)
        cases = [b"X\xe2", b"X\xe2\x80", b"X\xe2\x83", b"X\xe2\x8c", b"X\xe2\xaa", b"X\xe2\xac",
                 b"X\xc3", b"X\xf0\x9f", b"X\xef\xb8", b"X\xef\xbb", b"X\xf0"]
        for case in cases:
            bytes_lua = ",".join(str(b) for b in case)
            expr = ("require('data').new({log=function() end, getCwd=function() return '.' end, "
                    "CACHE_VERSION=2, SKIP_GROUP_MARK='更新时间'}).cleanText(string.char(" + bytes_lua + "))")
            out = h.eval_safe(expr)
            self.assertTrue(out.startswith("X"), "cleanText crashed/emptied on truncated bytes %r -> %r" % (case, out))

    def test_parse_error_is_caught_and_app_stays_usable(self):
        preload = "\n".join([
            "local Data = require('data')",
            "local orig_new = Data.new",
            "Data.new = function(ctx)",
            "  local d = orig_new(ctx)",
            "  d.parsePlaylist = function() error('injected parse failure') end",
            "  return d",
            "end",
        ])
        h = self.boot(DEFAULT_PLAYLIST, preload_script=preload)
        self.assertVisible(h)
        self.assertIn("无法读取节目源", h.screen)
        self.assertIn("节目源解析失败", h.screen)
        # keys are bound and dialogs work despite the load-time parse error
        h.press("X")
        self.assertIn("添加节目源", h.screen)
        h.press("B")
        self.assertIn("无法读取节目源", h.screen)
        h.press("DOWN")  # cycles first-run button, no crash
        self.assertVisible(h)

    def test_empty_playlist_file_shows_empty_state_not_black_screen(self):
        h = self.boot("")
        self.assertVisible(h)
        self.assertIn("还没有节目源", h.screen)


# ============================================================ F4 async IO ===
class TestF4NonBlockingNetwork(AuditTestCase):
    def _open_picker(self, h):
        h.press("START")
        h.press("DOWN")
        h.press("A")
        self.assertIn("节目源", h.screen)

    def _open_add(self, h, url="http://example.test/extra.m3u"):
        self._open_picker(h)
        h.set_env("TERN_SOURCE_ADD_PREFILL", url)
        h.press("X")
        self.assertIn("添加节目源", h.screen)

    def test_add_source_uses_async_subprocess_not_blocking_io(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self._open_add(h)
        h.reset_io_log()
        h.press("START")  # submit
        calls = h.async_calls
        self.assertEqual(len(calls), 1, "source add must launch one async subprocess")
        args = calls[0]["args"]
        self.assertIsInstance(args, dict, "mp.command_native_async must be given a command table")
        self.assertEqual(args.get("name"), "subprocess")
        argv = args.get("args") or []
        self.assertEqual(argv[0], "curl")
        self.assertIn("http://example.test/extra.m3u", argv)
        self.assertEqual(h.executes, [], "source add must not call blocking os.execute")
        self.assertFalse([c for c in h.popens if "curl" in c or "wget" in c],
                         "source add must not call blocking io.popen curl/wget")
        self.assertVisible(h)
        self.assertIn("正在下载", h.screen)

        # Simulate curl writing the .part file and reporting success.
        part = h.tv_dir / "extra.m3u.part.1"
        part.write_text(EXTRA_PLAYLIST, encoding="utf-8")
        h.set_tv_names(["extra.m3u"])  # the completed file will be listed after rename
        self.assertTrue(h.complete_subprocess(status=0, stdout=""))
        dest = h.tv_dir / "extra.m3u"
        self.assertTrue(dest.exists(), "validated download must be renamed into place")
        self.assertEqual(dest.read_text(encoding="utf-8"), EXTRA_PLAYLIST)
        self.assertFalse(part.exists(), ".part file must be removed after rename")
        self.assertNotIn("添加节目源", h.screen)
        self.assertIn("extra", plain(h.screen), "source picker should show the newly added source")
        self.assertTrue(h.async_calls[0]["done"])

    def test_add_source_curl_failure_falls_back_to_async_wget(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self._open_add(h)
        h.press("START")
        self.assertEqual(len(h.async_calls), 1)
        self.assertTrue(h.complete_subprocess(status=7, stderr="curl: (7) Failed to connect"))
        calls = h.async_calls
        self.assertEqual(len(calls), 2, "failed curl must fall back to wget")
        argv = calls[1]["args"].get("args") or []
        self.assertEqual(argv[0], "wget")
        self.assertEqual(h.executes, [])
        part = h.tv_dir / "extra.m3u.part.1"
        part.write_text(EXTRA_PLAYLIST, encoding="utf-8")
        h.set_tv_names(["extra.m3u"])
        self.assertTrue(h.complete_subprocess(status=0, stdout=""))
        dest = h.tv_dir / "extra.m3u"
        self.assertTrue(dest.exists(), "wget fallback should install the validated playlist")
        self.assertEqual(dest.read_text(encoding="utf-8"), EXTRA_PLAYLIST)
        self.assertNotIn("添加节目源", h.screen)
        self.assertIn("extra", plain(h.screen))

    def test_add_source_bad_download_message(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self._open_add(h)
        h.press("START")
        self.assertEqual(len(h.async_calls), 1)
        self.assertTrue(h.complete_subprocess(status=7, stderr="curl: (7) Failed to connect"))
        calls = h.async_calls
        self.assertEqual(len(calls), 2, "curl failure should fall back to wget")
        self.assertTrue(h.complete_subprocess(status=7, stderr="wget: unable to resolve host"))
        self.assertFalse((h.tv_dir / "extra.m3u").exists(), "a failed download must not become a source")
        self.assertIn("添加节目源", h.screen, "the add dialog should stay open for a retry")
        self.assertIn("没有下载成功。请检查网络和地址，再按 START 重试。", plain(h.screen))

    def test_add_source_rejects_html_download(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self._open_add(h, "http://example.test/badpage.m3u")
        h.press("START")
        part = h.tv_dir / "badpage.m3u.part.1"
        part.write_text("<!doctype html><html><body>404 not found</body></html>\n", encoding="utf-8")
        self.assertTrue(h.complete_subprocess(status=0, stdout=""))
        self.assertFalse((h.tv_dir / "badpage.m3u").exists(), "HTML error page must not become a source")
        self.assertFalse(part.exists(), "rejected .part file must be removed")
        self.assertIn("添加节目源", h.screen)
        text = plain(h.screen) + h.screen
        self.assertTrue(any(s in text for s in ("网页", "没有可用频道", "不是有效的节目源", "解析失败")),
                        "user should see why the download was rejected: %r" % text[-400:])

    def test_add_source_cancel_ignores_late_callback_and_removes_part(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self._open_add(h)
        h.press("START")
        part = h.tv_dir / "extra.m3u.part.1"
        part.write_text(EXTRA_PLAYLIST, encoding="utf-8")
        h.press("B")  # cancel while the async subprocess is still pending
        self.assertNotIn("添加节目源", h.screen)
        self.assertIn("节目源", h.screen)
        self.assertIn("已取消添加", h.screen)
        h.complete_subprocess(status=0, stdout="")
        self.assertFalse((h.tv_dir / "extra.m3u").exists(), "cancelled add must not install the source")
        self.assertFalse(part.exists(), "cancelled add must remove its .part file")
        self.assertNotIn("source added", h.logs)

    def test_update_sources_is_async_with_progress(self):
        other = m3u([("Other-1", "其他", "http://example.test/other/1.m3u8")])
        h = self.boot(DEFAULT_PLAYLIST, tv_files={"other.m3u": other})
        self._open_picker(h)
        h.reset_io_log()
        h.press("Y")  # update all sources
        calls = h.async_calls
        self.assertEqual(len(calls), 1, "update must launch one async subprocess")
        args = calls[0]["args"]
        self.assertIsInstance(args, dict)
        self.assertEqual(args.get("name"), "subprocess")
        argv = args.get("args") or []
        self.assertEqual(argv[0], "sh")
        self.assertTrue(str(argv[1]).endswith("update_sources.sh"), argv)
        self.assertTrue(str(argv[2]).endswith(".update_progress"), argv)
        self.assertTrue(str(argv[3]).endswith(".update_cancel"), argv)
        self.assertEqual(h.executes, [], "update must not block in os.execute")
        self.assertEqual(h.popens, [], "update must not block in io.popen")
        self.assertIn("正在准备更新", h.screen)

        prog = h.home / ".update_progress"
        prog.write_text("PROGRESS 1 8 extra.m3u\n", encoding="utf-8")
        h.advance(0.3)
        self.assertIn("正在更新 1/8：extra.m3u", plain(h.screen))
        prog.write_text("PROGRESS 2 8 other.m3u\n", encoding="utf-8")
        h.advance(0.26)
        self.assertIn("正在更新 2/8：other.m3u", plain(h.screen))

        # completion: updater reports main.m3u updated; current source must be re-read
        new_main = DEFAULT_PLAYLIST + '#EXTINF:-1 tvg-name="新频道" group-title="央视",新频道\nhttp://example.test/live/new.m3u8\n'
        h.write_playlist(new_main)
        h.refresh_sources()
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK main.m3u\nSUMMARY ok=1 fail=0\n"))
        self.assertIn("已更新 1 个节目源", plain(h.screen))
        h.press("B")  # close source picker -> returns to the menu that opened it
        self.assertIn("Tern TV 菜单", plain(h.screen))
        h.press("B")  # close menu -> list, re-read from the updated source
        self.assertIn("新频道", h.screen)

    def test_update_sources_cancel_sets_cancel_file(self):
        h = self.boot(DEFAULT_PLAYLIST)
        self._open_picker(h)
        h.press("Y")
        self.assertIn("正在准备更新", h.screen)
        h.press("B")
        self.assertIn("正在取消更新", h.screen)
        cancel = h.home / ".update_cancel"
        self.assertTrue(cancel.exists(), "B during update must write the updater cancel file")
        self.assertIn("cancel", cancel.read_text(encoding="utf-8", errors="replace"))
        self.assertTrue(h.complete_subprocess(status=0, stdout="CANCELLED ok=0 fail=1\n"))
        self.assertIn("已取消更新", h.screen)
        self.assertFalse(cancel.exists(), "cancel file should be cleaned up after completion")


# ============================================================ F5 stale events =
class TestF5StaleEvents(AuditTestCase):
    def test_b_during_connect_returns_to_list_and_ignores_late_file_loaded(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("A")
        eid = h.emit_start_file()
        self.assertEqual(h.loads(), [CCTV[0]])
        h.press("B")  # stop while connecting
        self.assertOnList(h)
        # late file-loaded for the stopped entry arrives; must not resurrect playback
        h.emit_file_loaded(eid)
        self.assertOnList(h, "late file-loaded resurrected the stopped stream")
        h.emit_playback_restart(eid)
        self.assertOnList(h)
        h.emit_end_file("stop", entry_id=eid)
        self.assertOnList(h)
        # list still responds to B/A
        h.press("DOWN")
        self.assertIn("CCTV-2", h.screen)

    def test_stale_file_loaded_does_not_cancel_new_line_watchdog_or_save_goodline(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        eid1 = h.emit_start_file()
        self.assertEqual(h.last_load, ALPHA[0])
        h.advance(10.2)  # line 1 watchdog fires -> line 2
        self.assertEqual(h.last_load, ALPHA[1])
        eid2 = h.entry_id()
        self.assertNotEqual(eid1, eid2)
        h.emit_start_file(eid2)
        h.advance(0.3)  # the connecting card is delayed by 0.3 s
        self.assertIn("正在连接", h.screen, "line 2 should show its connecting card while waiting for playback")
        # stale "loaded" event for line 1 arrives while line 2 is still connecting
        h.emit_file_loaded(eid1)
        self.assertIn("正在连接", h.screen, "stale file-loaded must not hide line 2's connecting state")
        goodlines = h.read_home("goodlines.txt") or ""
        self.assertNotIn(ALPHA[1], goodlines, "stale file-loaded must not save line 2 as tested-good")
        self.assertEqual(h.last_load, ALPHA[1])
        # line 2 must still have its own watchdog
        h.advance(10.2)
        self.assertEqual(h.last_load, ALPHA[2], "line 2's watchdog was cancelled by a stale file-loaded event")

    def test_stale_end_file_from_old_channel_does_not_skip_new_channel_line(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        eid1 = h.emit_start_file()
        h.advance(10.2)  # Alpha line 1 timeout -> Alpha line 2
        self.assertEqual(h.last_load, ALPHA[1])
        eid2 = h.entry_id()
        h.emit_start_file(eid2)
        # zap to Beta line 1
        h.press("R1")
        h.advance(0.45)  # AUDIT-2 N5: a D-pad press loads after 0.4 s without another press
        self.assertEqual(h.last_load, BETA[0])
        eid3 = h.entry_id()
        # old channel fails just as the new channel starts loading (before its start-file)
        h.emit_end_file("error", entry_id=eid1)
        self.assertEqual(h.last_load, BETA[0], "stale end-file skipped new channel's first line")
        h.emit_start_file(eid3)
        # even after start-file, old events (from Alpha line 2) are stale
        h.emit_end_file("error", entry_id=eid2)
        self.assertEqual(h.last_load, BETA[0], "stale end-file from previous entry advanced the new channel")
        # Beta line 1's own watchdog still works
        h.advance(10.2)
        self.assertEqual(h.last_load, BETA[1])

    def test_stale_playback_restart_is_ignored(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        eid1 = h.emit_start_file()
        h.press("R1")  # zap to Beta before Alpha loads
        h.advance(0.45)  # AUDIT-2 N5: zapping opens the new stream after 0.4 s quiet
        eid2 = h.entry_id()
        self.assertEqual(h.last_load, BETA[0])
        h.emit_start_file(eid2)
        h.advance(0.3)  # the connecting card is delayed by 0.3 s
        h.emit_playback_restart(eid1)  # stale Alpha "playing" event
        self.assertIn("正在连接", h.screen, "stale playback-restart hid the new stream's connecting state")
        self.assertNotIn(BETA[0], h.read_home("goodlines.txt") or "")
        h.emit_playback_restart(eid2)
        self.assertNotIn("正在连接", h.screen)
        self.assertIn(BETA[0], h.read_home("goodlines.txt") or "")


# ============================================================ F6 playback-restart =
class TestF6PlaybackRestart(AuditTestCase):
    def test_file_loaded_is_not_treated_as_playing(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("DOWN")  # CCTV-2
        h.press("A")
        eid = h.emit_start_file()
        h.emit_file_loaded(eid)
        h.advance(0.3)  # the connecting card is delayed by 0.3 s
        self.assertIn("正在连接", h.screen, "file-loaded alone must keep the connecting state")
        self.assertNotIn(CCTV[1], h.read_home("goodlines.txt") or "",
                         "opened-but-not-decoded stream must not be saved as a good line")
        resume = h.read_home("resume.txt") or ""
        self.assertNotIn(CCTV[1], resume, "resume must not be saved on file-loaded")
        h.emit_playback_restart(eid)
        self.assertNotIn("正在连接", h.screen)
        self.assertIn(CCTV[1], h.read_home("goodlines.txt") or "")
        self.assertIn(CCTV[1], h.read_home("resume.txt") or "")
        self.assertIn("playback-restart", h.logs)

    def test_file_loaded_without_playback_restart_still_times_out(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A")
        eid = h.emit_start_file()
        h.emit_file_loaded(eid)
        self.assertEqual(h.last_load, ALPHA[0])
        h.advance(10.2)
        self.assertEqual(h.last_load, ALPHA[1], "opened-only stream must still fail over on timeout")
        self.assertIn("watchdog timeout line 1", h.logs)

    def test_real_mpv_file_loaded_and_playback_restart_carry_no_entry_id(self):
        # mpv client.c only puts playlist_entry_id on start-file/end-file; the
        # file-loaded and playback-restart that follow a start-file have no id.
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("DOWN")  # CCTV-2
        h.press("A")
        eid = h.emit_start_file()
        h.advance(0.3)  # the connecting card is delayed by 0.3 s
        self.assertIn("正在连接", h.screen)
        h.emit_file_loaded(include_id=False)  # no playlist_entry_id in the event table
        self.assertIn("正在连接", h.screen, "a no-id file-loaded alone must keep the connecting card (F6)")
        self.assertNotIn(CCTV[1], h.read_home("goodlines.txt") or "")
        h.emit_playback_restart(include_id=False)  # no playlist_entry_id in the event table
        self.assertNotIn("正在连接", h.screen, "a no-id playback-restart after start-file must be accepted")
        self.assertIn(CCTV[1], h.read_home("goodlines.txt") or "",
                      "no-id playback-restart should save the good line")
        self.assertIn(CCTV[1], h.read_home("resume.txt") or "",
                      "no-id playback-restart should save resume")
        self.assertIn("play-to-loaded", h.logs, "no-id playback-restart should finish the play bench")
        self.assertIn("resume saved", h.logs)
        self.assertIn("playback-restart", h.logs)

    def test_no_id_playback_restart_before_any_start_file_is_ignored(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("A")
        h.advance(0.3)
        self.assertIn("正在连接", h.screen)
        # No start-file has arrived yet, so state.entryId is nil: a no-id event
        # cannot belong to the current stream and must be ignored.
        h.emit("playback-restart", {})
        self.assertIn("正在连接", h.screen, "no-id playback-restart before start-file must be ignored")
        self.assertNotIn(CCTV[0], h.read_home("goodlines.txt") or "")
        self.assertNotIn(CCTV[0], h.read_home("resume.txt") or "")
        self.assertNotIn("play-to-loaded", h.logs)
        self.assertIn("ignoring stale playback-restart", h.logs)
        # Once the real start-file arrives, a no-id playback-restart is accepted.
        h.emit_start_file()
        h.emit("playback-restart", {})
        self.assertNotIn("正在连接", h.screen)
        self.assertIn(CCTV[0], h.read_home("goodlines.txt") or "")
        self.assertIn("play-to-loaded", h.logs)

    def test_playback_restart_for_wrong_entry_is_ignored(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.press("A")
        eid = h.emit_start_file()
        h.emit_playback_restart(eid + 99)
        h.advance(0.3)  # the connecting card is delayed by 0.3 s
        self.assertIn("正在连接", h.screen)
        self.assertNotIn(CCTV[0], h.read_home("goodlines.txt") or "")
        h.emit_playback_restart(eid)
        self.assertNotIn("正在连接", h.screen)
        self.assertIn(CCTV[0], h.read_home("goodlines.txt") or "")


# ============================================================ F7 feedback =====
class TestF7PlaybackFeedback(AuditTestCase):
    def _playing(self, h, row_presses=()):
        for key in row_presses:
            h.press(key)
        h.press("A")
        h.finish_load()
        h.advance(3.2)  # banner expires; hint strip remains
        self.assertVisible(h)
        self.assertIn("换台", h.screen, "playback should start with the hint strip")

    def test_y_in_playback_keeps_overlay_and_hint_strip(self):
        h = self.boot(MULTILINE_PLAYLIST)
        self._playing(h)
        h.press("Y")
        self.assertPlayMessage(h, "已收藏 Alpha", "换台")
        self.assertIn("Alpha", h.read_home("favorites.txt") or "")
        h.advance(2.6)  # play-message timer expires
        self.assertVisible(h, "toast timer wiped the playback overlay")
        self.assertIn("换台", h.screen, "hint strip should remain after the message expires")
        self.assertNotIn("已收藏", h.screen)
        self.assertNotOnList(h, "playback feedback should not switch to the list screen")
        # second Y removes the favourite and still gives feedback
        h.press("Y")
        self.assertPlayMessage(h, "已取消收藏 Alpha", "换台")
        self.assertEqual((h.read_home("favorites.txt") or "").strip(), "")

    def test_x_on_single_line_channel_shows_toast_without_leaving_playback(self):
        h = self.boot(MULTILINE_PLAYLIST)
        self._playing(h, row_presses=("DOWN", "DOWN"))  # Gamma: one line
        self.assertEqual(h.last_load, GAMMA[0])
        h.press("X")
        self.assertPlayMessage(h, "这个频道只有 1 条线路", "换台")
        self.assertEqual(h.last_load, GAMMA[0], "single-line X must not reload or leave playback")
        h.advance(2.6)
        self.assertVisible(h, "toast timer erased the playback overlay")
        self.assertIn("换台", h.screen)
        self.assertNotIn("这个频道只有 1 条线路", plain(h.screen))
        self.assertNotOnList(h, "single-line X should keep playback, not show the list")

    def test_y_in_playback_keeps_info_card(self):
        h = self.boot(MULTILINE_PLAYLIST)
        self._playing(h)
        h.press("SELECT")  # hints -> hints + info
        self.assertIn("播放信息", h.screen, "first SELECT should add the info card; its title is 播放信息")
        self.assertIn("换台", h.screen, "hints stay visible in hints + info mode")
        h.press("Y")
        self.assertIn("已收藏 Alpha", plain(h.screen))
        self.assertIn("播放信息", h.screen)
        self.assertIn("换台", h.screen)
        h.advance(2.6)
        self.assertIn("播放信息", h.screen)
        self.assertIn("换台", h.screen)
        self.assertVisible(h)


# ============================================================ F8 recents ======
class TestF8RecentsOrderAndFavouriteTarget(AuditTestCase):
    def _recent_tab(self, h):
        h.press("LEFT")  # 央视 -> 最近
        self.assertIn("最近", h.screen)

    def test_y_in_playback_favourites_playing_channel_not_stale_row(self):
        h = self.boot(DEFAULT_PLAYLIST, recents=["CCTV-1", "CCTV-2", "CCTV-3", "CCTV-4"])
        self._recent_tab(h)
        h.press("DOWN"); h.press("DOWN")  # row 3 = CCTV-3
        h.press("A")
        self.assertEqual(h.last_load, CCTV[2])
        h.finish_load()
        self.assertEqual((h.read_home("recents.txt") or "").splitlines(),
                         ["CCTV-3", "CCTV-1", "CCTV-2", "CCTV-4"])
        h.press("Y")
        favourites = [ln for ln in (h.read_home("favorites.txt") or "").splitlines() if ln]
        self.assertEqual(favourites, ["CCTV-3"], "Y during playback must favourite the playing channel")
        self.assertIn("已收藏 CCTV-3", plain(h.screen))

    def test_zapping_in_recents_uses_frozen_order(self):
        h = self.boot(DEFAULT_PLAYLIST, recents=["CCTV-1", "CCTV-2", "CCTV-3", "CCTV-4"])
        self._recent_tab(h)
        h.press("DOWN"); h.press("DOWN")  # CCTV-3
        h.press("A")
        self.assertEqual(h.last_load, CCTV[2])
        h.finish_load()
        expected = [CCTV[1], CCTV[0], CCTV[3], CCTV[2]]  # CCTV-2, CCTV-1, CCTV-4, CCTV-3
        for want in expected:
            h.press("L1")
            h.advance(0.45)  # AUDIT-2 N5: a D-pad/L1 press loads after 0.4 s of quiet
            self.assertEqual(h.last_load, want, "recents order changed under the zapping cursor; loads=%r" % h.loads())

    def test_list_y_uses_current_selection(self):
        h = self.boot(DEFAULT_PLAYLIST, recents=["CCTV-1", "CCTV-2", "CCTV-3", "CCTV-4"])
        self._recent_tab(h)
        h.press("DOWN")  # row 2 = CCTV-2
        h.press("Y")
        self.assertIn("已收藏 CCTV-2", plain(h.screen))
        favourites = [ln for ln in (h.read_home("favorites.txt") or "").splitlines() if ln]
        self.assertEqual(favourites, ["CCTV-2"])


# ============================================================ F10 durability ===
class TestF10StateDurability(AuditTestCase):
    def test_state_files_written_atomically_through_tmp_and_rename(self):
        h = self.boot(DEFAULT_PLAYLIST)  # default timeout 20 s
        h.reset_io_log()
        h.press("Y")                 # favourites.txt
        h.press("A"); h.finish_load()  # recents/goodlines/resume
        h.press("B")                 # stop -> list
        h.press("START"); h.press("DOWN", 3); h.press("A")  # menu -> 设置 (搜索频道 first)
        h.press("DOWN"); h.press("RIGHT")  # 连接超时 20 -> 30
        self.assertIn("timeout=30", h.read_home("settings.txt") or "")
        for name in ("settings.txt", "favorites.txt", "recents.txt", "goodlines.txt", "resume.txt"):
            self.assertEqual(h.direct_writes(name), [],
                             "%s was opened for truncating write in place" % name)
            self.assertTrue(h.renames_to(name), "%s was never renamed from a temp file" % name)
            self.assertTrue(h.file_writes(name + ".tmp"),
                            "%s should be written to <name>.tmp first" % name)

    def test_volume_is_debounced_two_seconds_after_last_change(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0", "volume": 80})
        self.assertIn("volume=80", h.read_home("settings.txt") or "")
        h.press("R2")  # volume 80 -> 85
        self.assertEqual(h.get_prop("volume"), 85)
        self.assertIn("volume=80", h.read_home("settings.txt") or "", "volume saved immediately instead of debounced")
        h.advance(1.9)
        self.assertIn("volume=80", h.read_home("settings.txt") or "")
        h.press("R2")  # 85 -> 90, restarts the 2 s timer
        self.assertEqual(h.get_prop("volume"), 90)
        h.advance(1.9)
        self.assertIn("volume=80", h.read_home("settings.txt") or "", "debounce timer was not restarted on the second change")
        h.advance(0.3)
        self.assertIn("volume=90", h.read_home("settings.txt") or "", "volume not saved 2 s after the last change")

    def test_log_is_trimmed_at_startup_to_bounded_tail(self):
        lines = []
        for i in range(900):
            lines.append("12-17 10:00:00 " + "x" * 80 + " OLD_LINE_%04d" % i)
        lines[0] = "12-17 10:00:00 OLD_START_MARKER " + "z" * 60
        lines.append("12-17 10:00:00 " + "y" * 80 + " TAIL_MARKER_LAST")
        old_log = "\n".join(lines) + "\n"
        self.assertGreater(len(old_log), 65536)
        h = self.boot(DEFAULT_PLAYLIST, log_text=old_log)
        new_log = h.logs
        self.assertLess(len(new_log.encode("utf-8")), 65536, "tern.log was not trimmed at startup")
        self.assertGreater(len(new_log.encode("utf-8")), 20000, "tern.log trim dropped too much")
        self.assertNotIn("OLD_START_MARKER", new_log)
        self.assertNotIn("OLD_LINE_0000", new_log)
        self.assertIn("TAIL_MARKER_LAST", new_log, "trim must keep the newest tail")
        first = new_log.splitlines()[0]
        self.assertRegex(first, r"^\d\d-\d\d \d\d:\d\d:\d\d ", "trimmed log must start on a whole line")
        # AUDIT-2 N15: the startup log names the app build, not the old developer phase label.
        self.assertRegex(new_log, r"Tern TV 26\.12\.20b\+dev start — source=",
                         "startup log should carry the flight version (+dev in the harness), not 'Phase 1 start'")
        self.assertNotIn("Phase 1 start", new_log)
        self.assertTrue(h.renames_to("tern.log"), "log trim should rewrite atomically via rename")
        self.assertTrue(h.file_writes("tern.log.tmp"))


# ============================================================ F11 resume ======
class TestF11ResumeFallback(AuditTestCase):
    def test_resume_file_stores_url_key_and_group(self):
        h = self.boot(DEFAULT_PLAYLIST)
        h.press("DOWN")  # CCTV-2
        h.press("A"); h.finish_load()
        resume = h.read_home("resume.txt") or ""
        lines = [ln for ln in resume.splitlines() if ln]
        self.assertEqual(lines[0], CCTV[1], "legacy URL line must stay first")
        self.assertIn("key=CCTV-2", lines)
        self.assertIn("group=央视", lines)

    def test_resume_falls_back_to_key_and_group_when_url_rotated(self):
        h = self.boot(DEFAULT_PLAYLIST, settings={"theme": "modern", "splash": "0"})
        h.press("DOWN")  # CCTV-2
        h.press("A"); h.finish_load()
        self.assertIn(CCTV[1], h.read_home("resume.txt") or "")
        rotated = m3u([
            ("CCTV-1", "央视", "http://new.test/live/cctv1.m3u8"),
            ("CCTV-3", "央视", "http://new.test/live/cctv3.m3u8"),
            ("CCTV-4", "央视", "http://new.test/live/cctv4.m3u8"),
            ("CCTV-2", "央视", "http://new.test/live/cctv2.m3u8"),  # same key+group, new URL, row 4
            ("湖南卫视", "卫视", "http://new.test/live/hunan.m3u8"),
        ])
        h2 = h.restart(playlist=rotated)
        self.addCleanup(h2.cleanup)
        self.assertIn("CCTV-2", h2.screen)
        self.assertIn("上次播放", h2.screen, "resume should select the rotated channel by key+group")
        self.assertIn("►", h2.screen, "last-played channel should be marked")
        h2.press("A")
        self.assertEqual(h2.last_load, "http://new.test/live/cctv2.m3u8",
                         "resume did not fall back to key/group after URL rotation")

    def test_resume_falls_back_to_key_when_group_renamed(self):
        h = self.boot(DEFAULT_PLAYLIST)
        h.press("DOWN")  # CCTV-2, 央视
        h.press("A"); h.finish_load()
        rotated = m3u([
            ("CCTV-1", "央视频道", "http://new.test/live/cctv1.m3u8"),
            ("CCTV-3", "央视频道", "http://new.test/live/cctv3.m3u8"),
            ("CCTV-2", "央视频道", "http://new.test/live/cctv2.m3u8"),  # group renamed, key same
        ])
        h2 = h.restart(playlist=rotated)
        self.addCleanup(h2.cleanup)
        h2.press("A")
        self.assertEqual(h2.last_load, "http://new.test/live/cctv2.m3u8",
                         "resume should still find the channel by key alone")

    def test_legacy_url_only_resume_file_still_works(self):
        h = self.boot(DEFAULT_PLAYLIST, resume=CCTV[2] + "\n")
        self.assertIn("CCTV-3", h.screen)
        self.assertIn("上次播放", h.screen)
        h.press("A")
        self.assertEqual(h.last_load, CCTV[2])


# ============================================================ F13 schemes =====
SAFE_URLS = [
    "http://example.test/s/http.m3u8",
    "https://example.test/s/https.m3u8",
    "HTTP://example.test/s/upper.m3u8",
    "Https://example.test/s/mixed.m3u8",
    "rtmp://example.test/live/rtmp",
    "rtmps://example.test/live/rtmps",
    "rtmpt://example.test/live/rtmpt",
    "rtmpe://example.test/live/rtmpe",
    "rtsp://example.test/live/rtsp",
    "rtsps://example.test/live/rtsps",
    "rtp://239.0.0.1:5000",
    "udp://@239.0.0.1:5000",
    "srt://example.test:9000",
    "mms://example.test/live",
    "mmsh://example.test/live",
    "mmst://example.test/live",
]
UNSAFE_URLS = [
    "file:///etc/passwd",
    "av://lavfi:testsrc",
    "edl://0,0",
    "concat://http://example.test/a",
    "pipe:///tmp/x",
    "fd://3",
    "data://text/plain,hi",
    "javascript://example.test/%0aalert(1)",
    "ftp://example.test/a",
    "tcp://example.test:1234",
    "unix:///tmp/sock",
    "smb://example.test/share",
    "gopher://example.test/x",
]


def _data_parser(h, method="parsePlaylist"):
    expr = ("require('data').new({log=function() end, getCwd=function() return '.' end, "
            "CACHE_VERSION=2, SKIP_GROUP_MARK='更新时间'})." + method)
    return h.eval(expr)


def _as_channel_list(result):
    value = lua_to_py(result)
    return value if isinstance(value, list) else []


class TestF13UrlSchemeAllowlist(AuditTestCase):
    def test_isAllowedURL_exports(self):
        h = self.boot(DEFAULT_PLAYLIST)
        allowed = h.eval("require('data').isAllowedURL")  # module-level export
        for url in SAFE_URLS:
            self.assertTrue(allowed(url), "should allow %s" % url)
        for url in UNSAFE_URLS:
            self.assertFalse(allowed(url), "should reject %s" % url)
        schemes = lua_to_py(h.eval("require('data').URL_SCHEMES"))
        self.assertIsInstance(schemes, dict)
        for name in ("http", "https", "rtmp", "rtsp", "rtp", "udp"):
            self.assertTrue(schemes.get(name), "URL_SCHEMES should include %s" % name)
        for name in ("file", "av", "edl", "concat", "pipe", "fd", "data"):
            self.assertFalse(schemes.get(name), "URL_SCHEMES must not include %s" % name)
        # the per-instance export kept for data.new() callers still exists too
        self.assertTrue(_data_parser(h, "isAllowedURL")("http://example.test/a.m3u8"))

    def test_m3u_rejects_unsafe_schemes(self):
        h = self.boot(DEFAULT_PLAYLIST)
        entries = [("safe-%d" % i, "G", u) for i, u in enumerate(SAFE_URLS)]
        entries += [("evil-%d" % i, "G", u) for i, u in enumerate(UNSAFE_URLS)]
        channels = _as_channel_list(_data_parser(h, "parseM3U")(m3u(entries)))
        got = [c["url"] for c in channels]
        self.assertEqual(got, SAFE_URLS, "M3U parser must keep only allowlisted schemes, in order")

    def test_txt_rejects_unsafe_schemes(self):
        h = self.boot(DEFAULT_PLAYLIST)
        lines = ["G,#genre#"]
        for i, u in enumerate(SAFE_URLS):
            lines.append("safe-%d,%s" % (i, u))
        for i, u in enumerate(UNSAFE_URLS):
            lines.append("evil-%d,%s" % (i, u))
        channels = _as_channel_list(_data_parser(h, "parseTXT")("\n".join(lines)))
        got = [c["url"] for c in channels]
        self.assertEqual(got, SAFE_URLS, "TXT parser must keep only allowlisted schemes, in order")

    def test_unsafe_urls_never_reach_mpv(self):
        playlist = m3u([
            ("Safe-1", "G", SAFE_URLS[0]),
            ("Evil-file", "G", "file:///etc/passwd"),
            ("Evil-av", "G", "av://lavfi:testsrc"),
            ("Evil-edl", "G", "edl://0,0"),
            ("Safe-2", "G", "rtmp://example.test/live/rtmp"),
        ])
        h = self.boot(playlist)
        self.assertIn("Safe-1", h.screen)
        self.assertIn("Safe-2", h.screen)
        self.assertNotIn("Evil-file", h.screen)
        self.assertNotIn("file://", h.screen)
        h.press("A")
        self.assertEqual(h.loads(), [SAFE_URLS[0]])
        h.press("B")
        h.emit_end_file("stop")
        h.press("DOWN")
        h.press("A")
        self.assertEqual(h.loads()[-1], "rtmp://example.test/live/rtmp")
        for url in h.loads():
            self.assertIn(url, (SAFE_URLS[0], "rtmp://example.test/live/rtmp"))


# ============================================================ F16/F17 failover =
class TestF16F17LineGroupingAndFailover(AuditTestCase):
    def test_f17_interleaved_lines_form_one_row_and_fail_over(self):
        h = self.boot(INTERLEAVED_PLAYLIST, settings=FAST)
        labels = [l["text"] for l in ass_lines(h.screen) if l["pos"] and l["pos"][0] == 102]
        self.assertEqual(labels, ["Alpha", "Beta", "Gamma"],
                         "same-key non-adjacent lines must collapse into one row, first-seen order")
        self.assertEqual(sum(1 for l in ass_lines(h.screen) if l["text"] == "2 线路"), 2,
                         "the merged Alpha/Beta rows should show the 2 线路 value")
        self.assertIn("2 条线路", plain(h.screen), "side panel should show the merged line count")
        h.press("A")
        self.assertEqual(h.last_load, "http://example.test/alpha/1.m3u8")
        eid = h.finish_load()
        h.emit_end_file("error", entry_id=eid)
        self.assertEqual(h.last_load, "http://example.test/alpha/2.m3u8",
                         "interleaved Alpha line 2 must be reachable as failover")
        # Beta is now row 2; its interleaved line 2 must fail over too
        h.press("B")
        self.assertOnList(h)
        h.press("DOWN")
        h.press("A")
        self.assertEqual(h.last_load, "http://example.test/beta/1.m3u8")
        eid2 = h.finish_load()
        h.emit_end_file("error", entry_id=eid2)
        self.assertEqual(h.last_load, "http://example.test/beta/2.m3u8")

    def test_f16_per_line_mode_lists_each_line_but_fails_over_logically(self):
        settings = dict(FAST, row_mode="line")
        h = self.boot(INTERLEAVED_PLAYLIST, settings=settings)
        labels = [l["text"] for l in ass_lines(h.screen) if l["pos"] and l["pos"][0] == 102]
        self.assertEqual(labels, ["Alpha (1/2)", "Beta (1/2)", "Alpha (2/2)", "Gamma", "Beta (2/2)"],
                         "per-line mode should list one row per line")
        h.press("A")  # Alpha (1/2)
        self.assertEqual(h.last_load, "http://example.test/alpha/1.m3u8")
        eid = h.finish_load()
        h.emit_end_file("error", entry_id=eid)
        self.assertEqual(h.last_load, "http://example.test/alpha/2.m3u8",
                         "per-line mode must still fail over to the channel's other lines")

    def test_f16_per_line_mode_plays_selected_line_then_fails_over_to_sibling(self):
        settings = dict(FAST, row_mode="line")
        h = self.boot(INTERLEAVED_PLAYLIST, settings=settings)
        # rows: Alpha (1/2), Beta (1/2), Alpha (2/2), Gamma, Beta (2/2)
        h.press("DOWN"); h.press("DOWN")
        h.press("A")
        self.assertEqual(h.last_load, "http://example.test/alpha/2.m3u8",
                         "A on an Alpha (2/2) row should play line 2, not line 1")
        eid = h.finish_load()
        h.emit_end_file("error", entry_id=eid)
        self.assertEqual(h.last_load, "http://example.test/alpha/1.m3u8",
                         "failover from the second line should try the untried first line")


# ============================================================ U3 first run ====
class TestU3FirstRunEmptyState(AuditTestCase):
    def _focus_texts(self, h):
        return [l["text"] for l in ass_lines(h.screen) if "1c&H1F1810&" in l["raw"]]

    def test_first_run_copy_buttons_and_no_false_hints(self):
        h = self.boot(None)  # no playlist file at all
        self.assertVisible(h)
        screen = h.screen
        text = plain(screen)
        lines = self.plainLines(h)
        self.assertIn("还没有节目源", text)
        self.assertIn("下载推荐源后就可以开始看电视，需要联网。", text)
        for label in ("下载推荐源", "输入链接", "退出"):
            self.assertIn(label, lines)
        for hint in ("←→", "选择", "A", "确定"):
            self.assertIn(hint, lines, "first-run footer should show the button hints")
        self.assertNotIn("未找到直播源", text, "old dead-end copy should be replaced")
        self.assertNotIn("A 下载推荐源", text)
        self.assertNotIn("X 添加链接", text)
        for dead in ("Y 收藏", "L1/R1", "全部分组", "START", "收藏", "翻页"):
            self.assertNotIn(dead, text, "first-run screen must not show hints for buttons that do nothing")
        # default focus is the download button, and it is the only focused button
        self.assertIn("下载推荐源", self._focus_texts(h))
        self.assertNotIn("输入链接", self._focus_texts(h))
        self.assertNotIn("退出", self._focus_texts(h))

    def test_left_right_selects_buttons_and_x_opens_add_shortcut(self):
        h = self.boot(None)
        h.press("RIGHT")
        self.assertEqual(self._focus_texts(h), ["输入链接"])
        h.press("A")
        self.assertIn("添加节目源", h.screen)
        h.press("B")  # keeps the draft, returns to the first-run card
        self.assertIn("还没有节目源", h.screen)
        self.assertEqual(self._focus_texts(h), ["输入链接"], "first-run focus should be remembered")
        h.press("RIGHT")
        self.assertEqual(self._focus_texts(h), ["退出"])
        h.press("A")
        self.assertIn("退出 Tern TV？", plain(h.screen))
        self.assertIn("继续看", plain(h.screen))
        self.assertEqual(self._focus_texts(h), ["继续看"], "the safe choice (继续看) should be focused")
        h.press("B")
        self.assertIn("还没有节目源", h.screen)
        h.press("X")  # shortcut: X always opens the add dialog, independent of focus
        self.assertIn("添加节目源", h.screen)

    def test_a_downloads_recommended_source_and_opens_guovin_api(self):
        h = self.boot(None)
        h.press("A")
        calls = h.async_calls
        self.assertTrue(calls, "A on the first-run screen must start the recommended-source download")
        argv = calls[0]["args"].get("args") or []
        self.assertTrue(any("update_sources.sh" in str(a) for a in argv), argv)
        self.assertVisible(h)
        self.assertIn("正在准备更新", h.screen)
        # progress feedback in the first-run card
        (h.home / ".update_progress").write_text("PROGRESS 1 8 guovin_api\n", encoding="utf-8")
        h.advance(0.3)
        self.assertIn("正在更新 1/8：guovin_api", plain(h.screen))
        # the updater writes a usable playlist; completion opens guovin_api and returns to the list
        first = m3u([("FirstRun-1", "推荐", "http://example.test/firstrun/1.m3u8")])
        h.write_tv_file("guovin_api.m3u", first)
        h.refresh_sources()
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK guovin_api.m3u\nSUMMARY ok=1 fail=0\n"))
        self.assertIn("FirstRun-1", h.screen, "first-run download should open guovin_api and return to the list")
        self.assertNotIn("还没有节目源", h.screen)
        self.assertOnList(h)

    def test_b_cancels_first_run_update_with_toast(self):
        h = self.boot(None)
        h.press("A")
        h.press("B")  # cancel while the updater is busy
        self.assertIn("正在取消更新", plain(h.screen))
        self.assertTrue(h.complete_subprocess(status=0, stdout="CANCELLED ok=0 fail=1\n"))
        self.assertIn("已取消更新", plain(h.screen))
        self.assertIn("还没有节目源", h.screen)


# ============================================================ U7 scrolling ====
class TestU7ListScrolling(AuditTestCase):
    def test_source_list_scrolls_and_selection_stays_on_screen(self):
        tv_files = {("src%02d.m3u" % i): "#EXTM3U\n" for i in range(1, 20)}
        h = self.boot(DEFAULT_PLAYLIST, tv_files=tv_files)
        h.press("START"); h.press("DOWN"); h.press("A")  # source picker: src01..src19 + main (20 entries)
        lines = self.plainLines(h)
        self.assertEqual(lines[0], "节目源")
        self.assertIn("共 20 个", lines)
        for name in ("src01", "src13"):
            self.assertIn(name, lines)
        self.assertNotIn("src14", lines, "off-screen rows should not be drawn past the viewport")
        h.press("DOWN", 19)  # -> last entry: main (index 20)
        lines = self.plainLines(h)
        for name in ("src08", "src19"):
            self.assertIn(name, lines)
        self.assertIn("main", lines, "source list did not scroll its window")
        self.assertNotIn("src07", lines, "source list did not scroll its window")
        self.assertNotIn("src01", lines)
        self.assertIn("6 个频道", lines, "current source row should show its channel count")
        row = self.lineStarting(h, "main")
        self.assertIsNotNone(row["pos"])
        self.assertLessEqual(row["pos"][1], 700, "selected source row runs off the screen")
        self.assertIn(r"\b1", row["raw"], "last source should be the focused row")
        for line in ass_lines(h.screen):
            if line["pos"] and re.match(r"^(src\d+|main)\b", line["text"]):
                self.assertLessEqual(line["pos"][1], 700, "a source row is below the footer: %r" % line["text"])
        # L1 pages back; the new selection must be visible and on-screen
        h.press("L1")
        lines = self.plainLines(h)
        row = self.lineStarting(h, "src07")
        self.assertLessEqual(row["pos"][1], 700)
        self.assertIn(r"\b1", row["raw"])
        self.assertNotIn("main", lines)

    def test_l1_r1_page_move_uses_the_modern_13_row_window(self):
        entries = [("Ch-%03d" % i, "全部", "http://example.test/ch/%d.m3u8" % i) for i in range(1, 301)]
        h = self.boot(m3u(entries))
        self.assertOnList(h)
        self.assertEqual(self.selectedListLabel(h), "Ch-001")
        h.press("L1")  # already at the top: clamped, and must not raise a Lua error
        self.assertEqual(self.selectedListLabel(h), "Ch-001")
        h.press("R1")  # +13 rows -> row 14
        self.assertEqual(self.selectedListLabel(h), "Ch-014", "R1 should move by the modern 13-row window")
        self.assertOnList(h, "page move must keep the channel list on screen")
        self.assertIn("Ch-002", plain(h.screen), "page should scroll the window to rows 2..14")
        h.press("R1")  # +13 rows -> row 27
        self.assertEqual(self.selectedListLabel(h), "Ch-027")
        h.press("L1")  # -13 rows -> row 14
        self.assertEqual(self.selectedListLabel(h), "Ch-014")
        self.assertOnList(h)

    def test_line_picker_scrolls_and_selection_stays_on_screen(self):
        playlist = m3u([("Multi", "测试", channel_urls("Multi", 20))])
        h = self.boot(playlist)
        h.press("X")  # open line picker
        lines = self.plainLines(h)
        self.assertEqual(lines[0], "线路选择 — Multi")
        self.assertIn("20 条线路", lines)
        self.assertIn("线路 1", lines)
        self.assertIn("线路 13", lines)
        self.assertNotIn("线路 14", lines, "line picker should draw a 13-row window")
        self.assertIn("example.test", lines, "line rows should show the host name")
        self.assertNotIn("http://example.test", h.screen, "line picker should not print full URLs")
        h.press("DOWN", 19)  # -> line 20
        lines = self.plainLines(h)
        self.assertIn("线路 20", lines)
        self.assertIn("线路 8", lines)
        self.assertNotIn("线路 7", lines, "line picker did not scroll its window")
        self.assertNotIn("线路 1", lines)
        row = self.lineStarting(h, "线路 20")
        self.assertIsNotNone(row["pos"])
        self.assertLessEqual(row["pos"][1], 700, "selected line row runs off the screen")
        self.assertIn(r"\b1", row["raw"], "line 20 should be the focused row")
        rows = [l for l in ass_lines(h.screen) if l["pos"] and re.match(r"^线路 \d+$", l["text"])]
        self.assertEqual(len(rows), 13, "modern line picker should draw 13 rows")
        for line in rows:
            self.assertLessEqual(line["pos"][1], 700, "a line row is below the footer: %r" % line["text"])
        # L1 pages back 13 rows: line 7 must be selected and visible
        h.press("L1")
        lines = self.plainLines(h)
        row = self.lineStarting(h, "线路 7")
        self.assertLessEqual(row["pos"][1], 700)
        self.assertIn(r"\b1", row["raw"])
        self.assertIn("线路 19", lines)
        self.assertNotIn("线路 20", lines)

    def test_line_picker_opens_scrolled_to_remembered_good_line(self):
        playlist = m3u([("Multi", "测试", channel_urls("Multi", 20))])
        h = self.boot(playlist, goodlines={"Multi": "http://example.test/multi/multi/15.m3u8"})
        h.press("X")
        lines = self.plainLines(h)
        self.assertIn("线路选择 — Multi", lines)
        row = self.lineStarting(h, "线路 15")
        self.assertIn(r"\b1", row["raw"], "line picker should open focused on the remembered line")
        self.assertIn("►", lines, "remembered line should carry the ► mark")
        self.assertNotIn("线路 7", lines, "line picker should open scrolled to the remembered line")
        self.assertIn("线路 8", lines)
        h.press("A")
        self.assertEqual(h.last_load, "http://example.test/multi/multi/15.m3u8")


# ============================================================ U9 controls =====
class TestU9PlaybackControls(AuditTestCase):
    def _play_alpha(self, h):
        h.press("A")
        self.assertEqual(h.last_load, ALPHA[0])
        h.finish_load()
        h.advance(3.2)  # clear banner; hint strip remains
        return h.entry_id()

    def test_up_down_zap_channels_and_do_not_toggle_info(self):
        h = self.boot(MULTILINE_PLAYLIST)
        self._play_alpha(h)
        h.press("DOWN")
        h.advance(0.45)  # AUDIT-2 N5: zapping waits 0.4 s of quiet before loading
        self.assertEqual(h.last_load, BETA[0], "DOWN during playback should go to the next channel")
        self.assertNotIn("播放信息", h.screen, "DOWN must no longer toggle the info card")
        h.press("UP")
        h.advance(0.45)
        self.assertEqual(h.last_load, ALPHA[0], "UP during playback should go to the previous channel")
        self.assertNotIn("播放信息", h.screen, "UP must no longer toggle the info card")

    def test_dpad_zap_waits_for_quiet_and_coalesces_held_repeat(self):
        h = self.boot(MULTILINE_PLAYLIST)
        self._play_alpha(h)
        self.assertEqual(h.loads(), [ALPHA[0]])
        # AUDIT-2 N5: a press only updates the banner at once; the stream opens
        # after 0.4 s without another press.
        h.press("DOWN")
        self.assertEqual(h.loads(), [ALPHA[0]], "a single press must not open a stream immediately")
        self.assertIn("Beta", plain(h.screen), "the banner should preview the pending channel at once")
        h.advance(0.35)
        self.assertEqual(h.loads(), [ALPHA[0]], "no load before the 0.4 s quiet window has passed")
        h.advance(0.1)
        self.assertEqual(h.last_load, BETA[0], "after 0.4 s quiet the press should load the next channel")
        self.assertEqual(h.loads(), [ALPHA[0], BETA[0]])
        # A held D-pad repeats before the quiet window ever closes: only the last
        # channel should open, once. 20 repeats at 0.07 s from Beta (2) lands on
        # Alpha (1) in the frozen [Alpha, Beta, Gamma] zapping order.
        for _ in range(20):
            h.press("DOWN")
            h.advance(0.07)
        self.assertEqual(h.loads(), [ALPHA[0], BETA[0]],
                         "a held D-pad must not open a stream for every key repeat")
        self.assertIn("Alpha", plain(h.screen), "the banner should already show the pending channel")
        h.advance(0.4)
        self.assertEqual(h.last_load, ALPHA[0], "only the last channel of the hold should load")
        self.assertEqual(h.loads(), [ALPHA[0], BETA[0], ALPHA[0]],
                         "the whole held repeat should cause exactly one load")

    def test_left_right_switch_lines(self):
        h = self.boot(MULTILINE_PLAYLIST)
        self._play_alpha(h)
        h.press("RIGHT")
        self.assertEqual(h.last_load, ALPHA[1], "RIGHT during playback should switch to the next line")
        h.press("LEFT")
        self.assertEqual(h.last_load, ALPHA[0], "LEFT during playback should switch to the previous line")
        h.press("X")  # compatibility: X still cycles to the next line
        self.assertEqual(h.last_load, ALPHA[1])

    def test_select_cycles_hints_then_hints_plus_info_then_hidden(self):
        h = self.boot(MULTILINE_PLAYLIST)
        self._play_alpha(h)
        self.assertIn("换台", h.screen, "playback should start with the hint strip")
        h.press("SELECT")
        self.assertIn("播放信息", h.screen, "first SELECT should add the info card (title 播放信息)")
        self.assertIn("换台", h.screen, "first SELECT should keep the hint strip (hints + info)")
        h.press("SELECT")
        self.assertNotIn("播放信息", h.screen, "second SELECT should hide info")
        self.assertNotIn("换台", h.screen, "second SELECT should hide hints")
        self.assertFalse(h.screen_visible, "with hints and info off the playback overlay should be hidden")
        h.press("SELECT")
        self.assertIn("换台", h.screen, "third SELECT should cycle back to hints")
        self.assertNotIn("播放信息", h.screen)

    def test_b_stops_to_list_and_start_opens_menu_on_list(self):
        h = self.boot(MULTILINE_PLAYLIST)
        self._play_alpha(h)
        # uiux9: START is the previous-channel toggle in playback; B still stops.
        h.press("B")
        self.assertOnList(h, "B during playback should return to the channel list")
        h.press("START")
        self.assertIn("Tern TV 菜单", plain(h.screen), "START on the list should open the menu")
        h.press("B")
        self.assertOnList(h)

    def test_a_toggles_pause_without_reloading(self):
        h = self.boot(MULTILINE_PLAYLIST)
        self._play_alpha(h)
        loads_before = list(h.loads())
        h.press("A")
        self.assertIn("已暂停", h.screen)
        self.assertEqual(h.loads(), loads_before)
        h.press("A")
        self.assertNotIn("已暂停", h.screen)
        self.assertEqual(h.loads(), loads_before)


if __name__ == "__main__":
    unittest.main(verbosity=2)

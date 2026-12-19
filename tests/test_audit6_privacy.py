# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-6 T3: diagnostics URL path credentials must not leak.

The diagnostics export used Util.redact_text, which hid queries and userinfo
but kept Xtream-style path credentials (/live/<user>/<pass>/<id>.ts).  The
diagnostics-only helper now reduces every URL to scheme+host+port+extension;
redact_url/redact_text keep their old behaviour for the live log.
"""
from __future__ import annotations

import shutil
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_DIR = HERE.parent
SRC_DIR = PROJECT_DIR / "src"
REPO_ROOT = PROJECT_DIR.parent
LUPA_DIR = REPO_ROOT / ".tools" / "lupa"
if LUPA_DIR.is_dir() and str(LUPA_DIR) not in sys.path:
    sys.path.insert(0, str(LUPA_DIR))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lupa.luajit21 import LuaRuntime  # noqa: E402

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402

TMP = HERE / ".tmp"
ELL = "\u2026"  # the single-character ellipsis used by the diagnostic URL form


def _q(s):
    return '"' + str(s).replace('\\', '/').replace('"', '\\"') + '"'


def runtime():
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("package.path = " + _q(str(SRC_DIR) + "/?.lua;") + " .. package.path")
    return lua


def redact_url(lua, url):
    return str(lua.execute("return require('util').redact_url_path(...)", url))


def legacy_redact_url(lua, url):
    return str(lua.execute("return require('util').redact_url(...)", url))


def redact_diag_text(lua, text):
    return str(lua.execute("return require('util').redact_diagnostics_text(...)", text))


# ================================================================== util ======
class TestDiagnosticsUrlRedaction(unittest.TestCase):
    def test_audit6_four_rows(self):
        lua = runtime()
        cases = [
            ("http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts",
             "http://line.example.tv:8080/" + ELL + "/*.ts"),
            ("http://alice:S3cr3tPw@host.example/live.m3u8",
             "http://host.example/" + ELL + "/*.m3u8"),
            ("https://cdn.example/hls/index.m3u8?token=abc123&uid=9",
             "https://cdn.example/" + ELL + "/*.m3u8"),
            ("http://host.example/get.php?username=alice&password=S3cr3tPw",
             "http://host.example/" + ELL + "/*.php"),
        ]
        for bad, want in cases:
            with self.subTest(url=bad):
                got = redact_url(lua, bad)
                self.assertEqual(got, want)
                for secret in ("alice", "S3cr3tPw", "username=", "password=", "token="):
                    self.assertNotIn(secret, got, "diagnostic URL kept %r: %r" % (secret, got))

    def test_movie_and_series_xtream_forms(self):
        lua = runtime()
        cases = [
            ("http://line.example.tv:8080/movie/alice/S3cr3tPw/5678.mp4",
             "http://line.example.tv:8080/" + ELL + "/*.mp4"),
            ("http://line.example.tv:8080/series/alice/S3cr3tPw/999.mkv",
             "http://line.example.tv:8080/" + ELL + "/*.mkv"),
            ("http://line.example.tv:8080/series/alice/S3cr3tPw/abc/999.mp4?token=Z9",
             "http://line.example.tv:8080/" + ELL + "/*.mp4"),
        ]
        for bad, want in cases:
            with self.subTest(url=bad):
                got = redact_url(lua, bad)
                self.assertEqual(got, want)
                for secret in ("alice", "S3cr3tPw", "movie/", "series/", "token="):
                    self.assertNotIn(secret, got)

    def test_no_extension_ipv6_port_punctuation_and_uppercase_extension(self):
        lua = runtime()
        cases = [
            ("http://host.example/live/alice/S3cr3tPw/1234", "http://host.example/" + ELL),
            ("http://host.example:8443", "http://host.example:8443/" + ELL),
            ("http://[2001:db8::1]:8080/live/u/p/1.ts", "http://[2001:db8::1]:8080/" + ELL + "/*.ts"),
            ("http://host.example/path/stream.TS", "http://host.example/" + ELL + "/*.ts"),
            ("http://host.example/live/u/p/1.ts).", "http://host.example/" + ELL + "/*.ts"),
            ("https://host.example/download/file", "https://host.example/" + ELL),
        ]
        for bad, want in cases:
            with self.subTest(url=bad):
                self.assertEqual(redact_url(lua, bad), want)

    def test_text_helper_redacts_every_url_and_keeps_non_url_text(self):
        lua = runtime()
        text = ("2026-12-19 01:00:00 start plain text 保留中文\n"
                "open http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts now\n"
                "mirror http://alice:S3cr3tPw@host.example/live.m3u8 and "
                "http://line.example.tv:8080/movie/alice/S3cr3tPw/5678.mp4?token=T\n"
                "settings source=http://host.example/get.php?username=alice&password=S3cr3tPw\n"
                "end of log without a URL")
        got = redact_diag_text(lua, text)
        self.assertIn("2026-12-19 01:00:00 start plain text 保留中文", got)
        self.assertIn("open http://line.example.tv:8080/" + ELL + "/*.ts now", got)
        self.assertIn("mirror http://host.example/" + ELL + "/*.m3u8 and "
                      "http://line.example.tv:8080/" + ELL + "/*.mp4", got)
        self.assertIn("source=http://host.example/" + ELL + "/*.php", got)
        self.assertIn("end of log without a URL", got)
        for secret in ("alice", "S3cr3tPw", "username=", "password=", "token=",
                       "/live/", "/movie/", "get.php"):
            self.assertNotIn(secret, got, "diagnostic text kept %r: %r" % (secret, got))

    def test_redact_url_and_redact_text_keep_non_diagnostic_behaviour(self):
        lua = runtime()
        # The live log still uses redact_text/redact_url: path kept, query/userinfo hidden.
        self.assertEqual(legacy_redact_url(lua, "http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts"),
                         "http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts",
                         "redact_url must remain the old helper for non-diagnostics uses")
        self.assertEqual(legacy_redact_url(lua, "http://alice:S3cr3tPw@host.example/live.m3u8"),
                         "http://***@host.example/live.m3u8")
        self.assertEqual(legacy_redact_url(lua, "https://cdn.example/hls/index.m3u8?token=abc123&uid=9"),
                         "https://cdn.example/hls/index.m3u8?[redacted]")
        self.assertEqual(legacy_redact_url(lua, "http://host.example/get.php?username=alice&password=x"),
                         "http://host.example/get.php?[redacted]")
        old = str(lua.execute("return require('util').redact_text(...)",
                              "line http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts?token=T"))
        self.assertIn("/live/alice/S3cr3tPw/1234.ts?[redacted]", old)
        # The diagnostics helper is exported under both intuitive names.
        for name in ("redact_diagnostics_text", "redact_url_path", "redact_diagnostics_url"):
            self.assertEqual(str(lua.execute("return type(require('util')." + name + ")")),
                             "function", name + " should be exported")


# ================================================= diagnostics export wiring ====
def _open_about(case, env=None):
    h = case.boot(DEFAULT_PLAYLIST, settings=FAST, env=env or {})
    h.press("START"); h.press("DOWN", 4); h.press("A")  # About
    h.press("R1")  # 系统 tab
    return h


class TestDiagnosticsExportWiring(AuditTestCase):
    def test_y_export_redacts_xtream_path_credentials_from_settings_and_logs(self):
        diag = TMP / ("audit6-diag-" + uuid.uuid4().hex[:8])
        diag.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, diag, True)
        h = _open_about(self, env={"TERN_DIAG_DIR": diag.as_posix()})
        self.addCleanup(h.cleanup)
        h.write_home("settings.txt",
                     "source=http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts\nvolume=20\n")
        logs = [
            "2026-12-19 01:00:00 app line 001 http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts?token=LOGTOKEN",
            "2026-12-19 01:00:00 app line 002 http://line.example.tv:8080/movie/alice/S3cr3tPw/5678.mp4",
            "2026-12-19 01:00:00 app line 003 http://line.example.tv:8080/series/alice/S3cr3tPw/999.mkv",
            "2026-12-19 01:00:00 app line 004 PLAIN_LINE_KEEP_ME",
            "2026-12-19 01:00:00 app line 005 http://alice:S3cr3tPw@host.example/live.m3u8",
            "2026-12-19 01:00:00 app line 006 http://host.example/get.php?username=alice&password=S3cr3tPw",
        ]
        h.write_home("tern.log", "\n".join(logs) + "\n")
        h.write_home("launcher.log",
                     "2026-12-19 01:00:00 launcher line http://cdn.example/hls/index.m3u8?token=LAUNCHTOKEN\n")
        h.press("Y")  # export diagnostics
        files = list(diag.glob("tern-diagnostics-*.txt"))
        self.assertEqual(len(files), 1, "diagnostics export did not write a file")
        text = files[0].read_text(encoding="utf-8")
        self.assertIn("Tern TV 诊断信息", text)
        self.assertIn("URL 已缩短为协议+主机+端口+扩展名", text)
        # Settings + tern.log + launcher.log URLs reduce to scheme+host+port+extension.
        self.assertIn("http://line.example.tv:8080/" + ELL + "/*.ts", text)
        self.assertIn("http://line.example.tv:8080/" + ELL + "/*.mp4", text)
        self.assertIn("http://line.example.tv:8080/" + ELL + "/*.mkv", text)
        self.assertIn("http://host.example/" + ELL + "/*.m3u8", text)
        self.assertIn("http://host.example/" + ELL + "/*.php", text)
        self.assertIn("http://cdn.example/" + ELL + "/*.m3u8", text)
        # Non-URL content and settings survive.
        self.assertIn("PLAIN_LINE_KEEP_ME", text)
        self.assertIn("volume=20", text)
        self.assertIn("launcher line", text)
        # No credential material in any form.
        for secret in ("alice", "S3cr3tPw", "LOGTOKEN", "LAUNCHTOKEN", "username=",
                       "password=", "token=", "/live/", "/movie/", "/series/", "get.php"):
            self.assertNotIn(secret, text, "diagnostics export leaked %r" % secret)

    def test_export_also_redacts_when_util_is_only_reachable_by_require(self):
        # about.diagnostics_text(ctx) previously fell back to the old query-only
        # regex when ctx.Util was absent.  The T3 fallback must still reduce paths.
        lua = runtime()
        tmp = TMP / ("audit6-ctx-" + uuid.uuid4().hex[:8])
        home = tmp / "home"; home.mkdir(parents=True)
        diag = tmp / "diag"; diag.mkdir()
        self.addCleanup(shutil.rmtree, tmp, True)
        (home / "settings.txt").write_text(
            "source=http://line.example.tv:8080/live/alice/S3cr3tPw/1234.ts\nvolume=20\n", encoding="utf-8")
        (home / "tern.log").write_text(
            "app http://line.example.tv:8080/movie/alice/S3cr3tPw/5678.mp4\n", encoding="utf-8")
        (home / "launcher.log").write_text("launcher ok\n", encoding="utf-8")
        out = lua_to_py(lua.execute("""
          local home, diag = ...
          local ctx = {
            Config = { APP_VERSION='x', APP_BUILD='uiux25', HOME=home, APP_DIR=home,
                       SETTINGS_PATH=home .. '/settings.txt', W=1024, H=768 },
            state = {}, settings = { theme = 'modern' }, DIAG_DIR = diag,
            Overlays = { decoder_label = function() return '-' end, toast = function() end },
            SelfUpdate = { about_hint = function() return '检查新版本：A' end },
            BootAnim = {}, get_channels = function() return {} end,
            get_tabs = function() return {} end, list_sources = function() return {} end,
            render = function() end,
          }
          local A = require('about')
          return { text = A.diagnostics_text(ctx) }
        """, home.as_posix(), diag.as_posix()))
        text = out["text"]
        self.assertIn("http://line.example.tv:8080/" + ELL + "/*.ts", text)
        self.assertIn("http://line.example.tv:8080/" + ELL + "/*.mp4", text)
        for secret in ("alice", "S3cr3tPw", "/live/", "/movie/"):
            self.assertNotIn(secret, text, "diagnostics_text fallback leaked %r" % secret)


if __name__ == "__main__":
    unittest.main(verbosity=2)

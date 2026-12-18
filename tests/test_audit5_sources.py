# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-5 S2 regressions: link sources become refreshable and removable.

Covers link-source recording/replacement, update_sources.sh link parsing,
dynamic update totals, SELECT delete (confirm, built-in protection, current
source fallback), modern/retro hints, and the unchanged eight built-ins.

Run: python tern-tv/tests/test_audit5_sources.py -v
"""
import os
import re
import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py  # noqa: E402
from test_audit import AuditTestCase, FAST, EXTRA_PLAYLIST, m3u, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, footer_texts  # noqa: E402

PROJECT = HERE.parent
SCRIPT = PROJECT / "deploy" / "update_sources.sh"
CONFIG_LUA = PROJECT / "src" / "config.lua"
TMP = HERE / ".tmp"

BUILTINS = [
    ("guovin_api.m3u", "https://guovin.github.io/iptv-api/result.m3u"),
    ("guovin_full.m3u", "https://raw.githubusercontent.com/Guovin/iptv-api/gd/output/result.m3u"),
    ("yuechan_gntv.m3u", "https://raw.githubusercontent.com/YueChan/Live/main/GNTV.m3u"),
    ("yuechan_hunan.m3u", "https://raw.githubusercontent.com/YueChan/Live/main/Hunan.txt"),
    ("iptvorg_zho.m3u", "https://iptv-org.github.io/iptv/languages/zho.m3u"),
    ("iptvorg_hk.m3u", "https://iptv-org.github.io/iptv/countries/hk.m3u"),
    ("iptvorg_tw.m3u", "https://iptv-org.github.io/iptv/countries/tw.m3u"),
    ("iptvorg_us.m3u", "https://iptv-org.github.io/iptv/countries/us.m3u"),
]
BUILTIN_NAMES = [n for n, _ in BUILTINS]

OTHER_PLAYLIST = m3u([("Other-1", "其他", "http://example.test/other/1.m3u8")])
EXTRA_V2 = m3u([
    ("Extra-New-1", "新版", "http://example.test/extra-new/1.m3u8"),
    ("Extra-New-2", "新版", "http://example.test/extra-new/2.m3u8"),
])
CHANNEL_A = m3u([("Alpha-A", "甲", "http://example.test/a/1.m3u8")])
CHANNEL_B = m3u([("Bravo-B", "乙", "http://example.test/b/1.m3u8")])
CHANNEL_C = m3u([("Charlie-C", "丙", "http://example.test/c/1.m3u8")])


def _working_shell():
    """Return a POSIX sh that actually runs, or None (this Windows host)."""
    candidates = []
    for name in ("sh", "bash", "dash"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    for extra in (r"C:\Program Files\Git\usr\bin\sh.exe", r"C:\Program Files\Git\bin\bash.exe"):
        if os.path.exists(extra):
            candidates.append(extra)
    for exe in candidates:
        try:
            res = subprocess.run([exe, "-c", "printf ok"], capture_output=True, text=True, timeout=8)
        except Exception:
            continue
        if res.returncode == 0 and "ok" in res.stdout:
            return exe
    return None


_SHELL = _working_shell()


class SourceTestBase(AuditTestCase):
    def open_picker(self, h):
        h.press("START"); h.press("DOWN"); h.press("A")
        self.assertIn("节目源", plain(h.screen))

    def start_add(self, h, url):
        """Open the add dialog from the source picker, submit, and return .part."""
        h.set_env("TERN_SOURCE_ADD_PREFILL", url)
        before = len(h.async_calls)
        h.press("X")
        self.assertIn("添加节目源", plain(h.screen))
        h.press("START")
        calls = h.async_calls
        self.assertEqual(len(calls), before + 1, "START should launch one async download")
        argv = calls[-1]["args"].get("args") or []
        self.assertEqual(argv[0], "curl", "link downloads should use the async curl path first")
        self.assertIn(url, argv)
        self.assertIn("-o", argv)
        return Path(argv[argv.index("-o") + 1])

    def finish_add(self, h, part, content, dest_name=None):
        Path(part).parent.mkdir(parents=True, exist_ok=True)
        Path(part).write_text(content, encoding="utf-8")
        if dest_name is not None:
            names = sorted(p.name for p in h.tv_dir.iterdir()
                           if p.is_file() and p.suffix.lower() in (".m3u", ".m3u8", ".txt"))
            if dest_name not in names:
                names.append(dest_name)
            h.set_tv_names(names)
        self.assertTrue(h.complete_subprocess(status=0, stdout=""))

    def add_link(self, h, url, content, dest_name=None):
        part = self.start_add(h, url)
        if dest_name is None:
            dest_name = Path(part).name.split(".part.")[0]
        self.finish_add(h, part, content, dest_name)
        return dest_name

    def links_text(self, h):
        return h.read_home("sources_links.txt")

    def record_lines(self, h):
        return [ln for ln in (self.links_text(h) or "").splitlines() if ln]


# ======================================================= pure module checks ===
class TestLinkSourceRegistryModule(SourceTestBase):
    """linksources.lua: safe parsing, atomic record updates and reserved names."""

    def _links(self, h, expr):
        return lua_to_py(h.execute("local L = require('linksources'); " + expr))

    def _link_path(self, h):
        return str(h.home / "sources_links.txt").replace("\\", "/")

    def test_read_skips_malformed_unsafe_builtin_and_duplicate_records(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.write_home("sources_links.txt", "\n".join([
            "good.m3u\thttps://example.test/good.m3u",
            "bad/name.m3u\thttps://example.test/slash.m3u",
            "..m3u\thttps://example.test/dotdot.m3u",
            "/tmp/abs.m3u\thttps://example.test/abs.m3u",
            ".hidden.m3u\thttps://example.test/hidden.m3u",
            "notm3u.zip\thttps://example.test/zip.zip",
            "no-tab-line",
            "good.m3u\thttps://example.test/second-good.m3u",
            "dup.txt\thttps://example.test/good.m3u",
            "ftp.m3u\tftp://example.test/f.m3u",
            "space name.m3u\thttps://example.test/s.m3u",
            "urlspace.m3u\thttps://example.test/a b.m3u",
            "guovin_api.m3u\thttps://example.test/guovin.m3u",
            "upper.TXT\thttps://example.test/upper.txt?x=1&y=2",
            "extra.m3u\thttps://example.test/extra.m3u",
        ]) + "\n")
        recs = self._links(h, "return L.read(%s)" % h._lua_quote(self._link_path(h)))
        self.assertEqual([r["name"] for r in recs], ["good.m3u", "upper.TXT", "extra.m3u"])
        self.assertEqual(recs[0]["url"], "https://example.test/good.m3u")
        self.assertEqual(recs[1]["url"], "https://example.test/upper.txt?x=1&y=2")

    def test_record_is_atomic_and_replaces_without_duplicating_url_or_name(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.write_home("sources_links.txt", "other.m3u\thttps://example.test/other.m3u\n")
        lp = self._link_path(h)
        h.reset_io_log()
        ok = self._links(h, "return L.record(%s, 'extra.m3u', 'https://example.test/extra.m3u')"
                         % h._lua_quote(lp))
        self.assertEqual(self.links_text(h),
                         "other.m3u\thttps://example.test/other.m3u\n"
                         "extra.m3u\thttps://example.test/extra.m3u\n")
        self.assertTrue(h.renames_to("sources_links.txt"),
                        "links record must be written via temp file + rename (atomic)")
        self.assertEqual(h.direct_writes("sources_links.txt"), [],
                         "sources_links.txt must not be written directly")
        h.reset_io_log()
        self._links(h, "return L.record(%s, 'extra.m3u', 'https://example.test/extra.m3u')"
                   % h._lua_quote(lp))
        self.assertEqual(self.record_lines(h), [
            "other.m3u\thttps://example.test/other.m3u",
            "extra.m3u\thttps://example.test/extra.m3u",
        ], "recording the same URL/name again must not duplicate the record")
        self.assertTrue(ok)

    def test_record_with_new_name_for_known_url_moves_in_place_and_remove_only_target(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        h.write_home("sources_links.txt",
                     "a.m3u\thttps://example.test/a.m3u\nb.m3u\thttps://example.test/b.m3u\n")
        lp = self._link_path(h)
        self._links(h, "return L.record(%s, 'renamed.m3u', 'https://example.test/a.m3u')"
                   % h._lua_quote(lp))
        self.assertEqual(self.record_lines(h), [
            "renamed.m3u\thttps://example.test/a.m3u",
            "b.m3u\thttps://example.test/b.m3u",
        ])
        self._links(h, "return L.remove_name(%s, 'renamed.m3u')" % h._lua_quote(lp))
        self.assertEqual(self.record_lines(h), ["b.m3u\thttps://example.test/b.m3u"])
        removed = self._links(h, "return L.remove_name(%s, 'b.m3u')" % h._lua_quote(lp))
        self.assertTrue(removed, "removing the last record should report success")
        self.assertFalse((h.home / "sources_links.txt").exists(),
                         "the empty links file should be removed")

    def test_safe_names_builtin_protection_and_reserved_names(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        cases = {
            "ok.m3u": True, "ok.M3U8": True, "ok.txt": True, "a_b-c.2.m3u": True,
            "..m3u": False, "a..m3u": False, "a/b.m3u": False, "a b.m3u": False,
            ".hidden.m3u": False, "-dash.m3u": False, "noext": False, "x.zip": False,
            "": False,
        }
        for name, expected in cases.items():
            got = self._links(h, "return L.safe_name(%s)" % h._lua_quote(name))
            self.assertEqual(bool(got), expected, "safe_name(%r)" % name)
        self.assertTrue(self._links(h, "return L.is_builtin('guovin_api.m3u')"))
        self.assertTrue(self._links(h, "return L.is_builtin('/storage/roms/TV/GUOVIN_API.M3U')"))
        self.assertFalse(self._links(h, "return L.is_builtin('mine.m3u')"))
        h.execute("_tmp_recs = { { name = 'a.m3u', url = 'https://example.test/a.m3u' },"
                  " { name = 'b.m3u', url = 'https://example.test/b.m3u' } }")
        reserved = lua_to_py(h.execute(
            "return require('linksources').reserved_names(_tmp_recs, 'https://example.test/a.m3u')"))
        self.assertNotIn("a.m3u", reserved, "the URL being re-added may reuse its own name")
        self.assertIn("b.m3u", reserved, "another link record's name is reserved")
        for b in BUILTIN_NAMES:
            self.assertIn(b, reserved, "built-in name %s must be reserved" % b)


# ================================================= link add + replacement ====
class TestLinkSourceAddAndReplace(SourceTestBase):
    def test_add_link_records_name_tab_url_after_success(self):
        url = "https://example.test/lists/community.m3u"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.open_picker(h)
        part = self.start_add(h, url)
        self.assertEqual(Path(part).name, "community.m3u.part.1")
        self.assertFalse((h.home / "sources_links.txt").exists(),
                         "no link record may be written before the download succeeds")
        self.finish_add(h, part, EXTRA_PLAYLIST, "community.m3u")
        self.assertEqual((h.tv_dir / "community.m3u").read_text(encoding="utf-8"), EXTRA_PLAYLIST)
        self.assertEqual(self.links_text(h),
                         "community.m3u\thttps://example.test/lists/community.m3u\n",
                         "links file must be exactly name<TAB>url (bare TV_DIR name)")
        self.assertIn("已添加链接源：community.m3u", plain(h.screen))
        self.assertIn("community", plain(h.screen), "the new link source should be in the picker")
        self.assertFalse((h.tv_dir / "community_2.m3u").exists())

    def test_url_query_is_kept_in_the_record_but_stripped_for_the_file_name(self):
        url = "https://example.test/live/playlist.m3u?token=abc&x=1#frag"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.open_picker(h)
        part = self.start_add(h, url)
        self.assertEqual(Path(part).name, "playlist.m3u.part.1")
        self.finish_add(h, part, EXTRA_PLAYLIST, "playlist.m3u")
        self.assertTrue((h.tv_dir / "playlist.m3u").exists())
        self.assertEqual(self.links_text(h), "playlist.m3u\t" + url + "\n")

    def test_failed_or_rejected_download_leaves_no_file_and_no_record(self):
        url = "https://example.test/lists/broken.m3u"
        for mode in ("download-failed", "html-rejected"):
            with self.subTest(mode=mode):
                h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
                self.open_picker(h)
                part = self.start_add(h, url)
                if mode == "download-failed":
                    self.assertTrue(h.complete_subprocess(status=7, stdout=""))
                    self.assertEqual(len(h.async_calls), 2)
                    self.assertEqual((h.async_calls[-1]["args"].get("args") or ["wget"])[0], "wget")
                    self.assertTrue(h.complete_subprocess(status=7, stdout=""))
                else:
                    Path(part).write_text("<!doctype html><html><body>not a playlist</body></html>\n",
                                          encoding="utf-8")
                    self.assertTrue(h.complete_subprocess(status=0, stdout=""))
                self.assertFalse((h.tv_dir / "broken.m3u").exists())
                self.assertIsNone(self.links_text(h), "a failed/rejected link must not be recorded")
                self.assertIn("添加节目源", plain(h.screen), "the dialog should stay open for a retry")

    def test_unsafe_url_filename_falls_back_to_net_name(self):
        url = "https://example.test/lists/..m3u"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.open_picker(h)
        part = self.start_add(h, url)
        dest_name = Path(part).name.split(".part.")[0]
        self.assertRegex(dest_name, r"^net_\d+\.m3u$",
                         "a URL basename containing '..' must not become the file name")
        self.finish_add(h, part, EXTRA_PLAYLIST, dest_name)
        self.assertEqual(self.links_text(h), dest_name + "\t" + url + "\n")
        self.assertFalse((h.tv_dir / "..m3u").exists())

    def test_unknown_url_with_existing_manual_file_gets_unique_dest_then_replaces(self):
        manual = m3u([("Manual-1", "手动", "http://example.test/manual/1.m3u8")])
        url = "https://example.test/manual.m3u"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, tv_files={"manual.m3u": manual})
        self.open_picker(h)
        part = self.start_add(h, url)
        self.assertEqual(Path(part).name, "manual_2.m3u.part.1",
                         "an unrecorded existing manual file must not be clobbered")
        self.finish_add(h, part, EXTRA_PLAYLIST, "manual_2.m3u")
        self.assertEqual((h.tv_dir / "manual.m3u").read_text(encoding="utf-8"), manual,
                         "the pre-existing manual source must be untouched")
        self.assertEqual((h.tv_dir / "manual_2.m3u").read_text(encoding="utf-8"), EXTRA_PLAYLIST)
        self.assertEqual(self.links_text(h), "manual_2.m3u\t" + url + "\n")
        part = self.start_add(h, url)
        self.assertEqual(Path(part).name, "manual_2.m3u.part.1")
        self.finish_add(h, part, EXTRA_V2, "manual_2.m3u")
        self.assertEqual((h.tv_dir / "manual_2.m3u").read_text(encoding="utf-8"), EXTRA_V2)
        self.assertEqual((h.tv_dir / "manual.m3u").read_text(encoding="utf-8"), manual)
        self.assertFalse((h.tv_dir / "manual_3.m3u").exists())
        self.assertEqual(self.record_lines(h), ["manual_2.m3u\t" + url])

    def test_adding_same_url_twice_replaces_file_and_keeps_one_record(self):
        url = "https://example.test/lists/extra.m3u"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.open_picker(h)
        part = self.start_add(h, url)
        self.assertEqual(Path(part).name, "extra.m3u.part.1")
        self.finish_add(h, part, EXTRA_PLAYLIST, "extra.m3u")
        self.assertEqual(self.record_lines(h), ["extra.m3u\t" + url])
        self.assertIn("Extra-1", (h.tv_dir / "extra.m3u").read_text(encoding="utf-8"))

        part = self.start_add(h, url)
        self.assertEqual(Path(part).name, "extra.m3u.part.1",
                         "re-adding a known URL must reuse its original destination")
        self.finish_add(h, part, EXTRA_V2, "extra.m3u")
        self.assertEqual((h.tv_dir / "extra.m3u").read_text(encoding="utf-8"), EXTRA_V2,
                         "the known URL's file must be replaced by the new download")
        self.assertFalse((h.tv_dir / "extra_2.m3u").exists(), "re-adding must not create _2")
        self.assertFalse((h.tv_dir / "extra_3.m3u").exists())
        self.assertEqual(self.record_lines(h), ["extra.m3u\t" + url],
                         "re-adding must not duplicate the links record")
        text = plain(h.screen)
        self.assertIn("已更新链接源：extra.m3u", text)
        self.assertIn("共 2 个", text, "the picker should still list exactly two sources")

    def test_known_url_reuses_recorded_name_when_the_file_was_removed_externally(self):
        url = "https://example.test/lists/extra.m3u"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.open_picker(h)
        part = self.start_add(h, url)
        self.finish_add(h, part, EXTRA_PLAYLIST, "extra.m3u")
        (h.tv_dir / "extra.m3u").unlink()
        h.refresh_sources()
        part = self.start_add(h, url)
        self.assertEqual(Path(part).name, "extra.m3u.part.1",
                         "a recorded URL keeps its name even when the file is missing")
        self.finish_add(h, part, EXTRA_V2, "extra.m3u")
        self.assertEqual((h.tv_dir / "extra.m3u").read_text(encoding="utf-8"), EXTRA_V2)
        self.assertFalse((h.tv_dir / "extra_2.m3u").exists())
        self.assertEqual(self.record_lines(h), ["extra.m3u\t" + url])

    def test_link_name_colliding_with_builtin_gets_a_unique_destination(self):
        url = "https://example.test/mirror/guovin_api.m3u"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        self.open_picker(h)
        part = self.start_add(h, url)
        self.assertEqual(Path(part).name, "guovin_api_2.m3u.part.1",
                         "a link must not be named like one of the eight built-ins")
        self.finish_add(h, part, EXTRA_PLAYLIST, "guovin_api_2.m3u")
        self.assertFalse((h.tv_dir / "guovin_api.m3u").exists(),
                         "the built-in destination must stay untouched")
        self.assertEqual(self.links_text(h), "guovin_api_2.m3u\t" + url + "\n")

    def test_readding_the_current_link_source_reloads_its_channels_after_replace(self):
        url = "https://example.test/lists/extra.m3u"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, playlist_in_tv=True)
        self.open_picker(h)
        part = self.start_add(h, url)
        self.finish_add(h, part, EXTRA_PLAYLIST, "extra.m3u")
        h.press("A")
        self.assertIn("Extra-1", plain(h.screen))
        self.assertIn("source=" + str(h.tv_dir / "extra.m3u").replace("\\", "/"),
                      h.read_home("settings.txt") or "")
        self.open_picker(h)
        part = self.start_add(h, url)
        self.assertEqual(Path(part).name, "extra.m3u.part.1")
        self.finish_add(h, part, EXTRA_V2, "extra.m3u")
        self.assertIn("已更新链接源：extra.m3u", plain(h.screen))
        self.assertFalse((h.tv_dir / "extra_2.m3u").exists())
        h.press("B")
        h.press("B")
        text = plain(h.screen)
        self.assertIn("Extra-New-1", text, "the replaced current source must be reloaded")
        self.assertNotIn("Extra-1", text, "stale channels from the old link file are still shown")
        self.assertEqual(self.record_lines(h), ["extra.m3u\t" + url])


# ================================================================ deletion ===
class TestSourceDeletion(SourceTestBase):
    def test_select_on_all_eight_builtins_is_protected(self):
        tv_files = {name: EXTRA_PLAYLIST for name in BUILTIN_NAMES}
        links = "guovin_api.m3u\thttps://example.test/guovin.m3u\n"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, tv_files=tv_files,
                      home_files={"sources_links.txt": links})
        self.open_picker(h)
        for idx, name in enumerate(sorted(BUILTIN_NAMES)):
            text = plain(h.screen)
            self.assertIn("共 9 个", text, "8 built-ins + the current main.m3u should be listed")
            self.assertIn(name.rsplit(".", 1)[0], text, "row %d should be %s" % (idx + 1, name))
            h.press("SELECT")
            text = plain(h.screen)
            self.assertIn("内置节目源不能删除", text, "%s should be protected" % name)
            self.assertNotIn("删除节目源？", text, "built-ins must not open the delete confirm")
            self.assertTrue((h.tv_dir / name).exists(), "%s was deleted" % name)
            h.press("DOWN")
        h.press("SELECT")
        text = plain(h.screen)
        self.assertIn("无法删除：不在节目源目录中", text)
        self.assertNotIn("删除节目源？", text)
        self.assertEqual(self.links_text(h), links, "a protected record must not be touched")
        self.assertEqual(len(list(h.tv_dir.glob("*.m3u"))), 8)

    def test_select_user_source_confirms_cancel_then_deletes_file_and_record(self):
        keep_text = m3u([("Keep-1", "保留", "http://example.test/keep/1.m3u8")])
        links = ("extra.m3u\thttps://example.test/extra.m3u\n"
                 "keep.txt\thttps://example.test/keep.txt\n")
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      tv_files={"extra.m3u": EXTRA_PLAYLIST, "keep.txt": keep_text},
                      home_files={"sources_links.txt": links})
        self.open_picker(h)
        self.assertIn("extra", plain(h.screen))
        h.press("SELECT")
        text = plain(h.screen)
        self.assertIn("删除节目源？", text)
        self.assertIn("extra.m3u", text, "the confirmation must name the file")
        self.assertIn("取消", text); self.assertIn("删除", text)
        self.assertTrue((h.tv_dir / "extra.m3u").exists(), "nothing is deleted before confirming")
        self.assertEqual(self.links_text(h), links, "the links record survives a pending confirm")
        h.press("A")
        self.assertIn("节目源", plain(h.screen))
        self.assertTrue((h.tv_dir / "extra.m3u").exists(), "the default (cancel) choice must not delete")
        self.assertEqual(self.links_text(h), links)
        h.press("SELECT")
        self.assertIn("删除节目源？", plain(h.screen))
        h.press("RIGHT")
        h.press("A")
        self.assertFalse((h.tv_dir / "extra.m3u").exists(), "confirmed delete should remove the file")
        self.assertTrue((h.tv_dir / "keep.txt").exists(), "other user sources must be kept")
        self.assertEqual(self.record_lines(h), ["keep.txt\thttps://example.test/keep.txt"],
                         "only the deleted source's links record should go")
        self.assertIn("已删除节目源：extra.m3u", plain(h.screen))
        rest = plain(h.screen).replace("已删除节目源：extra.m3u", "")
        self.assertNotIn("extra", rest, "the deleted source must not stay in the picker list")

    def test_deleting_current_source_reloads_the_next_available_source(self):
        links = "extra.m3u\thttps://example.test/extra.m3u\n"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, playlist_in_tv=True,
                      tv_files={"extra.m3u": EXTRA_PLAYLIST, "other.m3u": OTHER_PLAYLIST},
                      home_files={"sources_links.txt": links})
        self.open_picker(h)
        h.press("A")
        self.assertIn("Extra-1", plain(h.screen))
        self.open_picker(h)
        h.press("SELECT")
        self.assertIn("将删除节目源文件：extra.m3u", plain(h.screen))
        h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertIn("已删除 extra.m3u，已切换到 main.m3u", text,
                      "deleting the current source must fall back to the next available one")
        self.assertFalse((h.tv_dir / "extra.m3u").exists())
        self.assertFalse((h.home / "sources_links.txt").exists(),
                         "removing the last links record removes the empty links file")
        self.assertIn("source=" + str(h.tv_dir / "main.m3u").replace("\\", "/"),
                      h.read_home("settings.txt") or "",
                      "settings.source must follow the fallback source")
        self.assertTrue(h.log_has("source delete fallback loaded: "))
        h.press("B"); h.press("B")
        text = plain(h.screen)
        self.assertIn("CCTV-1", text, "fallback source channels should be shown after closing the menus")
        self.assertNotIn("Extra-1", text, "channels from the deleted source must not linger")

    def test_deleting_current_source_prefers_the_next_row_not_the_first(self):
        h = self.boot(CHANNEL_B, settings=FAST, playlist_in_tv=True, source_name="b.m3u",
                      tv_files={"a.m3u": CHANNEL_A, "c.m3u": CHANNEL_C})
        self.open_picker(h)
        h.press("DOWN")
        h.press("A"); self.assertIn("Bravo-B", plain(h.screen))
        self.open_picker(h)
        h.press("DOWN"); h.press("SELECT")
        self.assertIn("将删除节目源文件：b.m3u", plain(h.screen))
        h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertIn("已删除 b.m3u，已切换到 c.m3u", text,
                      "the row now at the deleted index (next) should be chosen, not a.m3u")
        h.press("B"); h.press("B")
        self.assertIn("Charlie-C", plain(h.screen))
        self.assertNotIn("Alpha-A", plain(h.screen))
        self.assertEqual(sorted(p.name for p in h.tv_dir.glob("*.m3u")), ["a.m3u", "c.m3u"])

    def test_deleting_the_only_current_source_falls_back_to_the_empty_state(self):
        links = "main.m3u\thttps://example.test/main.m3u\n"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, playlist_in_tv=True,
                      home_files={"sources_links.txt": links})
        self.open_picker(h)
        h.press("SELECT")
        self.assertIn("将删除节目源文件：main.m3u", plain(h.screen))
        h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertIn("还没有节目源", text, "no sources left must show the first-run empty state")
        self.assertIn("下载推荐源", text)
        self.assertNotIn("CCTV-1", text, "channels from the deleted file must be cleared")
        self.assertNotIn("Tern TV 菜单", text, "the empty state should replace the menu behind the picker")
        self.assertIn("已删除节目源：main.m3u", text)
        self.assertEqual(list(h.tv_dir.glob("*.m3u")), [])
        self.assertFalse((h.home / "sources_links.txt").exists())
        settings = h.read_home("settings.txt") or ""
        self.assertIn("source=\n", settings + "\n", "settings.source should be cleared")
        self.assertTrue(h.log_has("no source left; showing empty state"))
        # The empty state still offers 下载推荐源: A must recover from here.
        h.press("A")
        self.assertEqual(len(h.async_calls), 1, "A on the empty card should start the recommended download")
        h.write_tv_file("guovin_api.m3u", CHANNEL_C)
        self.assertTrue(h.complete_subprocess(
            status=0, stdout="OK guovin_api.m3u 999 bytes\nSUMMARY ok=1 fail=0 total=8\n"))
        self.assertIn("Charlie-C", plain(h.screen), "the recommended download should recover from the empty state")

    def test_deleting_non_current_source_keeps_current_playlist_intact(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, playlist_in_tv=True,
                      tv_files={"extra.m3u": EXTRA_PLAYLIST},
                      home_files={"sources_links.txt": "extra.m3u\thttps://example.test/extra.m3u\n"})
        self.open_picker(h)
        h.press("SELECT"); h.press("RIGHT"); h.press("A")
        text = plain(h.screen)
        self.assertIn("已删除节目源：extra.m3u", text)
        self.assertFalse((h.tv_dir / "extra.m3u").exists())
        self.assertTrue((h.tv_dir / "main.m3u").exists())
        h.press("B"); h.press("B")
        self.assertIn("CCTV-1", plain(h.screen), "deleting another source must not disturb the current one")
        self.assertNotIn("Extra-1", plain(h.screen))


# ================================================================ hints =====
class TestSourcesScreenHints(SourceTestBase):
    def test_modern_sources_hint_shows_select_delete_without_dropping_any_action(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, tv_files={"extra.m3u": EXTRA_PLAYLIST})
        self.open_picker(h)
        words = footer_texts(h)
        for token in ("A", "使用", "X", "添加", "Y", "全部更新", "SELECT", "删除",
                      "L1/R1", "翻页", "B", "返回"):
            self.assertIn(token, words, "modern sources footer is missing %r: %r" % (token, words))
        state = lua_to_py(h.execute("return require('ui').last_hints"))
        self.assertEqual(state.get("shown"), state.get("requested"),
                         "the modern footer dropped an action to fit: %r" % (state,))

    def test_retro_sources_hint_shows_select_delete_and_fits_the_488px_bar(self):
        for theme in ("mono", "amber", "dos386"):
            with self.subTest(theme=theme):
                h = self.boot(DEFAULT_PLAYLIST,
                              settings={"theme": theme, "splash": "0", "timeout": 10},
                              tv_files={"extra.m3u": EXTRA_PLAYLIST},
                              preload_script=BITMAP_RECORDER)
                h.press("START"); h.press("DOWN"); h.press("A")  # retro renders as a bitmap, not ASS
                texts = bitmap_texts(h)
                self.assertTrue(any("节目源   共 2 个" in t for t in texts), "retro sources title missing")
                hits = [t for t in texts if t.startswith("↑↓ 选择") and "SELECT" in t]
                self.assertTrue(hits, "retro sources hint mentioning SELECT not found: %r" % (texts[-20:],))
                hint = hits[-1]
                for needle in ("↑↓ 选择", "A 使用", "X 添加", "SELECT 删除", "Y 全部更新",
                               "L1/R1 翻页", "B 返回"):
                    self.assertIn(needle, hint, "retro sources hint lost %r: %r" % (needle, hint))
                width = float(h.eval_safe("require('bitmap').new(%s):width(%s)"
                                          % (h._lua_quote(theme), h._lua_quote(hint))))
                self.assertLessEqual(width, 488, "retro hint is wider than the shell bar: %r" % hint)


# ==================================================== update flow + totals ===
class TestUpdateCountsWithLinkSources(SourceTestBase):
    def test_manual_update_progress_and_summary_use_the_dynamic_link_total(self):
        links = ("main.m3u\thttps://example.test/main.m3u\n"
                 "other.m3u\thttps://example.test/other.m3u\n")
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, playlist_in_tv=True,
                      tv_files={"other.m3u": OTHER_PLAYLIST},
                      home_files={"sources_links.txt": links})
        self.open_picker(h)
        h.press("Y")
        self.assertEqual(len(h.async_calls), 1)
        argv = h.async_calls[0]["args"].get("args") or []
        self.assertEqual(argv[0], "sh")
        self.assertTrue(str(argv[1]).endswith("update_sources.sh"))
        prog = h.home / ".update_progress"
        prog.write_text("PROGRESS 0 10 starting\nPROGRESS 1 10 guovin_api.m3u\n", encoding="utf-8")
        h.advance(0.3)
        self.assertIn("正在更新 1/10：guovin_api.m3u", plain(h.screen),
                      "progress must use the dynamic total (8 built-ins + 2 links = 10)")
        prog.write_text(prog.read_text(encoding="utf-8") + "PROGRESS 10 10 main.m3u\n", encoding="utf-8")
        h.advance(0.3)
        self.assertIn("正在更新 10/10：main.m3u", plain(h.screen))

        new_main = (DEFAULT_PLAYLIST
                    + '#EXTINF:-1 tvg-name="新频道" group-title="央视",新频道\n'
                    + "http://example.test/live/new.m3u8\n")
        h.write_tv_file("main.m3u", new_main)
        self.assertTrue(h.complete_subprocess(
            status=0, stdout="OK main.m3u 700 bytes\nOK other.m3u 800 bytes\nSUMMARY ok=10 fail=0 total=10\n"))
        text = plain(h.screen)
        self.assertIn("已更新 10 个节目源", text, "the success count must include link sources")
        self.assertTrue(h.log_has("source update: ok=10 fail=0 total=10 cancelled=false"))
        h.press("B"); h.press("B")
        self.assertIn("新频道", plain(h.screen), "the refreshed current link source must be reloaded")

    def test_auto_update_reloads_the_current_link_source_with_dynamic_total(self):
        links = "main.m3u\thttps://example.test/main.m3u\n"
        h = self.boot(DEFAULT_PLAYLIST, settings={**FAST, "auto_update": "1"}, playlist_in_tv=True,
                      home_files={"sources_links.txt": links})
        h.advance(1.6)
        self.assertEqual(len(h.async_calls), 1, "startup auto update should run")
        new_main = (DEFAULT_PLAYLIST
                    + '#EXTINF:-1 tvg-name="自动新频道" group-title="央视",自动新频道\n'
                    + "http://example.test/live/auto-new.m3u8\n")
        h.write_tv_file("main.m3u", new_main)
        self.assertTrue(h.complete_subprocess(
            status=0, stdout="OK main.m3u 777 bytes\nSUMMARY ok=1 fail=0 total=9\n"))
        self.assertIn("自动新频道", plain(h.screen),
                      "auto update must refresh a link source that is the current playlist")
        self.assertIn("节目源已自动更新", plain(h.screen))
        self.assertTrue(h.log_has("auto update: ok=1 fail=0 total=9"))

    def test_all_failed_message_uses_the_dynamic_total_from_the_summary(self):
        links = "a.m3u\thttps://example.test/a.m3u\nb.m3u\thttps://example.test/b.m3u\n"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={"sources_links.txt": links})
        self.open_picker(h)
        h.press("Y")
        prog = h.home / ".update_progress"
        prog.write_text("PROGRESS 0 10 starting\nPROGRESS 1 10 guovin_api.m3u\n", encoding="utf-8")
        h.advance(0.3)
        self.assertIn("1/10", plain(h.screen))
        self.assertTrue(h.complete_subprocess(
            status=10, stdout="FAIL a.m3u\nSUMMARY ok=0 fail=10 total=10\n"))
        text = plain(h.screen)
        self.assertIn("10 个节目源都没有更新成功，可能没有联网。原节目源仍可使用。", text)
        self.assertNotIn("更新失败：无法获取新列表", text)
        self.assertTrue(h.log_has("source update: ok=0 fail=10 total=10 cancelled=false"))

    def test_cancelled_summary_with_total_keeps_the_cancel_count_message(self):
        links = "a.m3u\thttps://example.test/a.m3u\nb.m3u\thttps://example.test/b.m3u\n"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={"sources_links.txt": links})
        self.open_picker(h)
        h.press("Y")
        h.press("B")
        self.assertIn("正在取消更新", plain(h.screen))
        self.assertTrue((h.home / ".update_cancel").exists())
        self.assertTrue(h.complete_subprocess(status=0, stdout="CANCELLED ok=1 fail=0 total=10\n"))
        text = plain(h.screen)
        self.assertIn("已取消更新（已更新 1 个，0 个失败）", text)
        self.assertTrue(h.log_has("source update: ok=1 fail=0 total=10 cancelled=true"))
        self.assertFalse((h.home / ".update_cancel").exists())


# ============================================ update_sources.sh contract =====
class TestUpdateScriptStatic(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.script = SCRIPT.read_text(encoding="utf-8")

    def test_eight_builtins_unchanged_and_in_config(self):
        found = re.findall(r'(?m)^update_one ([A-Za-z0-9_.-]+) "(https?://[^"]+)"$', self.script)
        self.assertEqual(found, BUILTINS,
                         "the eight built-in sources must stay exactly as before (order included)")
        cfg = CONFIG_LUA.read_text(encoding="utf-8")
        block = re.search(r"Config\.BUILTIN_SOURCES\s*=\s*\{([^}]*)\}", cfg)
        self.assertIsNotNone(block, "Config.BUILTIN_SOURCES missing")
        names = re.findall(r'"([^"]+)"', block.group(1))
        self.assertEqual(sorted(names), sorted(BUILTIN_NAMES),
                         "Config.BUILTIN_SOURCES must list the same eight built-ins")

    def test_script_reads_links_file_and_has_a_dynamic_total(self):
        for needle in ("TERN_HOME:-$HOME", "sources_links.txt", "TERN_LINKS_FILE",
                       "collect_links", "BUILTIN_TOTAL=8",
                       "TOTAL=$((BUILTIN_TOTAL + LINKS_COUNT))",
                       'while IFS="$TAB" read -r link_name link_url',
                       'update_one "$link_name" "$link_url"'):
            self.assertIn(needle, self.script, "update_sources.sh missing %r" % needle)
        self.assertNotRegex(self.script, r"(?m)^TOTAL=8\s*$",
                            "TOTAL must not be hard-coded to 8 any more")
        self.assertIn('SUMMARY ok=$OK fail=$FAIL total=$TOTAL', self.script)
        self.assertIn('CANCELLED ok=$OK fail=$FAIL total=$TOTAL', self.script)
        self.assertIn('echo "CANCELLED ok=0 fail=0 total=$TOTAL"; exit 130', self.script)
        self.assertIn('echo "SUMMARY ok=0 fail=$TOTAL total=$TOTAL"; exit "$TOTAL"', self.script)
        self.assertIn("collect_links\nTOTAL=$((BUILTIN_TOTAL + LINKS_COUNT))", self.script)

    def test_links_run_after_the_eight_builtins_and_progress_is_dynamic(self):
        idx_last_builtin = self.script.index('update_one iptvorg_us.m3u')
        idx_link_loop = self.script.index('update_one "$link_name" "$link_url"')
        idx_summary = self.script.index('echo "SUMMARY ok=$OK fail=$FAIL total=$TOTAL"')
        self.assertLess(idx_last_builtin, idx_link_loop)
        self.assertLess(idx_link_loop, idx_summary)
        self.assertIn('progress "PROGRESS 0 $TOTAL starting"', self.script)
        self.assertIn('progress "PROGRESS $INDEX $TOTAL $name"', self.script)
        self.assertIn('progress "PROGRESS $INDEX $TOTAL $name ok"', self.script)
        self.assertIn('progress "PROGRESS $INDEX $TOTAL $name fail"', self.script)
        self.assertLess(self.script.index("collect_links\nTOTAL=$((BUILTIN_TOTAL + LINKS_COUNT))"),
                        self.script.index('progress "PROGRESS 0 $TOTAL starting"'))

    def test_links_names_are_validated_and_malformed_lines_warn_and_skip(self):
        for needle in ("valid_link_name()", "*.m3u|*.m3u8|*.txt", "*..*",
                       "*[!A-Za-z0-9._-]*", '.*|-*', "WARN links:",
                       "collides with a built-in source", "duplicate source name",
                       "duplicate URL", "URL must start with http:// or https://"):
            self.assertIn(needle, self.script, "update_sources.sh missing safety fragment %r" % needle)
        self.assertIn("warn_links() {", self.script)
        self.assertIn("printf 'WARN links: %s\\n' \"$*\" >&2", self.script)

    def test_usage_documents_total_and_links(self):
        head = self.script[:4000]
        self.assertIn("total=<t>", head)
        self.assertIn("8 built-ins + valid link records", head)
        self.assertIn("name<TAB>url", head)
        self.assertIn("WARN", head)


# ==================================================== real shell probe =======
@unittest.skipUnless(_SHELL, "no working POSIX sh on this host (Windows probe skipped)")
class TestUpdateScriptShellProbe(unittest.TestCase):
    """Run deploy/update_sources.sh with fake curl/wget on PATH.

    Skipped where no POSIX shell runs (this Windows host).  Covers built-ins +
    valid links + malformed/unsafe/builtin-collision/duplicate records, dynamic
    TOTAL/PROGRESS/SUMMARY, and the TERN_HOME / HOME lookup.
    """

    FIXTURE = "\n".join(
        ["#EXTM3U"]
        + ['#EXTINF:-1 tvg-name="Chan-%02d" group-title="G",Chan-%02d\nhttp://example.test/fake/%02d.m3u8' % (i, i, i)
           for i in range(1, 13)]
    ) + "\n"
    BAD_LINES = [
        "bad/name.m3u\thttps://example.test/bad-slash.m3u",
        "../escape.m3u\thttps://example.test/bad-dotdot.m3u",
        "notab-line",
        "guovin_api.m3u\thttps://example.test/evil-builtin.m3u",
        "alpha.m3u\thttps://example.test/duplicate-name.m3u",
        "dupeurl.m3u\thttps://example.test/lists/beta.txt",
        "bad name.m3u\thttps://example.test/bad-space.m3u",
        "ftp.m3u\tftp://example.test/not-http.m3u",
    ]

    def _run(self, *, use_tern_home):
        TMP.mkdir(exist_ok=True)
        root = TMP / ("s2sh-" + uuid.uuid4().hex[:10])
        root.mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: shutil.rmtree(root, ignore_errors=True))
        tv = root / "tv"; home = root / "home"; bin_dir = root / "bin"; other_home = root / "otherhome"
        for d in (tv, home, bin_dir, other_home):
            d.mkdir()
        fixture = root / "fixture.m3u"
        fixture.write_text(self.FIXTURE, encoding="utf-8")
        lines = [
            "alpha.m3u\thttps://example.test/lists/alpha.m3u",
            "beta.txt\thttps://example.test/lists/beta.txt",
            "gamma.m3u8\thttps://example.test/lists/gamma.m3u8?token=1&x=2",
        ] + self.BAD_LINES
        (home / "sources_links.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        for tool in ("curl", "wget"):
            p = bin_dir / tool
            p.write_text("#!/bin/sh\n"
                         'out=""\n'
                         'while [ "$#" -gt 0 ]; do\n'
                         '  case "$1" in -o) shift; out="$1" ;; esac\n'
                         "  shift\n"
                         "done\n"
                         '[ -n "$out" ] || exit 2\n'
                         'cat "$FAKE_PLAYLIST" > "$out" || exit 3\n'
                         "exit 0\n", encoding="utf-8", newline="\n")
            os.chmod(p, 0o755)
        progress = root / "progress.txt"
        cancel = root / "cancel.txt"
        env = dict(os.environ)
        env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
        env["FAKE_PLAYLIST"] = str(fixture)
        env["TERN_TV_DIR"] = str(tv)
        env["HOME"] = str(other_home)
        if use_tern_home:
            env["TERN_HOME"] = str(home)
        else:
            env.pop("TERN_HOME", None)
            env["HOME"] = str(home)
        env.pop("TERN_LINKS_FILE", None)
        res = subprocess.run([_SHELL, str(SCRIPT), str(progress), str(cancel)],
                             capture_output=True, text=True, timeout=120, env=env, cwd=str(root))
        return res, tv, progress

    def _assert_success(self, res, tv, progress):
        out = res.stdout
        self.assertEqual(res.returncode, 0,
                         "updater should succeed with fake curl\nstdout:\n%s\nstderr:\n%s"
                         % (res.stdout, res.stderr))
        for name in BUILTIN_NAMES + ["alpha.m3u", "beta.txt", "gamma.m3u8"]:
            self.assertTrue((tv / name).exists(), "expected %s after update" % name)
        for missing in ("escape.m3u", "bad", "dupeurl.m3u"):
            self.assertFalse((tv / missing).exists(), "malformed link record produced %s" % missing)
        self.assertIn("SUMMARY ok=11 fail=0 total=11", out)
        self.assertIn("OK alpha.m3u", out)
        self.assertIn("OK beta.txt", out)
        self.assertIn("OK gamma.m3u8", out)
        self.assertIn("PROGRESS 0 11 starting", progress.read_text(encoding="utf-8"))
        self.assertIn("PROGRESS 11 11 gamma.m3u8 ok", progress.read_text(encoding="utf-8"))
        err = res.stderr
        self.assertIn("WARN links:", err)
        self.assertGreaterEqual(err.count("WARN links:"), 6, err)
        self.assertNotIn("FAIL ", out, "valid links/builtins must not fail:\n%s" % out)

    def test_links_file_in_tern_home_is_read_and_counted(self):
        res, tv, progress = self._run(use_tern_home=True)
        self._assert_success(res, tv, progress)

    def test_links_file_in_home_is_read_when_tern_home_is_unset(self):
        res, tv, progress = self._run(use_tern_home=False)
        self._assert_success(res, tv, progress)


if __name__ == "__main__":
    unittest.main(verbosity=2)

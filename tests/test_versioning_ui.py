# SPDX-License-Identifier: GPL-3.0-or-later
r"""VERSIONING.md display migration UI tests (VERSIONING_UI).

Covers: Util.flight_info vectors + dev detection; About overview date/flight/dev/
old rows (modern + retro), diagnostics full identity; update dialogs/toasts/
What's New/after-update/rollback; boot info lines/start log in both release and
dev (harness) modes; canonical flight build id and seq.

Run:  $env:PYTHONPATH = "..\.tools\lupa"; python -m unittest tests.test_versioning_ui -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts  # noqa: E402
from test_uiux21_boot import boot_settings  # noqa: E402
from test_selfupdate_lua import (  # noqa: E402
    NEW_BUILD, app_seq, check_value, complete_check, make_info, open_settings,
    start_check, su,
)

CUR_VERSION = "26.12.21c"
CUR_ID = "tern-tv-26.12.21c"
CUR_SEQ = 26122103
CUR_COMMIT = "abc1234"


def release_version(version=CUR_VERSION, seq=CUR_SEQ, commit=CUR_COMMIT, build=None, label=None):
    return ("build=%s\nseq=%d\nversion=%s\nlabel=%s\ncommit=%s\n" % (
        build or ("tern-tv-" + version), seq, version, label or version, commit))


def release_files(version=CUR_VERSION, seq=CUR_SEQ, commit=CUR_COMMIT):
    return {"VERSION": release_version(version, seq, commit)}


def open_about(h):
    h.press("START"); h.press("DOWN", 4); h.press("A")


def boot_release(case, theme="modern", version=CUR_VERSION, seq=CUR_SEQ, extra=None):
    settings = dict(FAST, theme=theme)
    files = release_files(version, seq)
    if extra:
        files.update(extra)
    kw = {"settings": settings, "home_files": files}
    if theme != "modern":
        kw["preload_script"] = BITMAP_RECORDER
    return case.boot(DEFAULT_PLAYLIST, **kw)


def boot_theme_files(case, theme, files=None):
    settings = dict(FAST, theme=theme)
    kw = {"settings": settings}
    if files:
        kw["home_files"] = files
    if theme != "modern":
        kw["preload_script"] = BITMAP_RECORDER
    return case.boot(DEFAULT_PLAYLIST, **kw)


class TestFlightInfoAndDevDetection(AuditTestCase):
    def test_flight_info_vectors(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = lua_to_py(h.eval(r"""
(function()
  local U = require('util')
  local function fi(v) local f = U.flight_info(v); if not f then return nil end
    return { date = f.date, flight = f.flight, dev = f.dev and true or false } end
  return { bare = fi('26.12.20'), b = fi('26.12.20b'), z = fi('26.12.20z'),
           dev = fi('26.12.20+dev'), bdev = fi('26.12.20b+dev'),
           old = fi('2027.01.07'), a = fi('26.12.20a'), upper = fi('26.12.20B'),
           badlen = fi('26.12.20bb'), short = fi('26.1.20'),
           baddate = fi('26.02.30'), badmonth = fi('26.13.01'), leap = fi('28.02.29'), nonleap = fi('27.02.29'),
           disp = U.version_display('26.12.20', '26.12.20', false),
           dispdev = U.version_display('26.12.20', '26.12.20', true),
           dispb = U.version_display('26.12.20b', '26.12.20b', false),
           dispold = U.version_display('2027.01.07', 'uiux36', false) }
end)()
"""))
        self.assertEqual(out["bare"], {"date": "2026-12-20", "flight": 1, "dev": False})
        self.assertEqual(out["b"], {"date": "2026-12-20", "flight": 2, "dev": False})
        self.assertEqual(out["z"], {"date": "2026-12-20", "flight": 26, "dev": False})
        self.assertEqual(out["dev"]["flight"], 1)
        self.assertTrue(out["dev"]["dev"])
        self.assertEqual(out["bdev"]["flight"], 2)
        self.assertTrue(out["bdev"]["dev"])
        for bad in ("old", "a", "upper", "badlen", "short", "baddate", "badmonth", "nonleap"):
            self.assertIsNone(out.get(bad), "flight_info(%s) must be nil" % bad)
        self.assertEqual(out["leap"]["date"], "2028-02-29")
        self.assertEqual(out["disp"], "26.12.20")
        self.assertEqual(out["dispdev"], "26.12.20+dev")
        self.assertEqual(out["dispb"], "26.12.20b")
        self.assertEqual(out["dispold"], "2027.01.07 (uiux36)", "old versions keep old style")
        h.cleanup()

    def test_dev_detection_harness_release_and_mismatch(self):
        # No VERSION in the harness working tree -> dev, seq stays the cut seq.
        h = boot_theme_files(self, "modern")
        meta = lua_to_py(h.eval("require('util').version_meta(require('config'))"))
        self.assertTrue(meta["dev"])
        self.assertEqual(meta["seq"], CUR_SEQ)
        self.assertEqual(meta["build_id"], CUR_ID)
        self.assertEqual(meta["version"], CUR_VERSION)
        self.assertEqual(str(h.eval("require('util').display_version(require('config'))")), "26.12.21c+dev")
        h.cleanup()

        # Matching synthetic release VERSION -> release, no +dev.
        h = boot_release(self, "modern")
        meta = lua_to_py(h.eval("require('util').version_meta(require('config'))"))
        self.assertFalse(meta["dev"])
        self.assertEqual(meta["seq"], CUR_SEQ)
        self.assertEqual(meta["build_id"], CUR_ID)
        self.assertEqual(meta["commit"], CUR_COMMIT)
        self.assertEqual(str(h.eval("require('util').display_version(require('config'))")), "26.12.21c")
        h.cleanup()

        # Hand-copied src mismatch: VERSION says another version/build/seq -> dev.
        mismatches = [
            release_version("26.12.20", 26122001),  # previous flight: old 26.12.20 must not match
            release_version(CUR_VERSION, CUR_SEQ - 1),
            release_version(CUR_VERSION, CUR_SEQ, build="tern-tv-beta-20270107-uiux36"),
            "",  # missing/empty VERSION
        ]
        for raw in mismatches:
            with self.subTest(version_file=raw[:40]):
                files = {"VERSION": raw} if raw else None
                h = boot_theme_files(self, "modern", files)
                dev = bool(h.eval("require('util').is_dev_build(require('config'))"))
                self.assertTrue(dev, "mismatched VERSION must be a dev build: %r" % raw)
                self.assertEqual(str(h.eval("require('util').display_version(require('config'))")), "26.12.21c+dev")
                h.cleanup()

        # Old 4-digit version stays non-dev and keeps the old label (rollback).
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = lua_to_py(h.eval(r"""
(function()
  local U = require('util')
  local cfg = {APP_VERSION='2027.01.07', APP_BUILD='uiux36', APP_SEQ=36, HOME='/nonexistent-tern-home', APP_DIR='/nonexistent-tern-home'}
  local m = U.version_meta(cfg)
  return {dev=m.dev, flight=(m.flight == nil), disp=U.display_version(cfg), seq=m.seq}
end)()
"""))
        self.assertFalse(out["dev"])
        self.assertTrue(out["flight"])
        self.assertEqual(out["disp"], "2027.01.07 (uiux36)")
        self.assertEqual(out["seq"], 36)
        h.cleanup()


class TestAboutVersionRows(AuditTestCase):
    def test_about_dev_rows_modern_and_retro(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_theme_files(self, theme)
                open_about(h)
                text = plain(h.screen) if theme == "modern" else "\n".join(bitmap_texts(h))
                self.assertIn("Tern TV 26.12.21c+dev · 完整版", text)
                self.assertIn("版本日期 2026-12-21 · 当天第 3 版 · 开发版 · 尚未发布", text)
                self.assertIn("程序: base · 26.12.21c+dev", text)
                self.assertNotIn("发布于", text, "a dev build is not published")
                self.assertNotIn("(uiux", text)
                self.assertNotIn("(26.12.21c)", text)
                h.cleanup()

    def test_about_release_rows_modern_and_retro_license(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_release(self, theme)
                open_about(h)
                text = plain(h.screen) if theme == "modern" else "\n".join(bitmap_texts(h))
                self.assertIn("Tern TV 26.12.21c · 完整版", text)
                self.assertIn("发布于 2026-12-21 · 当天第 3 版", text)
                self.assertNotIn("当天第 1 版", text)
                self.assertIn("程序: base · 26.12.21c", text)
                self.assertNotIn("+dev", text, "matching release VERSION must not add +dev")
                self.assertNotIn("开发版", text)
                self.assertNotIn("尚未发布", text)
                self.assertNotIn("(26.12.21c)", text)
                self.assertNotIn("(uiux", text)
                # License tab uses the same flight header (version only).
                h.press("R1"); h.press("R1")
                ltext = plain(h.screen) if theme == "modern" else "\n".join(bitmap_texts(h))
                self.assertIn("Tern TV 26.12.21c · 完整版", ltext)
                self.assertNotIn("Tern TV 26.12.21c (26.12.21c)", ltext)
                h.cleanup()

    def _overview_labels(self, h, version, seq, info_version=None, config_version=None):
        h.write_home("VERSION", release_version(version, seq))
        home = json.dumps(h.home.as_posix())
        iv = info_version or version
        cv = config_version or version
        return lua_to_py(h.eval(r"""
(function()
  local A = require('about'); local U = require('util')
  local home = %s
  local cfg = {APP_VERSION=%s, APP_BUILD=%s, APP_SEQ=%d, HOME=home, APP_DIR=home, W=1024, H=768, SETTINGS_PATH=home .. '/settings.txt'}
  local ctx = {Config=cfg, state={}, settings={}, Util=U}
  local info = {version=%s, build=%s, edition='完整版', slot='base'}
  local rows = A.overview_rows(ctx, info); local labels = {}
  for _, r in ipairs(rows) do labels[#labels + 1] = r.label end
  local lic = A.license_rows(ctx, info)
  return {labels=labels, license=lic[1].label, dev=U.is_dev_build(cfg)}
end)()
""" % (home, json.dumps(cv), json.dumps(cv), seq, json.dumps(iv), json.dumps(iv))))

    def test_about_second_and_last_flight_append_dangtian_di_n_ban(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        for version, seq, n in (("26.12.20c", 26122003, 3), ("26.12.20z", 26122026, 26)):
            with self.subTest(version=version):
                out = self._overview_labels(h, version, seq)
                self.assertFalse(out["dev"])
                joined = "\n".join(out["labels"])
                self.assertIn("Tern TV " + version + " · 完整版", joined)
                self.assertIn("发布于 2026-12-20 · 当天第 %d 版" % n, joined)
                self.assertIn("程序: base · " + version, joined)
                self.assertNotIn("开发版", joined)
                self.assertEqual(out["license"], "Tern TV " + version + " · 完整版")
        h.cleanup()

    def test_about_old_version_keeps_old_style_and_no_date_line(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        home = json.dumps(h.home.as_posix())
        out = lua_to_py(h.eval(r"""
(function()
  local A = require('about'); local U = require('util')
  local home = %s
  local cfg = {APP_VERSION='2027.01.07', APP_BUILD='uiux36', APP_SEQ=36, HOME=home, APP_DIR=home, W=1024, H=768}
  local ctx = {Config=cfg, state={}, settings={}, Util=U}
  local info = {version='2027.01.07', build='uiux36', edition='完整版', slot='base'}
  local rows = A.overview_rows(ctx, info); local labels = {}
  for _, r in ipairs(rows) do labels[#labels + 1] = r.label end
  local lic = A.license_rows(ctx, info)
  return {labels=labels, license=lic[1].label, dev=U.is_dev_build(cfg)}
end)()
""" % home))
        self.assertFalse(out["dev"], "old versions are never dev-suffixed")
        joined = "\n".join(out["labels"])
        self.assertIn("Tern TV 2027.01.07 (uiux36) · 完整版", joined)
        self.assertIn("程序: base · uiux36", joined)
        self.assertNotIn("发布于", joined)
        self.assertNotIn("开发版", joined)
        self.assertNotIn("当天第", joined)
        self.assertEqual(out["license"], "Tern TV 2027.01.07 (uiux36) · 完整版")
        h.cleanup()

    def test_about_first_flight_26_12_20_keeps_first_flight_format(self):
        # The old 26.12.20 first flight must keep its plain first-flight format.
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = self._overview_labels(h, "26.12.20", 26122001)
        self.assertFalse(out["dev"])
        joined = "\n".join(out["labels"])
        self.assertIn("Tern TV 26.12.20 · 完整版", joined)
        self.assertIn("发布于 2026-12-20", joined)
        self.assertNotIn("当天第 1 版", joined)
        self.assertIn("程序: base · 26.12.20", joined)
        self.assertEqual(out["license"], "Tern TV 26.12.20 · 完整版")
        h.cleanup()

    def test_about_current_first_flight_26_12_21_keeps_first_flight_format(self):
        # Old 26.12.21 is the first flight of the date: no 当天第 N 版 suffix.
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = self._overview_labels(h, "26.12.21", 26122101)
        self.assertFalse(out["dev"])
        joined = "\n".join(out["labels"])
        self.assertIn("Tern TV 26.12.21 · 完整版", joined)
        self.assertIn("发布于 2026-12-21", joined)
        self.assertNotIn("当天第 1 版", joined)
        self.assertNotIn("当天第", joined)
        self.assertIn("程序: base · 26.12.21", joined)
        self.assertEqual(out["license"], "Tern TV 26.12.21 · 完整版")
        h.cleanup()

    def test_about_previous_flight_26_12_21b_keeps_second_flight_format(self):
        # Old 26.12.21b is the second flight of the same date.
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = self._overview_labels(h, "26.12.21b", 26122102)
        self.assertFalse(out["dev"])
        joined = "\n".join(out["labels"])
        self.assertIn("Tern TV 26.12.21b · 完整版", joined)
        self.assertIn("发布于 2026-12-21 · 当天第 2 版", joined)
        self.assertIn("程序: base · 26.12.21b", joined)
        self.assertEqual(out["license"], "Tern TV 26.12.21b · 完整版")
        h.cleanup()

    def test_about_current_third_flight_26_12_21c_keeps_third_flight_format(self):
        # Current 26.12.21c is the third flight of the same date.
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = self._overview_labels(h, "26.12.21c", 26122103)
        self.assertFalse(out["dev"])
        joined = "\n".join(out["labels"])
        self.assertIn("Tern TV 26.12.21c · 完整版", joined)
        self.assertIn("发布于 2026-12-21 · 当天第 3 版", joined)
        self.assertIn("程序: base · 26.12.21c", joined)
        self.assertEqual(out["license"], "Tern TV 26.12.21c · 完整版")
        h.cleanup()

    def test_about_previous_flight_26_12_20b_keeps_second_flight_format(self):
        # Old 26.12.20b must still render its second-flight date line.
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        out = self._overview_labels(h, "26.12.20b", 26122002)
        self.assertFalse(out["dev"])
        joined = "\n".join(out["labels"])
        self.assertIn("Tern TV 26.12.20b · 完整版", joined)
        self.assertIn("发布于 2026-12-20 · 当天第 2 版", joined)
        self.assertIn("程序: base · 26.12.20b", joined)
        self.assertEqual(out["license"], "Tern TV 26.12.20b · 完整版")
        h.cleanup()

    def test_about_hand_copied_src_mismatch_is_dev(self):
        # VERSION from the previous flight while config says 26.12.21c = hand-copied src.
        h = boot_theme_files(self, "modern", {"VERSION": release_version("26.12.21b", 26122102)})
        open_about(h)
        text = plain(h.screen)
        self.assertIn("Tern TV 26.12.21c+dev · 完整版", text)
        self.assertIn("版本日期 2026-12-21 · 当天第 3 版 · 开发版 · 尚未发布", text)
        self.assertNotIn("当天第 2 版", text, "dev shows the config version, not the stale VERSION's flight")
        self.assertNotIn("发布于", text)
        h.cleanup()

    def test_diagnostics_keep_version_seq_build_id_and_commit(self):
        h = boot_release(self, "modern")
        d = h.eval("require('about').diagnostics_text(require('testapi').get())")
        self.assertIn("版本详情: 26.12.21c · seq 26122103 · 构建 tern-tv-26.12.21c · commit abc1234", d)
        self.assertIn("程序: base · 26.12.21c", d)
        self.assertNotIn("版本详情: 26.12.21c+dev", d)
        h.cleanup()
        h = boot_theme_files(self, "modern")
        d = h.eval("require('about').diagnostics_text(require('testapi').get())")
        self.assertIn("版本详情: 26.12.21c+dev · seq 26122103 · 构建 tern-tv-26.12.21c", d)
        self.assertIn("开发版", d)
        self.assertNotIn("commit abc1234", d)
        h.cleanup()


class TestSelfUpdateVersionDisplay(AuditTestCase):
    def test_latest_release_and_dev_messages(self):
        h = boot_release(self, "modern")
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h, seq=app_seq(h))))
        self.assertEqual(su(h)["msg"], "已是最新版本 · 26.12.21c")
        self.assertEqual(check_value(h), "已是最新 · 26.12.21c")
        self.assertEqual(h.eval("require('testapi').get().state.toast"), "已是最新版本 · 26.12.21c")
        self.assertNotIn("+dev", su(h)["msg"])
        h.cleanup()

        h = boot_theme_files(self, "modern")
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h, seq=app_seq(h))))
        self.assertEqual(su(h)["msg"], "已是最新版本 · 26.12.21c+dev")
        self.assertEqual(check_value(h), "已是最新 · 26.12.21c+dev")
        self.assertNotIn("(26.12.21c)", su(h)["msg"])
        h.cleanup()

    def test_available_dialog_and_about_hint_show_target_version_only(self):
        h = boot_release(self, "modern")
        open_about(h)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h)))
        s = su(h)
        self.assertEqual(s["phase"], "available")
        self.assertEqual(s["title"], "新版本 26.12.21d")
        self.assertEqual(s["msg"], "新版本 26.12.21d · 下载 3.6 MB")
        self.assertEqual(check_value(h), "有新版本 26.12.21d")
        text = plain(h.screen)
        self.assertIn("新版本 26.12.21d", text)
        self.assertNotIn("uiux", text)
        self.assertNotIn("(26.12.21d)", text)
        self.assertNotIn(NEW_BUILD, text, "build id stays internal; dialog shows the version only")
        h.press("A")  # 稍后 closes the dialog, About shows the available hint
        text = plain(h.screen)
        self.assertIn("有新版本 26.12.21d · 按 A 查看", text)
        self.assertNotIn(NEW_BUILD, text)
        h.cleanup()

    def test_whats_new_title_uses_version_not_build_label(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={"VERSION": release_version()})
        info = make_info(h, build=CUR_ID, label=CUR_VERSION, version=CUR_VERSION,
                         seq=app_seq(h), notes_zh=["第一行", "第二行"])
        h.write_home(".selfupdate/update.json", json.dumps(info, ensure_ascii=False))
        self.assertTrue(bool(h.eval("require('testapi').get().SelfUpdate.show_whats_new()")))
        s = su(h)
        self.assertEqual(s["title"], "更新内容 · 26.12.21c")
        self.assertIn("更新内容 · 26.12.21c", plain(h.screen))
        self.assertNotIn("(26.12.21c)", s["title"])
        self.assertNotIn("+dev", s["title"])
        h.cleanup()

    def test_after_update_title_and_plain_toast_use_release_version(self):
        # With notes: dialog title 已更新到 Tern TV 26.12.21c (no build suffix).
        h0 = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        info = make_info(h0, build=CUR_ID, label=CUR_VERSION, version=CUR_VERSION,
                         seq=app_seq(h0), notes_zh=["第一行", "第二行"])
        h0.cleanup()
        files = {"VERSION": release_version(),
                 ".selfupdate/update.json": json.dumps(info, ensure_ascii=False),
                 ".selfupdate/resume_once": "build=tern-tv-26.12.19\nkey=CCTV-2\ngroup=央视\nline=1\n",
                 "app/trial": CUR_ID + "\n1\n"}
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files)
        s = su(h)
        self.assertTrue(s["dialog"])
        self.assertEqual(s["title"], "已更新到 Tern TV 26.12.21c")
        self.assertIn("已更新到 Tern TV 26.12.21c", plain(h.screen))
        self.assertNotIn("(26.12.21c)", s["title"])
        self.assertNotIn("+dev", s["title"])
        self.assertIn("started updated build 26.12.21c", h.logs)
        h.cleanup()

        # Without notes: existing resume still toasts and plays, with the new title.
        files = {"VERSION": release_version(),
                 ".selfupdate/resume_once": "build=tern-tv-26.12.19\nkey=CCTV-2\ngroup=央视\nline=1\n",
                 "app/trial": CUR_ID + "\n1\n"}
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=files)
        self.assertEqual(h.last_load, "http://example.test/live/cctv2.m3u8")
        self.assertEqual(h.eval("require('testapi').get().state.playMsg"), "已更新到 Tern TV 26.12.21c")
        self.assertIn("started updated build 26.12.21c", h.logs)
        self.assertNotIn("(26.12.21c)", h.eval("require('testapi').get().state.playMsg"))
        h.cleanup()

    def test_rollback_to_new_flight_target_and_old_target_style(self):
        older_new = {
            # Previous flight 26.12.21b is the rollback target from current 26.12.21c.
            "app/a/VERSION": release_version("26.12.21b", 26122102, commit="old1234"),
            "app/a/run.sh": "#!/bin/bash\n",
            "app/a/src/tv.lua": "--\n",
        }
        h = boot_release(self, "modern", extra=older_new)
        self.assertEqual(str(h.eval("require('testapi').get().SelfUpdate.older_copy()")), "26.12.21b")
        rows = lua_to_py(test_api(h).SettingsKit.rows("maint"))
        self.assertEqual(str(rows[-1]["value"]), "26.12.21b")
        open_settings(h, "maint")
        h.press("DOWN", 7)
        h.press("A")
        text = plain(h.screen)
        self.assertIn("回退到 26.12.21b？", text)
        self.assertIn("当前版本 26.12.21c 将不再自动启动。", text)
        self.assertNotIn("(26.12.21b)", text)
        self.assertNotIn("(26.12.21c)", text)
        self.assertNotIn("+dev", text)
        h.press("RIGHT"); h.press("A")
        self.assertEqual(h.quit_code, 75)
        self.assertEqual(h.read_home("app/bad"), CUR_ID + "\n")
        self.assertEqual(h.read_home("app/rolled_back_manual"), "26.12.21b\n")
        self.assertIn("selfupdate: manual rollback from 26.12.21c", h.logs)
        h.cleanup()

        # Old rollback target keeps its old label, current release stays plain.
        older_old = {
            "app/a/VERSION": "build=tern-tv-beta-20261219-uiux17\nseq=17\nversion=2026.12.19\nlabel=uiux17\n",
            "app/a/run.sh": "#!/bin/bash\n",
            "app/a/src/tv.lua": "--\n",
        }
        h = boot_release(self, "modern", extra=older_old)
        self.assertEqual(str(h.eval("require('testapi').get().SelfUpdate.older_copy()")), "uiux17")
        open_settings(h, "maint")
        h.press("DOWN", 7); h.press("A")
        text = plain(h.screen)
        self.assertIn("回退到 uiux17？", text)
        self.assertIn("当前版本 26.12.21c 将不再自动启动。", text)
        self.assertNotIn("当前版本 26.12.21c+dev", text)
        self.assertNotIn("回退到 26.12.21c", text)
        h.cleanup()

    def test_start_log_flight_version_only_release_and_dev(self):
        h = boot_release(self, "modern")
        self.assertIn("Tern TV 26.12.21c start — source=", h.logs)
        self.assertNotIn("Tern TV 26.12.21c (", h.logs)
        self.assertNotIn("+dev", h.logs.split("start —")[0].splitlines()[-1])
        h.cleanup()
        h = boot_theme_files(self, "modern")
        self.assertIn("Tern TV 26.12.21c+dev start — source=", h.logs)
        self.assertNotIn("(26.12.21c)", h.logs)
        self.assertNotIn("(uiux", h.logs)
        h.cleanup()


class TestBootVersionLines(AuditTestCase):
    def _anim_boot(self, theme, files=None):
        st = boot_settings(theme, boot_speed="standard")
        kw = {"settings": st, "env": {"TERN_SPLASH_MS": None}, "preload_script": BITMAP_RECORDER}
        if files:
            kw["home_files"] = files
        return self.boot(DEFAULT_PLAYLIST, **kw)

    def test_green_and_dos_boot_lines_release_and_dev(self):
        for label, files, suffix in (("dev", None, "+dev"), ("release", release_files(), "")):
            with self.subTest(mode=label):
                h = self._anim_boot("green", files)
                texts = bitmap_texts(h)
                self.assertIn("Booting Tern TV 26.12.21c" + suffix, "\n".join(texts))
                self.assertNotIn("26.12.21c (26.12.21c)", "\n".join(texts))
                h.cleanup()
                h = self._anim_boot("dos386", files)
                texts = bitmap_texts(h)
                self.assertIn("TernBIOS v26.12.21c" + suffix, "\n".join(texts))
                self.assertNotIn("26.12.21c (26.12.21c)", "\n".join(texts))
                h.cleanup()

    def test_modern_simple_boot_card_shows_version_only(self):
        st = boot_settings("modern", boot_speed="standard", boot_anim="simple", splash="1", splash_detail="1")
        h = self.boot(DEFAULT_PLAYLIST, settings=st, env={"TERN_SPLASH_MS": None},
                      home_files=release_files())
        text = plain(h.screen)
        self.assertIn("读取设置", text)
        self.assertIn("26.12.21c", text)
        self.assertNotIn("26.12.21c (26.12.21c)", text)
        self.assertNotIn("+dev", text)
        h.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings=st, env={"TERN_SPLASH_MS": None})
        text = plain(h.screen)
        self.assertIn("读取设置", text)
        self.assertIn("26.12.21c+dev", text)
        self.assertNotIn("26.12.21c (26.12.21c)", text)
        h.cleanup()

    def test_bootinfo_version_label_dev_release(self):
        h = boot_release(self, "modern")
        out = lua_to_py(h.eval("""(function()
          local B = require('bootinfo'); local C = require('config')
          local i = B.read({Config=C}, {})
          return {label=i.version_label, dev=i.dev, seq=i.seq, bid=i.build_id,
                  commit=i.commit, version=i.version, build=i.build}
        end)()"""))
        self.assertEqual(out["label"], "26.12.21c")
        self.assertFalse(out["dev"])
        self.assertEqual(out["seq"], CUR_SEQ)
        self.assertEqual(out["bid"], CUR_ID)
        self.assertEqual(out["commit"], CUR_COMMIT)
        self.assertEqual(out["version"], CUR_VERSION)
        self.assertEqual(out["build"], CUR_VERSION)
        h.cleanup()
        h = boot_theme_files(self, "modern")
        out = lua_to_py(h.eval("""(function()
          local B = require('bootinfo'); local C = require('config')
          local i = B.read({Config=C}, {})
          return {label=i.version_label, dev=i.dev, seq=i.seq, bid=i.build_id}
        end)()"""))
        self.assertEqual(out["label"], "26.12.21c+dev")
        self.assertTrue(out["dev"])
        self.assertEqual(out["seq"], CUR_SEQ)
        self.assertEqual(out["bid"], CUR_ID)
        h.cleanup()


if __name__ == "__main__":
    unittest.main(verbosity=2)

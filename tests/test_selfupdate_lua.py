# SPDX-License-Identifier: GPL-3.0-or-later
"""In-app app-update (src/selfupdate.lua) regression tests.

Drives the real tv.lua + selfupdate.lua inside the LuaJIT harness.  No shell
actually runs: the harness records the `sh selfupdate.sh ...` async subprocess
argv and each test completes it with the stdout the script would print, then
asserts the state/dialog/UI that tv.lua renders.  HOME is the temp state dir;
update.json, progress, cancel, trial, rolled_back and resume_once are seeded as
files in that temp HOME.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST, MULTILINE_PLAYLIST, lua_to_py, test_api  # noqa: E402
from test_audit import AuditTestCase, FAST, plain  # noqa: E402
from test_audit2_low import BITMAP_RECORDER, bitmap_texts, reset_bitmap_texts  # noqa: E402

TMP = HERE / ".tmp"
NEW_LABEL = "26.12.21c"
NEW_BUILD = "tern-tv-26.12.21c"
LEAN_URL = ("https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.21c/"
            + NEW_BUILD + "-lean.zip")
FULL_URL = ("https://github.com/liu-yihong/Tern-TV/releases/download/v26.12.21c/"
            + NEW_BUILD + "-full.zip")
LEAN_SIZE = 3737611
FULL_SIZE = 27587983
SHA_A = "a" * 64
SHA_B = "b" * 64
SETTINGS_TABS = ("play", "list", "appearance", "maint")


# ------------------------------------------------------------------ helpers ---
def su(h):
    """The live state.selfUpdate table as plain Python."""
    return lua_to_py(h.eval("require('testapi').get().state.selfUpdate"))


def check_value(h):
    return str(h.eval("require('testapi').get().SelfUpdate.check_value()"))


def has_badge(h):
    return bool(h.eval("require('testapi').get().SelfUpdate.has_update_badge()"))


def selfupdate(h, expr):
    """Call api.<expr> on the live SelfUpdate table via tv.lua's testapi."""
    h.execute("require('testapi').get().SelfUpdate." + expr + "")


def app_build(h):
    """User-visible current version (VERSIONING.md): 26.12.20+dev in harness."""
    return str(h.eval("require('util').display_version(require('config'))"))


def app_version(h):
    return str(h.eval("require('config').APP_VERSION"))


def current_build_id(h):
    """Canonical flight build id written to trial/bad/resume markers."""
    return "tern-tv-" + app_version(h)


def app_seq(h):
    return int(h.eval("require('config').APP_SEQ"))


def ensure_su(h):
    (h.home / ".selfupdate").mkdir(parents=True, exist_ok=True)


def make_info(h, **overrides):
    cur = app_seq(h)
    info = {
        "schema": 1,
        "build": NEW_BUILD,
        "seq": cur + 1,
        "version": NEW_LABEL,
        "label": NEW_LABEL,
        "published": "2026-12-20T00:00:00Z",
        "min_seq": cur,
        "bundle_id": "bundle-new-0001",
        "notes_zh": ["修复播放问题", "新增应用内更新"],
        "assets": {
            "lean": {"url": LEAN_URL, "size": LEAN_SIZE, "sha256": SHA_A},
            "full": {"url": FULL_URL, "size": FULL_SIZE, "sha256": SHA_B},
        },
    }
    info.update(overrides)
    return info


def write_info(h, info):
    h.write_home(".selfupdate/update.json", json.dumps(info, ensure_ascii=False))


def start_check(h, manual=True):
    selfupdate(h, "check(true)" if manual else "check(false)")


def complete_check(h, info, status=0, stdout="OK check 3"):
    write_info(h, info)
    return h.complete_subprocess(status=status, stdout=stdout)


def async_argv(h, index=-1):
    return h.async_calls[index]["args"].get("args") or []


def open_settings(h, tab="play"):
    h.press("START")
    h.press("DOWN", 3)  # 搜索频道 is first; 设置 is item 4
    h.press("A")
    for _ in range(SETTINGS_TABS.index(tab)):
        h.press("R1")


def visible_text(h, theme):
    return "\n".join(bitmap_texts(h)) if theme != "modern" else plain(h.screen)


def boot_theme(case, theme, **kwargs):
    """Boot with the default playlist in modern or a retro theme."""
    settings = dict(FAST, theme=theme)
    kwargs.setdefault("settings", settings)
    if theme != "modern":
        kwargs.setdefault("preload_script", BITMAP_RECORDER)
    return case.boot(DEFAULT_PLAYLIST, **kwargs)


# ============================================================ check outcomes ===
class TestSelfUpdateCheck(AuditTestCase):
    def test_manual_check_available_shows_notes_size_and_buttons(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        start_check(h, manual=True)
        self.assertEqual(su(h)["phase"], "checking")
        self.assertEqual(check_value(h), "检查中…")
        self.assertEqual(len(h.async_calls), 1)
        argv = async_argv(h)
        self.assertEqual(argv[0], "sh")
        self.assertTrue(argv[1].endswith("/selfupdate.sh"), argv[1])
        self.assertEqual(argv[2], "check")
        self.assertTrue(argv[3].endswith("/.selfupdate/update.json"), argv[3])
        info = make_info(h)
        self.assertTrue(complete_check(h, info))
        s = su(h)
        self.assertEqual(s["phase"], "available")
        self.assertTrue(s["dialog"])
        self.assertEqual(s["title"], "新版本 26.12.21c")
        self.assertEqual(s["index"], 1)
        self.assertEqual(list(s["buttons"]), ["稍后", "下载并安装"])
        self.assertEqual(list(s["lines"]), ["修复播放问题", "新增应用内更新", "下载 3.6 MB"])
        self.assertEqual(s["msg"], "新版本 26.12.21c · 下载 3.6 MB")
        self.assertTrue(has_badge(h))
        self.assertEqual(check_value(h), "有新版本 26.12.21c")
        self.assertIn("新版本 26.12.21c", plain(h.screen))
        self.assertIn("下载并安装", plain(h.screen))
        self.assertIn("下载 3.6 MB", plain(h.screen))
        self.assertIn("selfupdate: available build=" + NEW_BUILD, h.logs)

    def test_latest_manual_toast_and_auto_check_has_no_dialog(self):
        cur = None
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        cur = app_seq(h)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h, seq=cur)))
        s = su(h)
        latest_msg = "已是最新版本 · " + app_build(h)
        self.assertEqual(s["phase"], "latest")
        self.assertEqual(s["msg"], latest_msg)
        self.assertFalse(s["dialog"])
        self.assertEqual(h.eval("require('testapi').get().state.toast"), latest_msg)
        self.assertEqual(check_value(h), "已是最新 · " + app_build(h))
        self.assertFalse(has_badge(h))
        self.assertRegex(h.read_home(".selfupdate/last_check") or "", r"^\d+\s*$")
        h.cleanup()

        h2 = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        start_check(h2, manual=False)
        self.assertTrue(complete_check(h2, make_info(h2, seq=app_seq(h2))))
        s2 = su(h2)
        self.assertEqual(s2["phase"], "latest")
        self.assertFalse(s2["dialog"])
        self.assertIsNone(h2.eval("require('testapi').get().state.toast"))
        self.assertEqual(h2.async_calls[-1]["args"].get("args")[2], "check")

    def test_min_seq_forces_manual_install_once(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        cur = app_seq(h)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h, seq=cur + 1, min_seq=cur + 1)))
        s = su(h)
        expect = "新版本需要先手动安装一次（见 GitHub 发布页）。"
        self.assertEqual(s["phase"], "latest")
        self.assertEqual(s["msg"], expect)
        self.assertFalse(s["dialog"])
        self.assertEqual(h.eval("require('testapi').get().state.toast"), expect)
        self.assertFalse(has_badge(h))
        self.assertIn("selfupdate: min_seq ", h.logs)

    def test_bad_json_schema_seq_or_assets_is_readable_error(self):
        cur = None
        info = None
        bad = []
        for name, mutate in (
            ("garbage", lambda i: "{not json"),
            ("schema", lambda i: json.dumps(dict(i, schema=2))),
            ("string seq", lambda i: json.dumps(dict(i, seq=str(i["seq"])))),
            ("float seq", lambda i: json.dumps(dict(i, seq=i["seq"] + 0.5))),
            ("no lean asset", lambda i: json.dumps(dict(i, assets={"full": i["assets"]["full"]}))),
        ):
            with self.subTest(case=name):
                h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
                info = make_info(h)
                cur = info["seq"]
                start_check(h, manual=True)
                h.write_home(".selfupdate/update.json", mutate(info))
                self.assertTrue(h.complete_subprocess(status=0, stdout="OK check 3"))
                s = su(h)
                self.assertEqual(s["phase"], "error")
                self.assertEqual(s["msg"], "更新信息无法读取。请稍后再试。")
                self.assertTrue(s["dialog"])
                self.assertEqual(s["title"], "更新未完成")
                self.assertEqual(list(s["buttons"]), ["关闭"])
                self.assertIn("更新未完成", plain(h.screen))
                h.cleanup()

    def test_network_failure_copy_logs_last_check_and_ui_close(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        ensure_su(h)
        start_check(h, manual=True)
        self.assertTrue(h.complete_subprocess(status=7, stdout="FAIL network rc=7"))
        s = su(h)
        expect = "无法连接更新服务器。请检查网络后重试；当前版本不受影响。"
        self.assertEqual(s["phase"], "error")
        self.assertEqual(s["msg"], expect)
        self.assertTrue(s["dialog"])
        self.assertEqual(s["title"], "更新未完成")
        self.assertEqual(list(s["buttons"]), ["关闭"])
        self.assertIn("selfupdate: check failed: FAIL network rc=7", h.logs)
        self.assertRegex(h.read_home(".selfupdate/last_check") or "", r"^\d+\s*$")
        self.assertIn(expect, plain(h.screen))
        h.press("A")  # 关闭
        self.assertFalse(su(h)["dialog"])
        self.assertEqual(su(h)["phase"], "error")


# ==================================================== plan + download + ready ===
class TestSelfUpdateDownload(AuditTestCase):
    def test_lean_plan_downloads_only_lean_and_reaches_ready(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h)))
        self.assertTrue(su(h)["dialog"])
        h.press("RIGHT")
        self.assertEqual(su(h)["index"], 2)
        h.press("A")  # 下载并安装
        self.assertEqual(su(h)["phase"], "downloading")
        self.assertEqual(len(h.async_calls), 2)
        argv = async_argv(h)
        self.assertEqual(argv[2], "fetch")
        self.assertEqual(argv[3], LEAN_URL)
        self.assertEqual(argv[4], str(LEAN_SIZE))
        self.assertEqual(argv[5], SHA_A)
        self.assertTrue(argv[6].endswith("/.selfupdate/app.zip"), argv[6])
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch 3"))
        self.assertEqual(len(h.async_calls), 3)
        stage = async_argv(h)
        self.assertEqual(stage[2], "stage-app")
        self.assertTrue(stage[3].endswith("/.selfupdate/app.zip"))
        self.assertEqual(stage[4], NEW_BUILD)
        self.assertEqual(stage[5], str(app_seq(h) + 1))
        self.assertEqual(stage[6], "", "app-only plan passes an empty expected bundle id")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK stage-app a " + NEW_BUILD))
        s = su(h)
        self.assertEqual(s["phase"], "ready")
        self.assertTrue(s["dialog"])
        self.assertEqual(s["title"], "新版本 26.12.21c 已就绪")
        self.assertEqual(s["msg"], "新版本已准备好。重启 Tern TV 即可使用（约 1 秒，会回到当前频道）。")
        self.assertEqual(list(s["buttons"]), ["下次启动时", "立即重启"])
        self.assertEqual(s["index"], 1)
        self.assertEqual(check_value(h), "已就绪 · 重启")
        self.assertTrue(has_badge(h))
        self.assertEqual(len(h.async_calls), 3, "lean plan must not fetch a full zip")
        self.assertFalse(any("full.zip" in " ".join(map(str, async_argv(h, i))) for i in range(3)))
        self.assertIn("selfupdate: ready build=" + NEW_BUILD, h.logs)
        self.assertIn("新版本已准备好。重启 Tern TV 即可使用", plain(h.screen))

    def test_full_with_same_bundle_downloads_only_lean(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      env={"TERN_HWDEC_BUNDLE": "1", "TERN_BUNDLE_ID": "bundle-new-0001"})
        info = make_info(h, bundle_id="bundle-new-0001")
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, info))
        self.assertEqual(su(h)["msg"], "新版本 26.12.21c · 下载 3.6 MB")
        h.press("RIGHT"); h.press("A")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch 1"))
        self.assertEqual(async_argv(h)[6], "",
                         "same-bundle full plan has no p.bundle -> empty expected id")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK stage-app 1"))
        self.assertEqual(su(h)["phase"], "ready")
        self.assertEqual(len(h.async_calls), 3)
        verbs = [async_argv(h, i)[2] for i in range(3)]
        self.assertEqual(verbs, ["check", "fetch", "stage-app"])
        self.assertFalse(any("full.zip" in " ".join(map(str, async_argv(h, i))) for i in range(3)))

    def test_full_with_new_bundle_fetches_full_then_stages_bundle_before_app(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      env={"TERN_HWDEC_BUNDLE": "1", "TERN_BUNDLE_ID": "bundle-old-0000"})
        info = make_info(h, bundle_id="bundle-new-0001")
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, info))
        expected_mb = "%.1f" % ((LEAN_SIZE + FULL_SIZE) / 1048576.0)
        self.assertEqual(su(h)["msg"], "新版本 26.12.21c · 下载 " + expected_mb + " MB")
        self.assertIn("包含硬件解码组件更新", "\n".join(su(h)["lines"]))
        self.assertIn("包含硬件解码组件更新", plain(h.screen))
        h.press("RIGHT"); h.press("A")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch lean"))
        self.assertEqual(len(h.async_calls), 3)
        fetch_full = async_argv(h)
        self.assertEqual(fetch_full[2], "fetch")
        self.assertEqual(fetch_full[3], FULL_URL)
        self.assertEqual(fetch_full[4], str(FULL_SIZE))
        self.assertEqual(fetch_full[5], SHA_B)
        self.assertTrue(fetch_full[6].endswith("/.selfupdate/full.zip"), fetch_full[6])
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch full"))
        self.assertEqual(len(h.async_calls), 4)
        bundle = async_argv(h)
        self.assertEqual(bundle[2], "stage-bundle")
        self.assertTrue(bundle[3].endswith("/.selfupdate/full.zip"))
        self.assertEqual(bundle[4], "bundle-new-0001")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK stage-bundle new"))
        self.assertEqual(len(h.async_calls), 5)
        stage = async_argv(h)
        self.assertEqual(stage[2], "stage-app")
        self.assertTrue(stage[3].endswith("/.selfupdate/app.zip"), stage[3])
        self.assertEqual(stage[4], NEW_BUILD)
        self.assertEqual(stage[5], str(app_seq(h) + 1))
        self.assertEqual(stage[6], "bundle-new-0001",
                         "full-with-new-bundle passes the planned bundle id to stage-app")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK stage-app a"))
        self.assertEqual(su(h)["phase"], "ready")
        verbs = [async_argv(h, i)[2] for i in range(5)]
        self.assertEqual(verbs, ["check", "fetch", "fetch", "stage-bundle", "stage-app"])

    def test_download_progress_bytes_and_step_texts(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h)))
        h.press("RIGHT"); h.press("A")
        self.assertEqual(su(h)["msg"], "正在准备下载…")
        h.write_home(".selfupdate/progress", "BYTES 50 100\n")
        h.advance(0.5)
        s = su(h)
        self.assertEqual(s["msg"], "正在下载 50% · B 取消")
        self.assertEqual(list(s["lines"]), ["正在下载 50% · B 取消"])
        self.assertIn("正在下载 50% · B 取消", plain(h.screen))
        h.write_home(".selfupdate/progress", "STEP verify\n")
        h.advance(0.5)
        s = su(h)
        self.assertEqual(s["msg"], "正在校验和安装…")
        self.assertEqual(list(s["lines"]), ["正在校验和安装…"])
        self.assertIn("正在校验和安装…", plain(h.screen))

    def test_b_cancel_writes_cancel_file_and_shows_cancelled_copy(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h)))
        h.press("RIGHT"); h.press("A")
        self.assertEqual(su(h)["phase"], "downloading")
        h.press("B")  # only action while the download dialog is up = cancel
        self.assertIn("cancel", (h.read_home(".selfupdate/cancel") or ""))
        self.assertIn("selfupdate: cancel requested", h.logs)
        self.assertTrue(h.complete_subprocess(status=1, stdout="FAIL cancelled"))
        s = su(h)
        self.assertEqual(s["phase"], "error")
        self.assertEqual(s["msg"], "已取消下载。")
        self.assertTrue(s["dialog"])
        self.assertEqual(s["title"], "更新未完成")
        self.assertEqual(list(s["buttons"]), ["关闭"])
        self.assertIn("已取消下载。", plain(h.screen))
        h.press("A")  # close the error dialog
        self.assertFalse(su(h)["dialog"])

    def test_space_and_generic_download_failure_copies(self):
        cases = [
            ("space", "FAIL space need=12288KB have=5120KB",
             "存储空间不足：需要 12 MB，可用 5 MB。"),
            ("sha", "FAIL sha256 mismatch",
             "下载或校验失败，已丢弃文件。请稍后重试；当前版本不受影响。"),
        ]
        for name, last, expect in cases:
            with self.subTest(case=name):
                h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
                start_check(h, manual=True)
                self.assertTrue(complete_check(h, make_info(h)))
                h.press("RIGHT"); h.press("A")
                self.assertTrue(h.complete_subprocess(status=1, stdout=last))
                s = su(h)
                self.assertEqual(s["phase"], "error")
                self.assertEqual(s["msg"], expect)
                self.assertTrue(s["dialog"])
                self.assertEqual(s["title"], "更新未完成")
                self.assertIn(expect, plain(h.screen))
                h.cleanup()

    def test_manual_check_reopens_ready_dialog_and_later_does_not_quit(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h)))
        h.press("RIGHT"); h.press("A")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch"))
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK stage-app"))
        self.assertEqual(su(h)["phase"], "ready")
        h.press("B")  # close; ready stays staged
        self.assertFalse(su(h)["dialog"])
        self.assertEqual(su(h)["phase"], "ready")
        selfupdate(h, "manual_check()")
        s = su(h)
        self.assertTrue(s["dialog"])
        self.assertEqual(s["title"], "新版本 26.12.21c 已就绪")
        self.assertEqual(list(s["buttons"]), ["下次启动时", "立即重启"])
        h.press("A")  # 下次启动时
        self.assertFalse(su(h)["dialog"])
        self.assertEqual(h.quit_code, 0)
        self.assertEqual(h.exits, 0)
        self.assertEqual(su(h)["phase"], "ready")


# ================================================ restart_now + on_started ===
class TestSelfUpdateRestartAndStartup(AuditTestCase):
    def test_restart_now_from_ready_dialog_writes_list_marker_and_quits_75(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        start_check(h, manual=True)
        self.assertTrue(complete_check(h, make_info(h)))
        h.press("RIGHT"); h.press("A")
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK fetch"))
        self.assertTrue(h.complete_subprocess(status=0, stdout="OK stage-app"))
        self.assertEqual(su(h)["phase"], "ready")
        h.press("RIGHT")  # focus 立即重启
        self.assertEqual(su(h)["index"], 2)
        h.press("A")
        self.assertEqual(h.quit_code, 75)
        self.assertEqual(h.exits, 1)
        self.assertEqual(h.read_home(".selfupdate/resume_once"),
                         "build=" + current_build_id(h) + "\nlist\n")
        self.assertIn("selfupdate: restart requested -> quit 75", h.logs)
        self.assertIn("app_update_check=", h.read_home("settings.txt") or "")

    def test_restart_now_while_playing_saves_channel_group_line_and_resume(self):
        h = self.boot(MULTILINE_PLAYLIST, settings=FAST)
        h.press("A"); h.finish_load()
        self.assertTrue(h.eval("require('testapi').get().state.playing"))
        key = str(h.eval("require('testapi').get().state.playRow.key"))
        group = str(h.eval("require('testapi').get().state.playRow.group"))
        ensure_su(h)
        selfupdate(h, "restart_now()")
        self.assertEqual(h.quit_code, 75)
        text = h.read_home(".selfupdate/resume_once") or ""
        self.assertIn("build=" + current_build_id(h), text)
        self.assertIn("key=" + key, text)
        self.assertIn("group=" + group, text)
        self.assertIn("line=1", text)
        self.assertIn("http://example.test/alpha/1.m3u8", h.read_home("resume.txt") or "")
        self.assertIn("selfupdate: restart requested -> quit 75", h.logs)

    def test_on_started_removes_matching_trial_and_keeps_other_build(self):
        h0 = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        build = current_build_id(h0)
        h0.cleanup()
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      home_files={"app/trial": build + "\n0\n"})
        self.assertFalse(h.home_exists("app/trial"), "matching trial must be cleared by on_started")
        h2 = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                       home_files={"app/trial": "uiux17\n0\n"})
        self.assertEqual((h2.read_home("app/trial") or "").splitlines()[0], "uiux17",
                         "a trial for another build must stay")

    def test_on_started_rollback_toast_consumes_files_and_skips_resume(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "app/rolled_back": "uiux37\n",
            ".selfupdate/resume_once": "build=uiux36\nkey=CCTV-2\ngroup=央视\nline=1\n",
        })
        self.assertEqual(h.eval("require('testapi').get().state.toast"),
                         "新版本启动失败，已恢复到 " + app_build(h) + "。")
        self.assertFalse(h.home_exists("app/rolled_back"))
        self.assertFalse(h.home_exists(".selfupdate/resume_once"))
        self.assertIsNone(h.last_load, "a rolled-back start must not resume/play")
        self.assertFalse(h.eval("require('testapi').get().state.playing"))
        self.assertIn("selfupdate: rolled back from uiux37", h.logs)

    def test_on_started_resume_once_plays_saved_channel_and_toasts(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      home_files={".selfupdate/resume_once":
                                  "build=tern-tv-26.12.21b\nkey=CCTV-2\ngroup=央视\nline=1\n"})
        self.assertEqual(h.last_load, "http://example.test/live/cctv2.m3u8")
        self.assertTrue(h.eval("require('testapi').get().state.playing"))
        expect = "已更新到 Tern TV " + app_build(h)
        self.assertEqual(h.eval("require('testapi').get().state.playMsg"), expect)
        self.assertFalse(h.home_exists(".selfupdate/resume_once"))
        self.assertIn("selfupdate: started updated build " + app_build(h) + " resumed", h.logs)

    def test_on_started_honors_previous_build_resume_when_starting_trial_copy(self):
        cur_id = "tern-tv-26.12.21b"
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "VERSION": "build=" + cur_id + "\nseq=26122102\nversion=26.12.21b\nlabel=26.12.21b\ncommit=abc1234\n",
            "app/trial": cur_id + "\n1\n",
            ".selfupdate/resume_once": "build=tern-tv-26.12.19\nlist\n",
        })
        # The previous release wrote its own build id in resume_once. A matching
        # trial proves this copy is the freshly started update, so it must still
        # resume/toast instead of silently dropping the marker.
        self.assertEqual(h.eval("require('testapi').get().state.toast"),
                         "已更新到 Tern TV " + app_build(h))
        self.assertEqual(app_build(h), "26.12.21b", "matching release VERSION must not show +dev")
        self.assertFalse(h.home_exists("app/trial"))
        self.assertFalse(h.home_exists(".selfupdate/resume_once"))
        self.assertIn("selfupdate: started updated build " + app_build(h), h.logs)
        self.assertIsNone(h.last_load, "list resume must not start playback")

    def test_on_started_ignores_resume_once_for_other_build(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      home_files={".selfupdate/resume_once":
                                  "build=uiux17\nkey=CCTV-2\ngroup=央视\nline=1\n"})
        self.assertIsNone(h.last_load)
        self.assertFalse(h.eval("require('testapi').get().state.playing"))
        self.assertFalse(h.home_exists(".selfupdate/resume_once"))
        self.assertIsNone(h.eval("require('testapi').get().state.playMsg"))
        self.assertNotIn("started updated build", h.logs)

    def test_pending_restart_skips_splash_and_still_resumes(self):
        splash = {"theme": "amber", "splash": "1", "splash_seconds": "2", "timeout": 10}
        h = self.boot(DEFAULT_PLAYLIST, settings=splash, preload_script=BITMAP_RECORDER,
                      env={"TERN_SPLASH_MS": None},
                      home_files={".selfupdate/resume_once":
                                  "build=tern-tv-26.12.21b\nkey=CCTV-2\ngroup=央视\nline=1\n"})
        self.assertFalse(h.eval("require('testapi').get().state.splash"),
                         "an update restart must skip the splash")
        self.assertEqual(h.last_load, "http://example.test/live/cctv2.m3u8")
        self.assertFalse(any("splash:" in line for line in h.logs.splitlines()))
        h.cleanup()
        ctrl = self.boot(DEFAULT_PLAYLIST, settings=splash, preload_script=BITMAP_RECORDER,
                         env={"TERN_SPLASH_MS": None})
        self.assertTrue(ctrl.eval("require('testapi').get().state.splash"),
                        "control: without resume_once the same settings show the splash")


# ============================================================== auto-check ====
class TestSelfUpdateAutoCheck(AuditTestCase):
    def test_maybe_auto_check_gates_toggle_playing_and_busy(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        api = test_api(h)
        api.settings.app_update_check = False
        self.assertFalse(bool(api.SelfUpdate.maybe_auto_check()))
        api.settings.app_update_check = True
        api.state.playing = True
        self.assertFalse(bool(api.SelfUpdate.maybe_auto_check()))
        api.state.playing = False
        api.state.updateBusy = True
        self.assertFalse(bool(api.SelfUpdate.maybe_auto_check()))
        api.state.updateBusy = False
        self.assertEqual(len(h.async_calls), 0, "gated auto checks must not launch selfupdate.sh")
        self.assertEqual(su(h)["phase"], "idle")

    def test_maybe_auto_check_24h_stamp_and_negative_age(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        api = test_api(h)
        ensure_su(h)
        h.write_home(".selfupdate/last_check", str(int(time.time()) - 3600))
        self.assertFalse(bool(api.SelfUpdate.maybe_auto_check()))
        self.assertEqual(len(h.async_calls), 0)
        h.write_home(".selfupdate/last_check", str(int(time.time()) + 3600))
        self.assertTrue(bool(api.SelfUpdate.maybe_auto_check()))
        self.assertEqual(len(h.async_calls), 1)
        self.assertEqual(su(h)["phase"], "checking")
        self.assertEqual(async_argv(h)[2], "check")
        self.assertFalse(bool(api.SelfUpdate.maybe_auto_check()),
                         "a check already in progress must not start another")
        self.assertEqual(len(h.async_calls), 1)

    def test_auto_check_timer_only_fires_at_15s_when_enabled(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST,
                      env={"TERN_SELFUPDATE_AUTOCHECK": "1"})
        h.advance(14.9)
        self.assertEqual(len(h.async_calls), 0)
        self.assertEqual(su(h)["phase"], "idle")
        h.advance(0.2)
        self.assertEqual(su(h)["phase"], "checking")
        self.assertEqual(len(h.async_calls), 1)
        self.assertEqual(async_argv(h)[2], "check")
        h.cleanup()
        off = self.boot(DEFAULT_PLAYLIST, settings=dict(FAST, app_update_check="0"),
                        env={"TERN_SELFUPDATE_AUTOCHECK": "1"})
        off.advance(16.0)
        self.assertEqual(len(off.async_calls), 0)
        off.cleanup()
        default = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        default.advance(16.0)
        self.assertEqual(len(default.async_calls), 0,
                         "the harness default TERN_SELFUPDATE_AUTOCHECK=0 keeps timing tests deterministic")


# ================================================ settings + about + menu ======
class TestSelfUpdateSettingsAndAbout(AuditTestCase):
    def test_maintenance_rows_appended_and_check_row_action_flow(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        api = test_api(h)
        rows = lua_to_py(api.SettingsKit.rows("maint"))
        ids = [str(r["id"]) for r in rows]
        self.assertEqual(ids, ["clear_goodlines", "view_logs", "reset_defaults", "auto_update",
                               "hidden_lines", "check_update", "app_update_check"])
        self.assertEqual(str(rows[-2]["value"]), "检查")
        self.assertEqual(str(rows[-1]["value"]), "开")
        for r in rows:
            self.assertTrue(str(r.get("desc") or ""), "%s missing desc" % r["id"])
        self.assertEqual(str(rows[-2]["desc"]), "从 GitHub 发布页检查 Tern TV 新版本。")
        open_settings(h, "maint")
        self.assertIn("检查新版本", plain(h.screen))
        self.assertIn("自动检查新版本", plain(h.screen))
        h.press("DOWN", 5)  # row 6 = 检查新版本
        self.assertIn("从 GitHub 发布页检查 Tern TV 新版本。", plain(h.screen))
        h.press("A")
        self.assertEqual(su(h)["phase"], "checking")
        self.assertEqual(len(h.async_calls), 1)
        self.assertTrue(complete_check(h, make_info(h)))
        self.assertEqual(su(h)["phase"], "available")
        self.assertIn("新版本 26.12.21c", plain(h.screen))
        h.press("B")  # close the available dialog -> back to settings
        self.assertFalse(su(h)["dialog"])
        self.assertIn("有新版本 26.12.21c", plain(h.screen), "maintenance row value should reflect available")
        self.assertEqual(check_value(h), "有新版本 26.12.21c")

    def test_auto_check_toggle_row_persists_to_settings_file(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        open_settings(h, "maint")
        h.press("DOWN", 6)  # row 7 = 自动检查新版本
        self.assertIn("自动检查新版本", plain(h.screen))
        self.assertIn("每天最多检查一次，只下载你确认的更新。", plain(h.screen))
        h.press("A")
        self.assertIn("app_update_check=0", h.read_home("settings.txt") or "")
        self.assertFalse(bool(test_api(h).settings.app_update_check))
        self.assertIn("自动检查新版本: 关", plain(h.screen))
        h.press("A")
        self.assertIn("app_update_check=1", h.read_home("settings.txt") or "")
        self.assertTrue(bool(test_api(h).settings.app_update_check))

    def test_rollback_row_only_with_older_copy_and_confirm_marks_bad(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST)
        plain_ids = [str(r["id"]) for r in lua_to_py(test_api(h).SettingsKit.rows("maint"))]
        self.assertNotIn("rollback_update", plain_ids, "no older copy -> no rollback row")
        h.cleanup()
        older = {
            "app/a/VERSION": "build=tern-tv-beta-20261219-uiux17\nseq=17\nversion=2026.12.19\nlabel=uiux17\n",
            "app/a/run.sh": "#!/bin/bash\n",
            "app/a/src/tv.lua": "--\n",
        }
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=older)
        self.assertEqual(str(h.eval("require('testapi').get().SelfUpdate.older_copy()")), "uiux17")
        rows = lua_to_py(test_api(h).SettingsKit.rows("maint"))
        self.assertEqual(str(rows[-1]["id"]), "rollback_update")
        self.assertEqual(str(rows[-1]["value"]), "uiux17")
        self.assertTrue(str(rows[-1].get("desc") or ""))
        open_settings(h, "maint")
        h.press("DOWN", 7)  # row 8 = 回退到上一版本
        self.assertIn("回退到上一版本", plain(h.screen))
        h.press("A")
        self.assertIn("回退到 uiux17？", plain(h.screen))
        self.assertIn("当前版本 " + app_build(h) + " 将不再自动启动。", plain(h.screen))
        self.assertIn("回退并重启", plain(h.screen))
        h.press("RIGHT")
        h.press("A")
        self.assertEqual(h.quit_code, 75)
        self.assertEqual(h.read_home("app/bad"), current_build_id(h) + "\n")
        self.assertEqual(h.read_home("app/rolled_back_manual"), "uiux17\n")
        self.assertIn("selfupdate: manual rollback from " + app_build(h), h.logs)

    def test_about_program_slot_and_check_hint_modern_retro_and_a_starts_check(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_theme(self, theme)
                h.press("START"); h.press("DOWN", 4); h.press("A")
                text = visible_text(h, theme)
                self.assertIn("程序: base · " + app_build(h), text)
                self.assertIn("检查新版本：A", text)
                self.assertIn("检查新版本", text)
                self.assertIn("许可：GPL-3.0-or-later · 见“许可”", text)
                if theme != "modern":
                    self.assertIn("A 检查新版本   X 重播开机动画   L1/R1 切换   B 返回", text)
                # A on About checks in place: stay on About, show the checking
                # line, then the result (do NOT bounce back to the menu/list).
                reset_bitmap_texts(h)
                h.press("A")
                self.assertEqual(su(h)["phase"], "checking")
                self.assertEqual(len(h.async_calls), 1)
                self.assertEqual(async_argv(h)[2], "check")
                self.assertTrue(h.eval("require('testapi').get().state.about"))
                self.assertIn("正在检查新版本…", visible_text(h, theme))
                reset_bitmap_texts(h)
                complete_check(h, make_info(h, seq=app_seq(h)))
                self.assertTrue(h.eval("require('testapi').get().state.about"))
                self.assertEqual(su(h)["phase"], "latest")
                self.assertIn("已是最新版本 · " + app_build(h), visible_text(h, theme))
                self.assertIsNone(h.eval("require('testapi').get().state.toast"),
                                  "latest from About must report in place, not as a list toast")
                h.press("B")
                self.assertIsNone(h.eval("require('testapi').get().state.about"),
                                  "B still leaves About (to the menu)")
                h.cleanup()

    def test_about_a_available_uses_same_update_dialog_and_stays_on_about(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_theme(self, theme)
                h.press("START"); h.press("DOWN", 4); h.press("A")
                reset_bitmap_texts(h)
                h.press("A")
                complete_check(h, make_info(h))
                self.assertTrue(h.eval("require('testapi').get().state.about"))
                self.assertEqual(su(h)["phase"], "available")
                self.assertTrue(su(h)["dialog"])
                text = visible_text(h, theme)
                self.assertIn("新版本 26.12.21c", text)
                self.assertIn("下载并安装", text)
                # "稍后" closes only the dialog and returns to About's status.
                reset_bitmap_texts(h)
                h.press("A")
                self.assertFalse(su(h)["dialog"])
                self.assertTrue(h.eval("require('testapi').get().state.about"))
                self.assertIn("有新版本 26.12.21c · 按 A 查看", visible_text(h, theme))
                # A again reopens the same available dialog; no second check.
                reset_bitmap_texts(h)
                h.press("A")
                self.assertTrue(su(h)["dialog"])
                self.assertEqual(len(h.async_calls), 1)
                self.assertIn("下载并安装", visible_text(h, theme))
                h.cleanup()

    def test_about_a_error_dialog_closes_back_to_about_status(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_theme(self, theme)
                h.press("START"); h.press("DOWN", 4); h.press("A")
                reset_bitmap_texts(h)
                h.press("A")
                h.complete_subprocess(status=1, stdout="FAIL network rc=22")
                self.assertTrue(h.eval("require('testapi').get().state.about"))
                self.assertEqual(su(h)["phase"], "error")
                self.assertTrue(su(h)["dialog"])
                self.assertIn("无法连接更新服务器", visible_text(h, theme))
                reset_bitmap_texts(h)
                h.press("A")  # close the error dialog
                self.assertFalse(su(h)["dialog"])
                self.assertTrue(h.eval("require('testapi').get().state.about"))
                self.assertIn("无法连接更新服务器", visible_text(h, theme))
                self.assertIn("检查新版本", visible_text(h, theme))  # footer still offers re-check
                h.cleanup()

    def test_menu_badge_appears_only_when_update_available_modern_retro(self):
        for theme in ("modern", "amber"):
            with self.subTest(theme=theme):
                h = boot_theme(self, theme)
                h.press("START")
                self.assertNotIn("设置 ●", visible_text(h, theme))
                h.press("B")
                start_check(h, manual=False)
                self.assertTrue(complete_check(h, make_info(h)))
                self.assertEqual(su(h)["phase"], "available")
                self.assertFalse(su(h)["dialog"])
                if theme != "modern":
                    reset_bitmap_texts(h)
                h.press("START")
                text = visible_text(h, theme)
                self.assertIn("设置 ●", text, "%s menu needs the update badge" % theme)
                self.assertIn("关于", text)
                h.cleanup()

    def test_app_dir_slot_app_a_in_about(self):
        root = TMP / ("selfupdate-slot-" + uuid.uuid4().hex[:8])
        app_a = root / "home" / "app" / "a"
        app_a.mkdir(parents=True, exist_ok=True)
        self.addCleanup(shutil.rmtree, root, True)
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, root=root,
                      env={"TERN_APP_DIR": app_a.as_posix()})
        self.assertEqual(su(h)["slot"], "app/a")
        self.assertEqual(str(h.eval("require('testapi').get().SelfUpdate.slot_label()")), "app/a")
        h.press("START"); h.press("DOWN", 4); h.press("A")
        text = plain(h.screen)
        self.assertIn("程序: app/a · " + app_build(h), text)
        self.assertNotIn("程序: base", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)

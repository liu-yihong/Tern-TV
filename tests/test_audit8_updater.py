# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-8 V3: bundle-id guarded .staged promotion + leftover staged cleanup."""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from lua_harness import DEFAULT_PLAYLIST  # noqa: E402
from test_audit import AuditTestCase, FAST  # noqa: E402
from test_selfupdate_lua import async_argv  # noqa: E402
from test_selfupdate_release import BASH, UNZIP, BUILD_ID, _make_update_zip  # noqa: E402


def _call_index(h, *needles):
    for i, c in enumerate(h.async_calls):
        argv = c["args"].get("args") or []
        text = " ".join(str(x) for x in argv)
        if all(n in text for n in needles):
            return i
    return None


class TestAudit8V3Static(unittest.TestCase):
    sh = (PROJECT / "deploy" / "selfupdate.sh").read_text(encoding="utf-8")
    lua = (PROJECT / "src" / "selfupdate.lua").read_text(encoding="utf-8")

    def test_stage_bundle_writes_id_and_stage_app_guards_promotion(self):
        sb = self.sh.split("stage-bundle)", 1)[1]
        self.assertIn('printf \'%s\' "$id" > "$GAMEDIR/gate3a-mpv.new/.staged"', sb)
        sa = self.sh.split("stage-app)", 1)[1].split("stage-bundle)", 1)[0]
        self.assertIn('expect_bundle="$' + '{5:-}"', sa)
        self.assertIn('_staged_id=$(cat "$GAMEDIR/gate3a-mpv.new/.staged"', sa)
        self.assertIn('[ -n "$expect_bundle" ] && [ "$_staged_id" = "$expect_bundle" ]', sa)
        self.assertIn('rm -rf "$GAMEDIR/gate3a-mpv.new"', sa)
        self.assertIn('rm -f "$SU_DIR/SOURCE-full.staged"', sa)
        self.assertIn('"rm", "-rf", "--"', self.lua)
        self.assertIn('cleanup_leftover_staged_async', self.lua)
        self.assertIn('cleanup_leftover_staged_async()', self.lua)
        self.assertIn("WHATS_NEW.json", self.lua)

    def test_lua_passes_expected_bundle_id_to_stage_app(self):
        self.assertIn('local expect_bundle = p.bundle and tostring(info.bundle_id or "") or ""', self.lua)
        self.assertIn('script({ "stage-app", SU .. "/app.zip", tostring(info.build), tostring(info.seq), expect_bundle }', self.lua)


class TestAudit8V3LeftoverCleanup(AuditTestCase):
    def _files(self):
        return {
            "gate3a-mpv.new/.staged": "old-bundle-id",
            "gate3a-mpv.new/SHA256SUMS": "old manifest",
            "gate3a-mpv.new/bin/mpv": "old binary",
            "gate3a-mpv.old/marker.txt": "old bundle must survive",
            ".selfupdate/SOURCE-full.staged": "old source text",
            ".selfupdate/update.json": "{}\n",
            ".selfupdate/app.zip": "x",
        }

    def test_leftover_staged_tree_and_source_removed_async_and_logged(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=self._files())
        self.assertTrue(h.home_exists("gate3a-mpv.new/.staged"), "cleanup must be async, not before boot returns")
        self.assertTrue(h.home_exists(".selfupdate/SOURCE-full.staged"))
        i = _call_index(h, "gate3a-mpv.new", "SOURCE-full.staged")
        self.assertIsNotNone(i, "V3: leftover .staged cleanup must launch an async rm")
        argv = async_argv(h, i)
        self.assertEqual(argv[:3], ["rm", "-rf", "--"])
        self.assertIn((h.home / "gate3a-mpv.new").as_posix(), argv)
        self.assertIn((h.home / ".selfupdate" / "SOURCE-full.staged").as_posix(), argv)
        self.assertFalse(any("gate3a-mpv.new" in c for c in h.executes),
                         "no blocking cleanup before the callback")
        self.assertTrue(h.complete_subprocess(index=i, status=0, stdout=""))
        self.assertFalse(h.home_exists("gate3a-mpv.new"))
        self.assertFalse(h.home_exists(".selfupdate/SOURCE-full.staged"))
        self.assertTrue(h.home_exists("gate3a-mpv.old/marker.txt"), "V3 cleanup must not touch gate3a-mpv.old")
        self.assertIn("leftover staged bundle cleanup OK", h.logs)

    def test_ready_tree_is_not_removed(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "gate3a-mpv.new/.ready": "",
            "gate3a-mpv.new/marker.txt": "ready tree",
        })
        self.assertIsNone(_call_index(h, "gate3a-mpv.new"),
                          "a .ready tree belongs to the stub; start cleanup must not touch it")
        self.assertTrue(h.home_exists("gate3a-mpv.new/.ready"))
        self.assertTrue(h.home_exists("gate3a-mpv.new/marker.txt"))

    def test_leftover_cleanup_failure_logs_and_leaves_files(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files=self._files())
        i = _call_index(h, "gate3a-mpv.new", "SOURCE-full.staged")
        self.assertTrue(h.complete_subprocess(index=i, status=1, stderr="rm: device busy"))
        self.assertTrue(h.home_exists("gate3a-mpv.new/.staged"))
        self.assertTrue(h.home_exists(".selfupdate/SOURCE-full.staged"))
        self.assertIn("leftover staged bundle cleanup failed", h.logs)
        self.assertIn("device busy", h.logs)

    def test_source_only_leftover_is_cleaned_async(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            ".selfupdate/SOURCE-full.staged": "old source",
        })
        i = _call_index(h, "SOURCE-full.staged")
        self.assertIsNotNone(i)
        self.assertTrue(h.complete_subprocess(index=i, status=0, stdout=""))
        self.assertFalse(h.home_exists(".selfupdate/SOURCE-full.staged"))
        self.assertIn("leftover staged bundle cleanup OK", h.logs)

    def test_ready_present_with_staged_keeps_ready(self):
        h = self.boot(DEFAULT_PLAYLIST, settings=FAST, home_files={
            "gate3a-mpv.new/.ready": "",
            "gate3a-mpv.new/.staged": "old-id",
        })
        self.assertIsNone(_call_index(h, "gate3a-mpv.new"), "do not remove a .new tree that has .ready")
        self.assertTrue(h.home_exists("gate3a-mpv.new/.ready"))


class _ShellBase(unittest.TestCase):
    def _run(self, args, env_extra):
        import os
        env = os.environ.copy()
        env.update(env_extra)
        return subprocess.run([BASH, str(PROJECT / "deploy" / "selfupdate.sh")] + list(args),
                              capture_output=True, text=True, timeout=60, env=env)

    def _bid(self, full_zip):
        with zipfile.ZipFile(full_zip) as zf:
            return hashlib.sha256(zf.read("ports/tern-tv/gate3a-mpv/SHA256SUMS")).hexdigest()[:12]

    def _env(self, gamedir, **extra):
        env = {"TERN_GAMEDIR": str(gamedir), "TERN_HOME": str(gamedir), "TERN_APP_DIR": str(gamedir)}
        env.update(extra)
        return env


@unittest.skipUnless(BASH and UNZIP, "bash+unzip not usable here")
class TestAudit8V3Shell(_ShellBase):
    def _new_work(self, prefix):
        import uuid
        root = HERE / ".tmp" / (prefix + "-" + uuid.uuid4().hex[:8])
        root.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, root, True)
        return root

    def test_stage_bundle_id_and_matching_stage_app_promotes(self):
        work = self._new_work("audit8-v3-match")
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        full_zip = work / "full.zip"
        _make_update_zip(full_zip, BUILD_ID, 18, gate3a=True, source_variant="full")
        bid = self._bid(full_zip)
        env = self._env(gamedir, TERN_HWDEC_BUNDLE="1")
        proc = self._run(["stage-bundle", str(full_zip), bid], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        staged = gamedir / "gate3a-mpv.new" / ".staged"
        self.assertEqual(staged.read_text(encoding="utf-8"), bid)
        self.assertFalse((gamedir / "gate3a-mpv.new" / ".ready").exists())
        app_zip = work / "app.zip"
        _make_update_zip(app_zip, BUILD_ID, 18, source_variant="lean")
        proc = self._run(["stage-app", str(app_zip), BUILD_ID, "18", bid], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue((gamedir / "gate3a-mpv.new" / ".ready").is_file())
        self.assertFalse(staged.exists())

    def test_mismatched_expected_id_does_not_promote_and_cleans_tree(self):
        work = self._new_work("audit8-v3-mismatch")
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        (gamedir / "gate3a-mpv").mkdir()
        (gamedir / "gate3a-mpv" / "old.txt").write_text("old", encoding="utf-8")
        full_zip = work / "full.zip"
        _make_update_zip(full_zip, BUILD_ID, 18, gate3a=True, source_variant="full")
        bid = self._bid(full_zip)
        env = self._env(gamedir)
        proc = self._run(["stage-bundle", str(full_zip), bid], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        app_zip = work / "app.zip"
        _make_update_zip(app_zip, BUILD_ID, 18, source_variant="lean")
        proc = self._run(["stage-app", str(app_zip), BUILD_ID, "18", "000000000000"], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse((gamedir / "gate3a-mpv.new").exists())
        self.assertFalse((gamedir / ".selfupdate" / "SOURCE-full.staged").exists())
        self.assertTrue((gamedir / "gate3a-mpv" / "old.txt").is_file())
        self.assertFalse((gamedir / "gate3a-mpv.new" / ".ready").exists())

    def test_app_only_update_with_stale_staged_does_not_promote_and_cleans(self):
        work = self._new_work("audit8-v3-apponly")
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        newtree = gamedir / "gate3a-mpv.new"; newtree.mkdir(parents=True)
        (newtree / ".staged").write_text("some-other-bundle", encoding="utf-8")
        (newtree / "SHA256SUMS").write_text("stale", encoding="utf-8")
        su = gamedir / ".selfupdate"; su.mkdir()
        (su / "SOURCE-full.staged").write_text("Build: stale   Variant: full\n", encoding="utf-8")
        app_zip = work / "app.zip"
        _make_update_zip(app_zip, BUILD_ID, 18, source_variant="lean")
        env = self._env(gamedir)
        proc = self._run(["stage-app", str(app_zip), BUILD_ID, "18"], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse(newtree.exists(), "app-only update must remove a stale .staged tree")
        self.assertFalse((su / "SOURCE-full.staged").exists())
        self.assertFalse((gamedir / "gate3a-mpv.new" / ".ready").exists())
        self.assertTrue((gamedir / "app" / "a" / "VERSION").is_file())

    def test_old_caller_missing_expected_id_does_not_promote_even_if_staged_matches(self):
        work = self._new_work("audit8-v3-oldcaller")
        gamedir = work / "gamedir"; (gamedir / "app").mkdir(parents=True)
        newtree = gamedir / "gate3a-mpv.new"; newtree.mkdir(parents=True)
        (newtree / ".staged").write_text("bundle-id-123", encoding="utf-8")
        app_zip = work / "app.zip"
        _make_update_zip(app_zip, BUILD_ID, 18, source_variant="lean")
        env = self._env(gamedir)
        proc = self._run(["stage-app", str(app_zip), BUILD_ID, "18"], env)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse(newtree.exists())
        self.assertFalse((gamedir / "gate3a-mpv.new" / ".ready").exists())


if __name__ == "__main__":
    unittest.main()

# SPDX-License-Identifier: GPL-3.0-or-later
"""AUDIT-11 Y1: atomic --cut and --pre-tag release-tooling tests.

The git tests create throwaway repositories under tests/.tmp (ignored by the
outer tern-tv repo) so no real release cuts, tags or commits are touched.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def _load_br():
    spec = importlib.util.spec_from_file_location("tern_build_release_audit11",
                                                  PROJECT / "tools" / "build_release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BR = _load_br()
HAVE_BUNDLE = (BR.BUNDLE_SRC / "bin" / "mpv").is_file()
GIT = shutil.which("git")


def _tmpdir(prefix):
    root = HERE / ".tmp"
    root.mkdir(exist_ok=True)
    d = root / ("%s-%s" % (prefix, uuid.uuid4().hex[:8]))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _git(root, *args, check=True):
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=120)
    if check and proc.returncode != 0:
        raise AssertionError("git %s failed rc=%s\nstdout=%s\nstderr=%s" % (
            " ".join(args), proc.returncode, proc.stdout, proc.stderr))
    return proc


def _init_repo(root):
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "audit11-tooling@example.invalid")
    _git(root, "config", "user.name", "AUDIT-11 tooling test")
    _git(root, "config", "commit.gpgsign", "false")


def _copy_tool(root):
    dst = root / "tools" / "build_release.py"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PROJECT / "tools" / "build_release.py", dst)


def _config_text(version, seq):
    return ('Config.APP_VERSION = "%s"\nConfig.APP_BUILD = "%s"\nConfig.APP_SEQ = %d\n' % (
        version, version, seq))


def _update_info(version, seq, **extra):
    info = {"schema": 1, "build": "tern-tv-" + version, "seq": seq, "version": version,
            "label": version, "published": "2026-12-21T00:00:00Z", "min_seq": 18,
            "bundle_id": "0" * 12, "notes_zh": [], "assets": {}}
    info.update(extra)
    return info


def _write_pretag_files(root, *, version="26.12.21", seq=26122101, info=None,
                        cuts=None, config=None):
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "release").mkdir(parents=True, exist_ok=True)
    (root / "src" / "config.lua").write_text(
        config if config is not None else _config_text(version, seq), encoding="utf-8")
    (root / "release" / "cuts.txt").write_text(
        cuts if cuts is not None else ("26.12.20\n26.12.21\n"), encoding="utf-8")
    payload = info if info is not None else _update_info(version, seq)
    (root / "release" / "tern-update.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _run_tool(root, *args, timeout=240):
    return subprocess.run([sys.executable, "tools/build_release.py", *args], cwd=str(root),
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout)


def _copy_project(root, *, with_bundle):
    """Copy only what payload building needs, like a clean checkout plus bundle."""
    for name in ("src", "assets", "deploy", "tools"):
        shutil.copytree(PROJECT / name, root / name, dirs_exist_ok=True)
    for name in (".gitignore", ".gitattributes", "README.md", "THIRD_PARTY.md", "LICENSE",
                 "fonts.conf"):
        src = PROJECT / name
        if src.is_file():
            shutil.copy2(src, root / name)
    if with_bundle and HAVE_BUNDLE:
        dst = root / "github-build" / "artifact-gate3a" / "gate3a-mpv"
        shutil.copytree(BR.BUNDLE_SRC, dst, dirs_exist_ok=True)
    (root / "release").mkdir(exist_ok=True)
    for name in ("cuts.txt", "tern-update.json"):
        src = PROJECT / "release" / name
        shutil.copy2(src, root / "release" / name)


def _commit_all(root, msg):
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", msg)


class TestPreTagCheck(unittest.TestCase):
    def _repo(self, **kwargs):
        root = _tmpdir("audit11-pretag")
        self.addCleanup(shutil.rmtree, root, True)
        _init_repo(root)
        _copy_tool(root)
        _write_pretag_files(root, **kwargs)
        _commit_all(root, "valid cut commit")
        return root

    def _pretag(self, root, *args):
        return _run_tool(root, "--pre-tag", *args, timeout=60)

    def test_valid_head_and_ref_arguments(self):
        root = self._repo()
        sha = _git(root, "rev-parse", "HEAD").stdout.strip()
        for args in ((), ("HEAD",), (sha,)):
            with self.subTest(args=args):
                p = self._pretag(root, *args)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertIn("PRE-TAG OK", p.stdout)

    def test_existing_tag_at_same_commit_is_allowed(self):
        root = self._repo()
        _git(root, "tag", "v26.12.21")
        p = self._pretag(root)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("PRE-TAG OK", p.stdout)
        self.assertIn("tag already at target", p.stdout)

    def test_existing_tag_at_another_commit_is_rejected(self):
        root = self._repo()
        _git(root, "tag", "v26.12.21")
        _git(root, "commit", "--allow-empty", "-m", "docs-only follow-up")
        p = self._pretag(root)
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("PRE-TAG FAILED", p.stdout)
        self.assertIn("tag v26.12.21 already exists at", p.stdout)
        self.assertIn("not at target", p.stdout)

    def test_uncommitted_cut_owned_files_are_rejected(self):
        for rel in ("src/config.lua", "release/cuts.txt", "release/tern-update.json"):
            with self.subTest(rel=rel):
                root = self._repo()
                p = root / rel
                p.write_text(p.read_text(encoding="utf-8") + "\n", encoding="utf-8")
                out = self._pretag(root)
                self.assertNotEqual(out.returncode, 0, out.stdout + out.stderr)
                self.assertIn("uncommitted changes", out.stdout)
                self.assertIn("commit them first", out.stdout)

    def test_unrelated_untracked_file_does_not_block_pretag(self):
        root = self._repo()
        (root / "scratch-notes.txt").write_text("unrelated local note\n", encoding="utf-8")
        out = self._pretag(root)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_bad_config_identity_fields_are_rejected(self):
        bad = {
            "version": (_config_text("26.12.20", 26122101), "APP_VERSION"),
            "alias": (_config_text("26.12.21", 26122101).replace(
                'Config.APP_BUILD = "26.12.21"', 'Config.APP_BUILD = "uiux99"'), "APP_BUILD"),
            "seq": (_config_text("26.12.21", 26122001), "APP_SEQ"),
        }
        for name, (cfg, needle) in bad.items():
            with self.subTest(field=name):
                root = self._repo()
                (root / "src" / "config.lua").write_text(cfg, encoding="utf-8")
                _commit_all(root, "bad config " + name)
                out = self._pretag(root)
                self.assertNotEqual(out.returncode, 0, out.stdout + out.stderr)
                self.assertIn("PRE-TAG FAILED", out.stdout)
                self.assertIn(needle, out.stdout)

    def test_last_cut_mismatch_is_rejected(self):
        root = self._repo()
        (root / "release" / "cuts.txt").write_text(
            "26.12.20\n26.12.21\n26.12.22\n", encoding="utf-8")
        _commit_all(root, "extra cut line")
        out = self._pretag(root)
        self.assertNotEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("last cut", out.stdout)

    def test_update_json_mismatch_or_missing_is_rejected(self):
        cases = {
            "version": _update_info("26.12.20", 26122101),
            "seq": _update_info("26.12.21", 26122001),
            "build": _update_info("26.12.21", 26122101, build="tern-tv-wrong"),
            "malformed": None,
        }
        for name, info in cases.items():
            with self.subTest(field=name):
                root = self._repo()
                p = root / "release" / "tern-update.json"
                if info is None:
                    p.write_text("{not json\n", encoding="utf-8")
                else:
                    p.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
                _commit_all(root, "bad update json " + name)
                out = self._pretag(root)
                self.assertNotEqual(out.returncode, 0, out.stdout + out.stderr)
                self.assertIn("PRE-TAG FAILED", out.stdout)

        root = self._repo()
        _git(root, "rm", "-q", "release/tern-update.json")
        _git(root, "commit", "-qm", "remove update json")
        out = self._pretag(root)
        self.assertNotEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("missing release/tern-update.json", out.stdout)

    def test_unknown_ref_and_non_git_dir_fail_cleanly(self):
        root = self._repo()
        out = self._pretag(root, "no-such-ref")
        self.assertNotEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("unknown ref", out.stdout)

        plain = _tmpdir("audit11-pretag-nogit")
        self.addCleanup(shutil.rmtree, plain, True)
        _copy_tool(plain)
        _write_pretag_files(plain)
        out2 = self._pretag(plain)
        self.assertNotEqual(out2.returncode, 0, out2.stdout + out2.stderr)
        self.assertIn("not the root of a git worktree", out2.stdout)


class TestCutGitGuards(unittest.TestCase):
    def _tiny_repo(self, *, with_bundle=False):
        root = _tmpdir("audit11-cutguard")
        self.addCleanup(shutil.rmtree, root, True)
        _init_repo(root)
        if with_bundle:
            _copy_project(root, with_bundle=True)
        else:
            _copy_project(root, with_bundle=False)
        _commit_all(root, "baseline")
        return root

    def test_dirty_tracked_tree_is_refused_before_any_write(self):
        root = self._tiny_repo()
        cfg = root / "src" / "config.lua"
        before = cfg.read_text(encoding="utf-8")
        # Dirty the tracked config regardless of the current flight version
        # (hardcoding 26.12.21 broke on the 26.12.21b cut).
        cfg.write_text(re.sub(r'(Config\.APP_VERSION\s*=\s*)"[^"]*"',
                              r'\1"99.99.99"', before, count=1), encoding="utf-8")
        cuts_before = (root / "release" / "cuts.txt").read_bytes()
        head_before = _git(root, "rev-parse", "HEAD").stdout.strip()
        p = _run_tool(root, "--cut", "--variant", "lean")
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        text = p.stdout + p.stderr
        self.assertIn("not clean", text)
        self.assertIn("commit or stash", text)
        self.assertEqual((root / "release" / "cuts.txt").read_bytes(), cuts_before)
        self.assertEqual(_git(root, "rev-parse", "HEAD").stdout.strip(), head_before)
        self.assertFalse(list((root / "release").glob("*-lean.zip.sha256")))

    def test_dirty_untracked_file_is_refused(self):
        root = self._tiny_repo()
        (root / "scratch-uncommitted.txt").write_text("dirty\n", encoding="utf-8")
        p = _run_tool(root, "--cut", "--variant", "lean")
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("not clean", p.stdout + p.stderr)
        self.assertIn("commit or stash", p.stdout + p.stderr)

    def test_cut_dry_run_stays_read_only_even_with_dirty_tree(self):
        root = self._tiny_repo()
        (root / "scratch-uncommitted.txt").write_text("dirty\n", encoding="utf-8")
        head = _git(root, "rev-parse", "HEAD").stdout.strip()
        cuts = (root / "release" / "cuts.txt").read_bytes()
        p = _run_tool(root, "--cut", "--dry-run")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("DRY-RUN cut: version", p.stdout)
        self.assertEqual(_git(root, "rev-parse", "HEAD").stdout.strip(), head)
        self.assertEqual((root / "release" / "cuts.txt").read_bytes(), cuts)

    def test_cut_in_git_worktree_requires_standard_release_paths(self):
        root = self._tiny_repo()
        p = _run_tool(root, "--cut", "--variant", "lean", "--out-dir", str(root / "elsewhere"))
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("must write into release/", p.stdout + p.stderr)
        self.assertEqual(_git(root, "status", "--porcelain").stdout.strip(), "")


class TestCutAutoCommitLean(unittest.TestCase):
    def test_cut_auto_commits_config_cuts_and_lean_sidecar(self):
        root = _tmpdir("audit11-autocommit-lean")
        self.addCleanup(shutil.rmtree, root, True)
        _init_repo(root)
        _copy_project(root, with_bundle=False)
        _commit_all(root, "baseline")
        self.assertEqual(_git(root, "status", "--porcelain").stdout.strip(), "")

        old_update = (root / "release" / "tern-update.json").read_bytes()
        p = _run_tool(root, "--cut", "--variant", "lean")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(_git(root, "status", "--porcelain", "--untracked-files=all").stdout.strip(), "")
        new_cut = (root / "release" / "cuts.txt").read_text(encoding="utf-8").splitlines()[-1]
        build = "tern-tv-" + new_cut
        changed = _git(root, "show", "--name-only", "--format=", "HEAD").stdout.splitlines()
        self.assertEqual(set(changed), {
            "src/config.lua", "release/cuts.txt",
            "release/%s-lean.zip.sha256" % build,
        })
        self.assertIn(build, _git(root, "log", "-1", "--format=%s").stdout)
        self.assertTrue((root / "release" / ("%s-lean.zip.sha256" % build)).is_file())
        self.assertFalse((root / "release" / ("%s-full.zip.sha256" % build)).exists())
        self.assertEqual((root / "release" / "tern-update.json").read_bytes(), old_update,
                         "cut without --update-json must not rewrite/commit update.json")
        ident = BR.read_config_identity(root / "src" / "config.lua")
        self.assertEqual(ident["version"], new_cut)
        self.assertEqual(ident["seq"], BR.flight_seq(new_cut))
        self.assertFalse(_git(root, "ls-files", "--error-unmatch",
                             "release/%s-lean.zip" % build, check=False).returncode == 0,
                         "built zip must stay ignored, not committed")
        # Without --update-json the old update json no longer matches -> pre-tag refuses.
        pre = _run_tool(root, "--pre-tag", timeout=60)
        self.assertNotEqual(pre.returncode, 0, pre.stdout + pre.stderr)
        self.assertIn("tern-update.json version", pre.stdout)


@unittest.skipUnless(HAVE_BUNDLE, "hardware-decode bundle not present in this checkout")
class TestCutAutoCommitFull(unittest.TestCase):
    def test_cut_auto_commits_update_json_and_both_sidecars_then_pretag(self):
        root = _tmpdir("audit11-autocommit-full")
        self.addCleanup(shutil.rmtree, root, True)
        _init_repo(root)
        _copy_project(root, with_bundle=True)
        _commit_all(root, "baseline")
        self.assertEqual(_git(root, "status", "--porcelain").stdout.strip(), "")

        p = _run_tool(root, "--cut", "--update-json", "--note-zh", "test cut note",
                      "--published", "2026-12-21T03:00:00Z")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(_git(root, "status", "--porcelain", "--untracked-files=all").stdout.strip(), "")
        new_cut = (root / "release" / "cuts.txt").read_text(encoding="utf-8").splitlines()[-1]
        build = "tern-tv-" + new_cut
        changed = set(_git(root, "show", "--name-only", "--format=", "HEAD").stdout.splitlines())
        self.assertEqual(changed, {
            "src/config.lua", "release/cuts.txt", "release/tern-update.json",
            "release/%s-full.zip.sha256" % build, "release/%s-lean.zip.sha256" % build,
        })
        info = json.loads((root / "release" / "tern-update.json").read_text(encoding="utf-8"))
        self.assertEqual(info["build"], build)
        self.assertEqual(info["version"], new_cut)
        self.assertEqual(info["label"], new_cut)
        self.assertEqual(info["seq"], BR.flight_seq(new_cut))
        self.assertEqual(info["notes_zh"], ["test cut note"])
        for v in ("full", "lean"):
            self.assertTrue((root / "release" / ("%s-%s.zip" % (build, v))).is_file())
            self.assertFalse(_git(root, "ls-files", "--error-unmatch",
                                 "release/%s-%s.zip" % (build, v), check=False).returncode == 0)

        pre = _run_tool(root, "--pre-tag", timeout=60)
        self.assertEqual(pre.returncode, 0, pre.stdout + pre.stderr)
        self.assertIn("PRE-TAG OK", pre.stdout)
        # Docs follow-up commit: cut files remain committed and identical.
        (root / "release" / "docs-note.md").write_text("docs only\n", encoding="utf-8")
        _commit_all(root, "docs: release notes")
        pre2 = _run_tool(root, "--pre-tag", timeout=60)
        self.assertEqual(pre2.returncode, 0, pre2.stdout + pre2.stderr)
        _git(root, "tag", "v" + new_cut)
        pre3 = _run_tool(root, "--pre-tag", timeout=60)
        self.assertEqual(pre3.returncode, 0, pre3.stdout + pre3.stderr)
        self.assertIn("tag already at target", pre3.stdout)


class TestAudit11Workflow(unittest.TestCase):
    def test_workflow_keeps_failure_summary_permanently(self):
        wf = (PROJECT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
        self.assertIn("python tests/run_tests.py 2>&1 | tee test.log", wf)
        self.assertIn("set -o pipefail", wf)
        self.assertIn("GITHUB_STEP_SUMMARY", wf)
        self.assertIn("if: failure()", wf)
        self.assertRegex(wf, r"grep -E '\^\(FAIL\|ERROR\):'.*test\.log.*GITHUB_STEP_SUMMARY")
        self.assertRegex(wf, r"grep -E '\^\(Ran \|FAILED\)'.*test\.log.*GITHUB_STEP_SUMMARY")
        self.assertNotRegex(wf, r"(?mi)^\s*run:.*git commit")
        self.assertNotIn("temp:", wf)


if __name__ == "__main__":
    unittest.main()

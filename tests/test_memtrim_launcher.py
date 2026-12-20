# SPDX-License-Identifier: GPL-3.0-or-later
"""P1 memory launcher contract: --vd-lavc-threads=3 only on the stock/lean path.

Static tests always run.  A bash probe (skipped where bash is unusable, e.g.
the Windows host) executes a temp copy of the real launcher with fake mpv
binaries and checks the actual argv for stock, hardware and hw->stock fallback.
"""
from __future__ import annotations

import importlib.util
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

LAUNCHER = PROJECT / "deploy" / "tern-tv.sh"
OPTION = "--vd-lavc-threads=3"


def _load_build_release():
    spec = importlib.util.spec_from_file_location("tern_build_release_memtrim_launcher",
                                                  PROJECT / "tools" / "build_release.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


BR = _load_build_release()

BRANCH_RE = re.compile(
    r'if \[ "\$USE_HW" = 1 \]; then\s*\n(?P<hw>.*?)\n\s*else\s*\n(?P<sw>.*?)\n\s*fi', re.S)


def _sh():
    return LAUNCHER.read_text(encoding="utf-8")


def _branch_block(text):
    hits = [m for m in BRANCH_RE.finditer(text) if "MPV_BIN=" in m.group("hw")]
    if len(hits) != 1:
        raise AssertionError("expected exactly one USE_HW MPV_BIN branch block, got %d" % len(hits))
    return hits[0]


def _tmpdir(prefix):
    root = HERE / ".tmp"
    root.mkdir(exist_ok=True)
    d = root / ("%s-%s" % (prefix, uuid.uuid4().hex[:8]))
    d.mkdir(parents=True, exist_ok=True)
    return d


class TestMemtrimLauncherStatic(unittest.TestCase):
    def test_option_appears_once_and_only_in_software_branch(self):
        sh = _sh()
        self.assertEqual(sh.count(OPTION), 1, "the thread cap must have one canonical assignment")
        m = _branch_block(sh)
        self.assertIn(OPTION, m.group("sw"))
        self.assertNotIn("--vd-lavc-threads", m.group("hw"))
        self.assertNotIn(OPTION, m.group("hw"))

    def test_hardware_branch_keeps_rkmpp_copy_and_empty_thread_array(self):
        hw = _branch_block(_sh()).group("hw")
        self.assertIn('MPV_BIN="$HW_BUNDLE/bin/mpv"', hw)
        self.assertIn('HW_OPT="--hwdec=rkmpp-copy"', hw)
        self.assertRegex(hw, r"(?m)^\s*THREAD_OPT=\(\)\s*$")
        self.assertNotIn("--vd-lavc-threads", hw)

    def test_software_branch_uses_stock_mpv_and_sets_thread_cap(self):
        sw = _branch_block(_sh()).group("sw")
        self.assertIn('MPV_BIN="$MPV_STOCK"', sw)
        self.assertIn('HW_OPT="--hwdec=no"', sw)
        self.assertRegex(sw, r"(?m)^\s*THREAD_OPT=\(--vd-lavc-threads=3\)\s*$")
        self.assertNotIn("rkmpp", sw)

    def test_arrays_are_declared_before_loop_and_recomputed_per_iteration(self):
        sh = _sh()
        start = sh.index("while true; do", sh.index("RESTART_COUNT=0"))
        self.assertLess(sh.index("THREAD_OPT=()"), start,
                        "THREAD_OPT must be initialised before the launch loop")
        exit_idx = sh.index("exit $RC", start)
        loop = sh[start:exit_idx]
        self.assertIn('THREAD_OPT=()', loop)
        self.assertIn('THREAD_OPT=(--vd-lavc-threads=3)', loop)
        self.assertIn("USE_HW=0", loop, "the hw->stock fallback must still flip the branch flag")
        self.assertLess(loop.index('THREAD_OPT=(--vd-lavc-threads=3)'), loop.index("USE_HW=0"))
        # The fallback is inside the loop, so the next iteration runs the branch
        # block again and recomputes THREAD_OPT from the now-zero USE_HW.
        self.assertIn("done", loop)
        # Both branch assignments are present inside the same loop body.
        self.assertGreaterEqual(loop.count("THREAD_OPT="), 2)

    def test_mpv_command_expands_thread_array_before_extra_and_script(self):
        sh = _sh()
        start = sh.index('"$MPV_BIN" --no-config')
        script = '--script="$APP_DIR/src/tv.lua"'
        end = sh.index(script, start) + len(script)
        cmd = sh[start:end]
        self.assertIn('"${THREAD_OPT[@]}"', cmd)
        self.assertIn('"${MPV_EXTRA[@]}"', cmd)
        self.assertNotIn(OPTION, cmd, "the cap must travel via the per-branch array, not a hard-coded arg")
        i_thread = cmd.index('"${THREAD_OPT[@]}"')
        i_extra = cmd.index('"${MPV_EXTRA[@]}"')
        i_script = cmd.index("--script=")
        self.assertLess(i_thread, i_extra, "TERN_MPV_EXTRA must come after THREAD_OPT so it can override")
        self.assertLess(i_extra, i_script)
        # The existing MPV_EXTRA parsing/array pattern stays untouched.
        self.assertIn('MPV_EXTRA=()', sh)
        self.assertIn('read -r -a MPV_EXTRA <<< "$TERN_MPV_EXTRA"', sh)

    def test_payload_ships_updated_launcher_as_run_sh(self):
        self.assertEqual(BR.RUN_ARC, "ports/tern-tv/run.sh")
        variants = ["lean"]
        if (BR.BUNDLE_SRC / "bin" / "mpv").is_file():
            variants.append("full")
        for variant in variants:
            with self.subTest(variant=variant):
                items = BR.payload(variant)
                found = [(p, a) for p, a in items if a == BR.RUN_ARC]
                self.assertEqual(len(found), 1, "%s payload must contain exactly one run.sh" % variant)
                src, arc = found[0]
                self.assertEqual(Path(src).resolve(), LAUNCHER.resolve(),
                                 "run.sh must come from deploy/tern-tv.sh")
                data = BR.payload_bytes(Path(src), arc)
                self.assertEqual(data, LAUNCHER.read_bytes())
                self.assertIn(OPTION.encode("utf-8"), data)
                self.assertIn(b'THREAD_OPT=(--vd-lavc-threads=3)', data)
        # Stub runs the selected slot's run.sh (the launcher) — no second copy.
        stub = (PROJECT / "deploy" / "stub.sh").read_text(encoding="utf-8")
        self.assertIn('bash "$pick/run.sh"', stub)


def _find_bash():
    cands = [shutil.which("bash"), r"C:\Program Files\Git\bin\bash.exe",
             r"C:\Program Files\Git\usr\bin\bash.exe", "/bin/bash", "/usr/bin/bash"]
    seen = set()
    for c in cands:
        if not c or c in seen or not Path(c).exists():
            continue
        seen.add(c)
        try:
            p = subprocess.run([c, "-c", "printf bash-ok"], capture_output=True, text=True, timeout=15)
        except Exception:
            continue
        if p.returncode == 0 and "bash-ok" in p.stdout:
            return c
    return None


BASH = _find_bash()


def _fake_mpv(path, rc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "#!/bin/sh\n"
        "{\n"
        "  echo '---CALL---'\n"
        "  for a in \"$@\"; do printf '%s\\n' \"$a\"; done\n"
        "} >> \"$ARGS_OUT\"\n"
        "exit " + str(int(rc)) + "\n",
        encoding="utf-8", newline="\n")
    path.chmod(0o755)


def _split_calls(text):
    calls = []
    cur = []
    for line in text.splitlines():
        if line == "---CALL---":
            if cur:
                calls.append(cur)
            cur = []
        else:
            cur.append(line)
    if cur:
        calls.append(cur)
    return calls


@unittest.skipUnless(BASH, "bash is not usable here (Windows bash denied); static launcher contract still runs")
class TestMemtrimLauncherBashProbe(unittest.TestCase):
    """Run a temp copy of the real launcher with fake mpv/probe commands."""

    def _probe(self, *, hardware, hw_rc=0, extra=None):
        work = _tmpdir("memtrim-launcher")
        self.addCleanup(shutil.rmtree, work, True)
        gamedir = work / "gamedir"
        gamedir.mkdir(parents=True)
        (work / "uinput").write_text("", encoding="utf-8")
        (work / "bin").mkdir()
        stub_awk = work / "bin" / "awk"
        stub_awk.write_text("#!/bin/sh\ncat >/dev/null\nexit 0\n", encoding="utf-8", newline="\n")
        stub_awk.chmod(0o755)
        _fake_mpv(work / "stock-mpv", 0)
        if hardware:
            (gamedir / "gate3a-mpv").mkdir(parents=True)
            (gamedir / "gate3a-mpv" / "SHA256SUMS").write_text("dummy\n", encoding="utf-8")
            _fake_mpv(gamedir / "gate3a-mpv" / "bin" / "mpv", hw_rc)

        text = LAUNCHER.read_text(encoding="utf-8")
        replacements = {
            'MPV_STOCK="/usr/bin/mpv"': 'MPV_STOCK="$WORK/stock-mpv"',
            'source /etc/profile 2>>"$LOGFILE"': ': 2>>"$LOGFILE"',
            "/dev/uinput": "$WORK/uinput",
            "/tmp/tern-fonts.conf": "$WORK/tern-fonts.conf",
            "/tmp/tern-fontcache": "$WORK/tern-fontcache",
            "/storage/roms/ports/PortMaster/gptokeyb": "$WORK/no-gptokeyb",
            "/roms/ports/PortMaster/gptokeyb": "$WORK/no-gptokeyb",
            "/usr/bin/gptokeyb": "$WORK/no-gptokeyb",
            "killall -9 gptokeyb": ":",
        }
        for a, b in replacements.items():
            self.assertIn(a, text, "launcher probe replacement anchor missing: %s" % a)
            text = text.replace(a, b)
        copy = work / "launcher-probe.sh"
        copy.write_text(text, encoding="utf-8", newline="\n")

        args_out = work / "args.txt"
        env = os.environ.copy()
        for k in ("TERN_HWDEC", "TERN_HWDEC_BUNDLE", "TERN_MPV_EXTRA", "TERN_APP_DIR",
                  "TERN_HOME", "TERN_GAMEDIR", "TERN_PLAYLIST"):
            env.pop(k, None)
        env.update({
            "WORK": work.as_posix(),
            "ARGS_OUT": args_out.as_posix(),
            "TERN_GAMEDIR": gamedir.as_posix(),
            "TERN_HWDEC": "1" if hardware else "0",
            "PATH": (work / "bin").as_posix() + os.pathsep + env.get("PATH", ""),
        })
        if extra:
            env["TERN_MPV_EXTRA"] = extra
        proc = subprocess.run([BASH, str(copy)], cwd=str(work), env=env,
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0,
                         "launcher probe failed rc=%s\nstdout=%s\nstderr=%s\nlog=%s" % (
                             proc.returncode, proc.stdout, proc.stderr,
                             (gamedir / "launcher.log").read_text(encoding="utf-8", errors="replace")
                             if (gamedir / "launcher.log").exists() else ""))
        calls = _split_calls(args_out.read_text(encoding="utf-8"))
        return calls

    def test_stock_path_gets_exactly_one_thread_cap(self):
        calls = self._probe(hardware=False)
        self.assertEqual(len(calls), 1, calls)
        args = calls[0]
        self.assertIn("--hwdec=no", args)
        self.assertEqual(args.count(OPTION), 1, args)
        self.assertNotIn("--hwdec=rkmpp-copy", args)
        self.assertNotIn("", args, "empty array expanded to an empty argv element")

    def test_hardware_path_gets_no_thread_cap(self):
        calls = self._probe(hardware=True)
        self.assertEqual(len(calls), 1, calls)
        args = calls[0]
        self.assertIn("--hwdec=rkmpp-copy", args)
        self.assertNotIn("--vd-lavc-threads", " ".join(args), args)
        self.assertNotIn("", args, "empty THREAD_OPT expanded to an empty argv element")

    def test_mpv_extra_threads_comes_after_array_override(self):
        calls = self._probe(hardware=False, extra="--vd-lavc-threads=7 --fake-extra")
        self.assertEqual(len(calls), 1, calls)
        args = calls[0]
        self.assertEqual(args.count(OPTION), 1, args)
        self.assertIn("--vd-lavc-threads=7", args)
        self.assertLess(args.index(OPTION), args.index("--vd-lavc-threads=7"),
                        "TERN_MPV_EXTRA must follow THREAD_OPT so mpv sees the override last")
        self.assertLess(args.index("--fake-extra"), args.index("--script=") if "--script=" in args else len(args))

    def test_hardware_failure_falls_back_to_stock_with_thread_cap_recomputed(self):
        calls = self._probe(hardware=True, hw_rc=42)
        self.assertEqual(len(calls), 2, calls)
        first, second = calls
        self.assertIn("--hwdec=rkmpp-copy", first)
        self.assertNotIn("--vd-lavc-threads", " ".join(first), first)
        self.assertIn("--hwdec=no", second)
        self.assertEqual(second.count(OPTION), 1, second)
        self.assertNotIn("--hwdec=rkmpp-copy", second)


if __name__ == "__main__":
    unittest.main()

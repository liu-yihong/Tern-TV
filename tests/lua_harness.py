# SPDX-License-Identifier: GPL-3.0-or-later
"""Off-device LuaJIT harness for the Tern TV audit regression tests.

Runs the real tern-tv/src/*.lua code inside lupa's LuaJIT 2.1 runtime (from
<repo>/.tools/lupa), with a deterministic fake of the mpv Lua API defined in
mp_stub.lua.  No mpv, no network, no device paths: every test gets a fresh
temporary HOME / playlist / TV source directory.

Run with (PowerShell):

    $env:PYTHONPATH = "$PWD/.tools/lupa"
    python tern-tv/tests/test_audit.py -v

or simply python tern-tv/tests/test_audit.py -- the harness adds
.tools/lupa to sys.path itself if lupa is not already importable.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import unittest
import uuid
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

def _load_lupa():
    """Import the LuaJIT 2.1 runtime (this lupa build hides its table/function classes)."""
    try:
        import lupa.luajit21 as _mod
    except ImportError:  # convenience when PYTHONPATH is unset
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".tools" / "lupa"))
        import lupa.luajit21 as _mod
    return _mod.LuaRuntime


LuaRuntime = _load_lupa()


def _is_lua_table(value):
    return type(value).__name__ == "_LuaTable"


def _is_lua_function(value):
    return type(value).__name__ == "_LuaFunction"

TESTS_DIR = Path(__file__).resolve().parent
PROJECT_DIR = TESTS_DIR.parent
REPO_ROOT = PROJECT_DIR.parent
# TERN_TEST_SRC lets run_baseline.py point the same suite at the pre-fix snapshots
# in .tools/*.orig.lua; ordinary runs use the live tern-tv/src.
SRC_DIR = Path(os.environ.get("TERN_TEST_SRC") or (PROJECT_DIR / "src")).resolve()
STUB_PATH = TESTS_DIR / "mp_stub.lua"
TV_LUA = SRC_DIR / "tv.lua"

KEEP = object()
TV_PREFIX = "/storage/roms/TV/"
# AUDIT-3 P2: logged by tv.lua when the retro bitmap frame cannot be drawn and
# the app silently falls back to the modern ASS overlay.  A retro test that
# sees this line did not exercise the retro renderer at all.
RETRO_FALLBACK_LOG = "retro bitmap render unavailable"


def retro_fallback_logged(h):
    """True when tv.lua fell back from the retro bitmap renderer to modern."""
    return RETRO_FALLBACK_LOG in h.logs

# Semantic pad names -> raw mpv key names (same mapping as deploy/tern.gptk).
KEYS = {
    "A": "c", "B": "x", "X": "p", "Y": "f", "START": "q", "SELECT": "z",
    "L1": "l", "R1": "r", "L2": "v", "R2": "b",
    "UP": "UP", "DOWN": "DOWN", "LEFT": "LEFT", "RIGHT": "RIGHT",
    "ENTER": "ENTER",
}

DEFAULT_PLAYLIST = """#EXTM3U
#EXTINF:-1 tvg-name="CCTV-1" group-title="央视",CCTV-1
http://example.test/live/cctv1.m3u8
#EXTINF:-1 tvg-name="CCTV-2" group-title="央视",CCTV-2
http://example.test/live/cctv2.m3u8
#EXTINF:-1 tvg-name="CCTV-3" group-title="央视",CCTV-3
http://example.test/live/cctv3.m3u8
#EXTINF:-1 tvg-name="CCTV-4" group-title="央视",CCTV-4
http://example.test/live/cctv4.m3u8
#EXTINF:-1 tvg-name="湖南卫视" group-title="卫视",湖南卫视
http://example.test/live/hunan.m3u8
#EXTINF:-1 tvg-name="浙江卫视" group-title="卫视",浙江卫视
http://example.test/live/zhejiang.m3u8
"""

# One channel with three lines, one with two, one single-line channel.
MULTILINE_PLAYLIST = """#EXTM3U
#EXTINF:-1 tvg-name="Alpha" group-title="测试",Alpha
http://example.test/alpha/1.m3u8
#EXTINF:-1 tvg-name="Alpha" group-title="测试",Alpha
http://example.test/alpha/2.m3u8
#EXTINF:-1 tvg-name="Alpha" group-title="测试",Alpha
http://example.test/alpha/3.m3u8
#EXTINF:-1 tvg-name="Beta" group-title="测试",Beta
http://example.test/beta/1.m3u8
#EXTINF:-1 tvg-name="Beta" group-title="测试",Beta
http://example.test/beta/2.m3u8
#EXTINF:-1 tvg-name="Gamma" group-title="测试",Gamma
http://example.test/gamma/1.m3u8
"""

# Alpha and Beta lines interleaved in the file (audit F17: non-adjacent lines).
INTERLEAVED_PLAYLIST = """#EXTM3U
#EXTINF:-1 tvg-name="Alpha" group-title="测试",Alpha
http://example.test/alpha/1.m3u8
#EXTINF:-1 tvg-name="Beta" group-title="测试",Beta
http://example.test/beta/1.m3u8
#EXTINF:-1 tvg-name="Alpha" group-title="测试",Alpha
http://example.test/alpha/2.m3u8
#EXTINF:-1 tvg-name="Gamma" group-title="测试",Gamma
http://example.test/gamma/1.m3u8
#EXTINF:-1 tvg-name="Beta" group-title="测试",Beta
http://example.test/beta/2.m3u8
"""


def lua_to_py(value, _depth=0):
    """Convert a Lua value (nested tables included) to plain Python."""
    if _depth > 12:
        return "<deep>"
    if _is_lua_table(value):
        items = list(value.items())
        if not items:
            return {}
        keys = [k for k, _ in items]
        if all(isinstance(k, int) for k in keys) and sorted(keys) == list(range(1, len(keys) + 1)):
            return [lua_to_py(value[i], _depth + 1) for i in range(1, len(keys) + 1)]
        return {k: lua_to_py(v, _depth + 1) for k, v in items}
    if _is_lua_function(value):
        return "<LuaFunction>"
    if isinstance(value, tuple):
        return tuple(lua_to_py(v, _depth + 1) for v in value)
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return value


_ASS_TAG_RE = re.compile(r"\{[^}]*\}")


def plain_overlay(screen):
    """Visible overlay text with ASS tags stripped (U.text splits Latin/CJK runs into tags)."""
    out = []
    for raw in str(screen or "").splitlines():
        text = _ASS_TAG_RE.sub("", raw).strip()
        if text.startswith("m "):
            continue
        if text:
            out.append(text)
    return "\n".join(out)


class HarnessError(RuntimeError):
    pass


def test_api(h):
    """AUDIT-5 S3: tv.lua's locals through its harness-only interface.

    When the UI changes, the tests read state, settings, SettingsKit, ModernUI
    and the renderer/helper entry points from the table tv.lua registers in
    src/testapi.lua at boot.  Returns the live Lua table (read/write).
    """
    api = h.eval("require('testapi').get()")
    if api is None:
        raise HarnessError("tv.lua did not register its test interface (src/testapi.lua)")
    return api


class LuaHarness:
    """One fresh LuaJIT state running the real tern-tv/src/tv.lua."""

    def __init__(
        self,
        playlist=DEFAULT_PLAYLIST,
        *,
        root=None,
        settings=None,
        env=None,
        home_files=None,
        recents=None,
        favorites=None,
        goodlines=None,
        resume=None,
        tv_files=None,
        source_name="main.m3u",
        log_text=None,
        preload_script=None,
        allow_real_popen=False,
        strict=True,
        playlist_in_tv=False,
    ):
        self.source_name = source_name
        self.playlist_in_tv = playlist_in_tv
        self.playlist_path = None
        self._closed = False
        self.boot_error = None

        if root is None:
            # Keep scratch dirs inside the workspace: the host's system temp is not
            # always writable for nested fixture directories.
            # (tempfile.mkdtemp's 0700 dirs cannot be extended on this host's
            # Windows sandbox, so create a plain unique directory instead.)
            tmp_root = TESTS_DIR / ".tmp"
            tmp_root.mkdir(exist_ok=True)
            self.root = tmp_root / ("run-" + uuid.uuid4().hex[:12])
            self.root.mkdir(parents=True, exist_ok=True)
            self._owns_root = True
            fresh = True
        else:
            self.root = Path(root)
            self._owns_root = False
            fresh = False
            self.root.mkdir(parents=True, exist_ok=True)

        self.home = self.root / "home"
        self.tv_dir = self.root / "storage_tv"
        self.home.mkdir(parents=True, exist_ok=True)
        self.tv_dir.mkdir(parents=True, exist_ok=True)
        # AUDIT-3 P2: the retro bitmap frame is written under the test root (see
        # TERN_FRAME_PATH below) instead of the device's hard-coded /tmp path.
        self.frame_path = self.root / "tern_frame.raw"

        # ---- playlist fixture ----
        if playlist_in_tv:
            # Put the initial playlist inside TERN_TV_DIR so the source picker
            # lists it together with the other sources (like the device).
            self.playlist_path = self.tv_dir / source_name
        else:
            self.playlist_path = self.root / "playlists" / source_name
        if playlist is not KEEP:
            if playlist is None:
                if self.playlist_path.exists():
                    self.playlist_path.unlink()
            else:
                self.playlist_path.parent.mkdir(parents=True, exist_ok=True)
                data = playlist if isinstance(playlist, bytes) else playlist.encode("utf-8")
                self.playlist_path.write_bytes(data)

        # ---- settings fixture ----
        settings_path = self.home / "settings.txt"
        if settings is not None:
            if not isinstance(settings, str):
                settings = self._settings_text(settings)
            settings_path.write_text(settings, encoding="utf-8")
        elif fresh and not settings_path.exists():
            settings_path.write_text(self._settings_text({"theme": "modern", "splash": "0"}), encoding="utf-8")

        # ---- pre-existing state files ----
        if recents is not None:
            self.write_home("recents.txt", "\n".join(recents) + ("\n" if recents else ""))
        if favorites is not None:
            self.write_home("favorites.txt", "\n".join(favorites) + ("\n" if favorites else ""))
        if goodlines is not None:
            self.write_home("goodlines.txt", "".join(f"{k}\t{v}\n" for k, v in goodlines.items()))
        if resume is not None:
            self.write_home("resume.txt", resume)
        if log_text is not None:
            self.write_home("tern.log", log_text, binary=isinstance(log_text, bytes))
        if home_files:
            for name, content in home_files.items():
                self.write_home(name, content)
        if tv_files is not None:
            if isinstance(tv_files, dict):
                for name, content in tv_files.items():
                    self.write_tv_file(name, content, refresh=False)
            else:
                for name in tv_files:
                    self.write_tv_file(name, "#EXTM3U\n", refresh=False)

        # ---- environment ----
        base_env = {
            "TERN_HOME": str(self.home).replace("\\", "/"),
            "TERN_PLAYLIST": str(self.playlist_path).replace("\\", "/"),
            "TERN_TV_DIR": str(self.tv_dir).replace("\\", "/"),
            "TERN_SPLASH_MS": "0",
            # AUDIT-3 P2: tv.lua writes the retro bitmap frame here instead of
            # the fixed /tmp/tern_frame.raw (which does not exist on Windows).
            "TERN_FRAME_PATH": str(self.frame_path).replace("\\", "/"),
            # The 15 s auto update check is opt-in in tests; timing tests pass
            # env={"TERN_SELFUPDATE_AUTOCHECK": "1"} explicitly.
            "TERN_SELFUPDATE_AUTOCHECK": "0",
            # AUDIT-11 follow-up: old tests stay on the deterministic legacy mpv
            # volume path even on a Linux host with amixer; env overrides it.
            "TERN_VOLUME_BACKEND": "mpv",
        }
        if env:
            for k, v in env.items():
                base_env[k] = "" if v is None else str(v)
        self.env = base_env

        # ---- Lua runtime + mpv stub ----
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals()["__py_stat"] = self._py_stat  # informational only (Lua sees a userdata)
        self.lua.globals()["__py_mtime"] = self._py_mtime
        def _py_parse_json(text):
            try:
                return self._to_lua(json.loads(str(text)))
            except Exception as exc:
                raise ValueError("invalid JSON: %s" % exc)
        self.lua.globals()["__py_parse_json"] = _py_parse_json
        def _py_listdir(path):
            # Test-only emulation for the updater's Linux `ls -1 <SU_DIR>` cleanup.
            try:
                return "\n".join(sorted(os.listdir(str(path))))
            except OSError:
                return ""
        self.lua.globals()["__py_listdir"] = _py_listdir
        cfg = {
            "root": str(self.root).replace("\\", "/"),
            "home": str(self.home).replace("\\", "/"),
            "playlist": str(self.playlist_path).replace("\\", "/"),
            "src_dir": str(SRC_DIR).replace("\\", "/"),
            "tv_dir": str(self.tv_dir).replace("\\", "/"),
            "env": dict(base_env),
        }
        self.lua.globals()["__HARNESS_CONFIG"] = self._to_lua(cfg)
        stub_src = STUB_PATH.read_text(encoding="utf-8")
        self.H = self.lua.execute("return (function()\n" + stub_src + "\nend)()")
        if allow_real_popen:
            self.H.allow_real_popen = True
        # Make src/ importable before tv.lua prepends (nonexistent) $HOME/src.
        self.lua.execute("package.path = " + self._lua_quote(str(SRC_DIR).replace("\\", "/") + "/?.lua;") + " .. package.path")
        if preload_script:
            if callable(preload_script):
                preload_script(self.lua, self)
            else:
                self.lua.execute(preload_script)
        self.refresh_sources()

        tv_src = TV_LUA.read_text(encoding="utf-8")
        try:
            self.lua.execute(tv_src)
        except Exception as exc:  # lupa LuaError; keep a handle for diagnostics
            self.boot_error = exc
            if strict:
                raise

    # ------------------------------------------------------------------ setup
    @staticmethod
    def _settings_text(settings):
        lines = []
        for k, v in settings.items():
            if isinstance(v, bool):
                v = "1" if v else "0"
            lines.append(f"{k}={v}")
        return "\n".join(lines) + "\n"

    def _to_lua(self, value):
        if isinstance(value, dict):
            return self.lua.table_from({k: self._to_lua(v) for k, v in value.items()})
        if isinstance(value, (list, tuple)):
            return self.lua.table_from([self._to_lua(v) for v in value])
        return value

    @staticmethod
    def _lua_quote(s):
        return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'

    def _py_stat(self, path):
        p = str(path)
        if p.startswith(TV_PREFIX):
            p = str(self.tv_dir / p[len(TV_PREFIX):])
        try:
            st = os.stat(p)
        except OSError:
            return None
        return {"mtime": int(st.st_mtime), "size": int(st.st_size), "is_file": True}

    def _py_mtime(self, path):
        p = str(path)
        if p.startswith(TV_PREFIX):
            p = str(self.tv_dir / p[len(TV_PREFIX):])
        try:
            return int(os.stat(p).st_mtime)
        except OSError:
            return None

    # -------------------------------------------------------------- lifecycle
    def cleanup(self):
        if self._closed:
            return
        self._closed = True
        try:
            self.lua.close()
        except Exception:
            pass
        if self._owns_root:
            shutil.rmtree(self.root, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.cleanup()
        return False

    def restart(self, playlist=KEEP, **kwargs):
        """Boot a second Lua state over the same temp root (simulates app restart)."""
        kwargs.setdefault("source_name", self.source_name)
        kwargs.setdefault("playlist_in_tv", self.playlist_in_tv)
        new = LuaHarness(playlist=playlist, root=self.root, **kwargs)
        new._owns_root = self._owns_root
        self._owns_root = False
        self.cleanup()
        return new

    # ------------------------------------------------------------ file helpers
    def write_home(self, name, content, binary=False):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if binary or isinstance(content, bytes):
            path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        else:
            path.write_text(content, encoding="utf-8")
        return path

    def read_home(self, name, default=None, binary=False):
        path = self.home / name
        if not path.exists():
            return default
        if binary:
            return path.read_bytes()
        return path.read_text(encoding="utf-8", errors="replace")

    def home_exists(self, name):
        return (self.home / name).exists()

    def write_tv_file(self, name, content, refresh=True):
        path = self.tv_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        if refresh:
            self.refresh_sources()
        return path

    def refresh_sources(self):
        """Tell the io.popen('ls /storage/roms/TV/*.m3u') stub what exists."""
        names = []
        if self.tv_dir.exists():
            for p in sorted(self.tv_dir.iterdir()):
                if p.is_file() and p.suffix.lower() in (".m3u", ".m3u8", ".txt"):
                    names.append(p.name)
        self.H.tv_names = self._to_lua(names)
        return names

    def write_playlist(self, content):
        data = content if isinstance(content, bytes) else content.encode("utf-8")
        self.playlist_path.write_bytes(data)
        return self.playlist_path

    def playlist_mtime(self):
        return os.stat(self.playlist_path).st_mtime

    def set_playlist(self, content, *, mtime=None, size=None):
        """Replace the playlist; optionally force mtime/size to probe cache invalidation."""
        self.write_playlist(content)
        if mtime is not None:
            os.utime(self.playlist_path, (mtime, mtime))
        if size is not None:
            with open(self.playlist_path, "r+b") as f:
                f.truncate(size)
        return self.playlist_path

    def set_env(self, key, value):
        self.env[key] = "" if value is None else str(value)
        self.H.env[key] = self.env[key]

    def set_tv_names(self, names):
        """Override what the stubbed ls('/storage/roms/TV/*.m3u') reports."""
        self.H.tv_names = self._to_lua(list(names))

    def eval_safe(self, expr):
        """Evaluate a Lua expression and return it with invalid UTF-8 replaced."""
        # NB: item access avoids Python's private-name mangling in class methods.
        self.lua.execute("_h_eval_tmp = __H.safe_text(tostring(" + expr + "))")
        value = self.lua.globals()["_h_eval_tmp"]
        return str(value)

    # -------------------------------------------------------------- Lua calls
    def eval(self, code):
        return self.lua.execute("return (" + code + ")")

    def execute(self, code):
        return self.lua.execute(code)

    @property
    def now(self):
        return float(self.H.now)

    # ------------------------------------------------------------------ input
    @staticmethod
    def raw_key(key):
        return KEYS.get(key, key)

    def press(self, key, count=1):
        raw = self.raw_key(key)
        for _ in range(count):
            res = self.H.press(raw)
            ok = res[0] if isinstance(res, tuple) else res
            if not ok:
                detail = res[1] if isinstance(res, tuple) and len(res) > 1 else ""
                raise HarnessError(f"key {key!r} (raw {raw!r}) has no mpv binding: {detail}")
        return True

    def press_many(self, *keys):
        for key in keys:
            if isinstance(key, tuple):
                self.press(key[0], key[1])
            else:
                self.press(key)
        return True

    # ---- complex key binding helpers (generic; retained for tests/tools) -------
    # AUDIT-10 X1 now uses a simple press-only q binding + double-tap timer, so
    # the X1 tests use h.press(); these helpers remain for complex-binding probes.
    def _key_res(self, res, key):
        ok = res[0] if isinstance(res, tuple) else res
        if not ok:
            detail = res[1] if isinstance(res, tuple) and len(res) > 1 else ""
            raise HarnessError("key %r has no mpv binding: %s" % (key, detail))
        return True

    def key_down(self, key):
        return self._key_res(self.H.key_down(self.raw_key(key)), key)

    def key_up(self, key):
        return self._key_res(self.H.key_up(self.raw_key(key)), key)

    def key_event(self, key, event, **extra):
        raw = self.raw_key(key)
        ev = self.H.key_event(raw, event, self._to_lua(extra) if extra else None)
        return self._key_res(ev, key)

    def cancel(self, key):
        """Cancel a held complex binding like mpv does (up + canceled=true)."""
        return bool(self.H.cancel_key(self.raw_key(key)))

    def hold(self, key, seconds=1.0, repeat=False):
        """Hold a key for that many seconds of harness time, then release it.

        The current X1 double-tap tests do not use this (they call h.press twice
        or press + advance(0.4)); this generic helper sends down, advances timers,
        optionally sends one repeat at 0.4 s, then sends up for complex probes.
        """
        raw = self.raw_key(key)
        self._key_res(self.H.key_down(raw), key)
        try:
            total = float(seconds)
            if repeat and total > 0.4:
                self.advance(0.4)
                self._key_res(self.H.key_event(raw, "repeat"), key)
                self.advance(total - 0.4)
            else:
                self.advance(total)
        finally:
            self._key_res(self.H.key_up(raw), key)
        return True

    def advance(self, seconds):
        return int(self.H.advance(float(seconds)))

    def tick(self, seconds=0.1):
        return self.advance(seconds)

    # ------------------------------------------------------------------ events
    def entry_id(self):
        return int(self.H.current_entry_id or 0)

    def emit(self, event, props=None):
        return int(self.H.emit(event, self._to_lua(props or {})))

    def emit_start_file(self, entry_id=None):
        eid = int(entry_id if entry_id is not None else self.entry_id())
        self.emit("start-file", {"playlist_entry_id": eid})
        return eid

    def emit_file_loaded(self, entry_id=None, include_id=True):
        """Emit file-loaded.  Real mpv sends no playlist_entry_id on this event;
        pass include_id=False (or use emit('file-loaded', {})) for the real shape."""
        if not include_id:
            self.emit("file-loaded", {})
            return None
        eid = int(entry_id if entry_id is not None else self.entry_id())
        self.emit("file-loaded", {"playlist_entry_id": eid})
        return eid

    def emit_playback_restart(self, entry_id=None, include_id=True):
        """Emit playback-restart.  Real mpv sends no playlist_entry_id here either;
        pass include_id=False (or use emit('playback-restart', {})) for the real shape."""
        if not include_id:
            self.emit("playback-restart", {})
            return None
        eid = int(entry_id if entry_id is not None else self.entry_id())
        self.emit("playback-restart", {"playlist_entry_id": eid})
        return eid

    def emit_end_file(self, reason="eof", entry_id=None, error=None):
        props = {"reason": str(reason), "error": "" if error is None else str(error)}
        if entry_id is not None:
            props["playlist_entry_id"] = int(entry_id)
        elif self.entry_id():
            props["playlist_entry_id"] = self.entry_id()
        self.emit("end-file", props)
        return props

    def finish_load(self, entry_id=None):
        """Emit the normal start-file -> file-loaded -> playback-restart sequence."""
        eid = self.emit_start_file(entry_id)
        self.emit_file_loaded(eid)
        self.emit_playback_restart(eid)
        return eid

    # ------------------------------------------------------------------ output
    @property
    def screen(self):
        """Visible main ASS overlay data (empty string when the overlay is hidden)."""
        return str(self.H.screen())

    @property
    def volume_screen(self):
        return str(self.H.volume_screen())

    @property
    def screen_visible(self):
        return bool(self.H.screen_visible())

    def overlays(self):
        return lua_to_py(self.H.overlay_snapshot())

    @property
    def logs(self):
        return self.read_home("tern.log", "")

    def log_lines(self):
        return [ln for ln in self.logs.splitlines() if ln]

    def log_has(self, needle):
        return needle in self.logs

    @property
    def commands(self):
        return lua_to_py(self.H.commands)

    def command_names(self, name):
        return [c for c in self.commands if c.get("name") == name]

    def loads(self):
        out = []
        for c in self.commands:
            if c.get("name") == "loadfile":
                args = c.get("args") or []
                out.append(args[1] if len(args) > 1 else None)
        return out

    @property
    def last_load(self):
        loads = self.loads()
        return loads[-1] if loads else None

    @property
    def stop_count(self):
        return sum(1 for c in self.commands if c.get("name") == "stop")

    @property
    def exits(self):
        return int(self.H.exit_requests or 0)

    @property
    def quit_code(self):
        return int(self.H.quit_code or 0)

    @property
    def opens(self):
        return lua_to_py(self.H.opens)

    @property
    def renames(self):
        return lua_to_py(self.H.renames)

    @property
    def executes(self):
        return [e["cmd"] for e in lua_to_py(self.H.executes)]

    @property
    def popens(self):
        return [p["cmd"] for p in lua_to_py(self.H.popens)]

    @property
    def async_calls(self):
        raw = lua_to_py(getattr(self.H, "async"))
        if isinstance(raw, dict):
            raw = []
        return raw

    def complete_async(self, index=-1, success=True, result=None, error=None):
        calls = self.async_calls
        if not calls:
            raise HarnessError("no mp.command_native_async call to complete")
        call = calls[index]
        ok = self.H.complete_async(int(call["id"]), bool(success), self._to_lua(result), error)
        return bool(ok)

    def complete_subprocess(self, index=-1, status=0, stdout="", stderr="", error_string="", killed_by_us=False):
        return self.complete_async(index, success=True, result={
            "status": int(status), "stdout": stdout, "stderr": stderr,
            "error_string": error_string, "killed_by_us": bool(killed_by_us),
        })

    # --------------------------------------------------------------- properties
    def set_prop(self, name, value):
        """Set an mpv property and notify observers (like mpv property-change)."""
        self.H.set_property(name, value)
        return value

    def get_prop(self, name):
        return lua_to_py(self.H.get_property(name))

    # ---------------------------------------------- file-write audit helpers
    def file_writes(self, filename=None):
        """io.open(path, mode) calls with a write-ish mode, optionally filtered by basename."""
        out = []
        for rec in self.opens:
            mode = str(rec.get("mode", ""))
            if not any(ch in mode for ch in "wa+"):
                continue
            path = str(rec.get("path", ""))
            if filename is None or path.replace("\\", "/").rsplit("/", 1)[-1] == filename:
                out.append((path, mode))
        return out

    def direct_writes(self, filename):
        """Writes made directly to the final state file (not through a *.tmp file)."""
        return [w for w in self.file_writes(filename) if not w[0].endswith(".tmp")]

    def renames_to(self, filename):
        out = []
        for rec in self.renames:
            dst = str(rec.get("dst", "")).replace("\\", "/")
            if dst.rsplit("/", 1)[-1] == filename:
                out.append((str(rec.get("src", "")), dst))
        return out

    def reset_io_log(self):
        for attr in ("opens", "renames", "removes", "executes", "popens", "commands"):
            self.H[attr] = self._to_lua([])


class HarnessTestCase(unittest.TestCase):
    """unittest base that boots harnesses and cleans their temp dirs up."""

    maxDiff = None

    def boot(self, playlist=DEFAULT_PLAYLIST, **kwargs):
        # AUDIT-3 P2: every boot is checked for a silent retro->modern fallback.
        # A test that deliberately breaks the frame path passes
        # expect_retro_fallback=True to assert the fallback log instead.
        expect_fallback = bool(kwargs.pop("expect_retro_fallback", False))
        h = LuaHarness(playlist, **kwargs)
        self.addCleanup(h.cleanup)
        if expect_fallback:
            self.addCleanup(self.assertRetroFallbackLogged, h)
        else:
            self.addCleanup(self.assertNoRetroFallback, h)
        return h

    # -- AUDIT-3 P2: retro bitmap fallback guards --------------------------
    def assertNoRetroFallback(self, h, msg=None):
        self.assertNotIn(
            RETRO_FALLBACK_LOG, h.logs,
            "tv.lua fell back from the retro bitmap renderer to the modern overlay "
            "(TERN_FRAME_PATH=%r); a retro screen was not actually drawn. "
            "log tail: %r %s" % (h.env.get("TERN_FRAME_PATH"), h.log_lines()[-8:], msg or ""),
        )

    def assertRetroFallbackLogged(self, h, msg=None):
        self.assertIn(
            RETRO_FALLBACK_LOG, h.logs,
            "expected the retro bitmap fallback log when the frame path is unusable %s" % (msg or ""),
        )

    # -- shared convenience predicates -------------------------------------
    def assertOnList(self, h, msg=None):
        """The modern channel list: title=source name and the SELECT 全部分组 hint."""
        screen = h.screen
        self.assertTrue(h.screen_visible, f"expected list overlay to be visible; screen={screen!r} {msg or ''}")
        text = plain_overlay(screen)
        self.assertNotIn("正在连接", text, msg)
        self.assertNotIn("网络较慢，正在缓冲", text, msg)
        self.assertNotIn("暂时无法播放", text, msg)
        self.assertTrue(("全部分组" in text) or ("按 A 播放" in text),
                        f"expected channel list overlay, got: {text[:200]!r} {msg or ''}")

    def assertNotOnList(self, h, msg=None):
        text = plain_overlay(h.screen)
        self.assertNotIn("全部分组", text, f"channel list footer should not be visible {msg or ''}")
        self.assertNotIn("按 A 播放", text, msg)

    def assertPlaying(self, h, msg=None):
        self.assertNotOnList(h, msg)

    def assertPlayMessage(self, h, *needles, msg=None):
        screen = h.screen
        text = plain_overlay(screen)
        self.assertTrue(h.screen_visible, f"expected a visible playback toast; screen empty {msg or ''}")
        for needle in needles:
            self.assertIn(needle, text, f"expected playback feedback {needle!r} in overlay {msg or ''}")
        # It must not have replaced the player with the channel list.
        self.assertNotIn("全部分组", text, f"playback feedback must not replace playback with the channel list {msg or ''}")
        self.assertNotIn("按 A 播放", text, msg)

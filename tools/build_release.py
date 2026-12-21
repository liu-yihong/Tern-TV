#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the portable Tern TV beta zips (full and lean) from src/assets/deploy.

AUDIT-5 F2 + L1 (gptokeyb option A):
  * `--variant full|lean|both` (default both) builds tern-tv-<build>-full.zip and
    tern-tv-<build>-lean.zip, each with its own .zip.sha256 sidecar. Lean leaves
    out every ports/tern-tv/gate3a-mpv/... entry and the bundle-only licence
    texts (MPP-*, libdrm-*, libdisplay-info-*), and does not need the bundle to
    be present at build time. manifest.json records build = requested id and
    "variant": "full"|"lean". --verify infers the variant from the manifest
    (with the -full/-lean filename suffix as a fallback/cross-check).
  * gptokeyb is not shipped in either variant: the launcher prefers
    PortMaster's copy, then a user-supplied $GAMEDIR/bin copy, then the
    firmware binary (with a warning). GPL-2.0.txt still ships in both zips.
  * Build id is dynamic: positional BUILD_ID, --build-id, or env TERN_BUILD_ID,
    else a UTC timestamp tern-tv-beta-YYYYMMDD-HHMMSS. An explicitly requested
    id is never allowed to overwrite an existing zip or sidecar (for any
    requested variant); automatic ids get a -2, -3, ... suffix. Zips are opened
    with exclusive create ('xb'), so a repeated or concurrent build cannot
    clobber a published artifact.
  * gate3a-mpv/samples, gate3a-mpv/run_mpv_probe.sh and any other test-video /
    probe / smoke / test-video script are excluded from the payload; the
    bundle's SHA256SUMS is filtered to match the shipped files.
  * fallback.conf, THIRD_PARTY.md (root and app dir), GPL-2.0.txt, the fonts
    and their licence texts, and (when present in the repo) LICENSE and
    SOURCE.txt are shipped. manifest.json and manifest.sha256 cover every
    payload file.
  * AUDIT-7 U4 payload rule: docs/ is NEVER shipped. README.md is shipped only
    while it is the short front page (<= README_MAX_BYTES); an oversized README
    is omitted from the payload with a build note. INSTALL.txt stays at the zip
    root but must be <= INSTALL_MAX_LINES (60) lines. --verify rejects any docs/
    entry and any shipped README/INSTALL over either cap (so a build whose
    INSTALL.txt is over 60 lines fails its own verify).

Usage:
  python tools/build_release.py [BUILD_ID] [--build-id ID] [--out-dir DIR]
                                [--variant full|lean|both] [--dry-run]
  python tools/build_release.py --verify release/tern-tv-beta-YYYYMMDD-HHMMSS-full.zip
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "release"
DEFAULT_PREFIX = "tern-tv-beta"
BUILD_ID_ENV = "TERN_BUILD_ID"
BUILD_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
BUILD_ID_MAX = 120

VARIANTS = ("full", "lean")
VARIANT_CHOICES = ("full", "lean", "both")
DEFAULT_VARIANT = "both"

BUNDLE_SRC = ROOT / "github-build" / "artifact-gate3a" / "gate3a-mpv"
BUNDLE_ARC = "ports/tern-tv/gate3a-mpv"
# AUDIT-7 U4: internal docs/ never ship; only a short README front page ships,
# and INSTALL.txt stays at the zip root capped at 60 user-facing lines.
README_ARC = "README.md"
INSTALL_ARC = "INSTALL.txt"
README_MAX_BYTES = 16384
INSTALL_MAX_LINES = 60
DOCS_PREFIX = "docs/"
# Licence texts that only cover components inside the gate3a-mpv bundle: lean
# omits them, while font / pypinyin / GPL-2.0 / Tern TV licence texts stay.
BUNDLE_ONLY_LICENSE_PREFIXES = ("MPP-", "libdrm-", "libdisplay-info-")
# AUDIT-5 L: assets/SOURCE.txt -> ports/tern-tv/SOURCE.txt, with its six
# placeholders filled per artifact at build time (see render_source_text).
SOURCE_ARC = "ports/tern-tv/SOURCE.txt"
# T5: full-variant SOURCE text for a same-build app-only update.  It ships in
# both zips so a full-edition lean update can install the new full Build line.
SOURCE_FULL_ARC = "ports/tern-tv/SOURCE-full.txt"
SOURCE_GPL_FULL = ("mpv, FFmpeg, libplacebo, libdrm, libdisplay-info, LuaJIT and "
                   "the Ubuntu runtime libraries in gate3a-mpv/lib (see THIRD_PARTY.md)")
SOURCE_GPL_LEAN = "none — the lean zip ships no third-party GPL/LGPL binaries"
SOURCE_DEFAULT_URL = "（本版本尚未随附源码包）"
SOURCE_DEFAULT_SHA256 = "（尚未提供）"
SOURCE_DEFAULT_CONTACT = "Tern TV 维护者（见仓库提交记录）"
# uiux18 in-app update: synthetic VERSION + split launcher payload arcs.
VERSION_ARC = "ports/tern-tv/VERSION"
RUN_ARC = "ports/tern-tv/run.sh"
SELFUPDATE_ARC = "ports/tern-tv/selfupdate.sh"
STUB_ARC = "ports_scripts/tern-tv.sh"
CONFIG_PATH = ROOT / "src" / "config.lua"
CUTS_PATH = ROOT / "release" / "cuts.txt"
# VERSIONING.md §7: flight numbers are YY.MM.DD plus an optional lower-case
# b..z flight letter; bare means the first flight of the day.
VERSION_RE = re.compile(r"^(\d{2})\.(\d{2})\.(\d{2})([b-z]?)$")
FLIGHT_BUILD_PREFIX = "tern-tv"
COMMIT_ENV = "TERN_COMMIT"
UPDATE_JSON_NAME = "tern-update.json"
UPDATE_SCHEMA = 1
UPDATE_URL_BASE = "https://github.com/liu-yihong/Tern-TV/releases/download"
# min_seq = the first build that can self-update in place (uiux18).  It stays
# fixed while APP_SEQ grows; override with TERN_MIN_SEQ / --min-seq.
UPDATE_MIN_SEQ = 18
TEST_VIDEO_SUFFIXES = {
    ".h264", ".h265", ".hevc", ".264", ".265", ".mp4", ".mkv", ".ts",
    ".m2ts", ".flv", ".avi", ".mov", ".webm", ".mpg", ".mpeg", ".m4v", ".wmv",
}
SCRIPT_SUFFIXES = {".sh", ".py", ".bat", ".cmd", ".ps1"}
PROBE_SCRIPT_RE = re.compile(r"(probe|smoke|sample|test[-_]?video)", re.IGNORECASE)

# Files that must be present in a release zip (checked by --verify).
# AUDIT-5 L1 option A: bin/gptokeyb is NOT shipped in either variant.
_BASE_REQUIRED_ARCS = (
    "ports_scripts/tern-tv.sh",
    "ports_scripts/images/tern-tv.png",
    "ports/tern-tv/fallback.conf",
    "ports/tern-tv/THIRD_PARTY.md",
    "THIRD_PARTY.md",
    "ports/tern-tv/licenses/GPL-2.0.txt",
    "ports/tern-tv/LICENSE",
    "ports/tern-tv/SOURCE.txt",
    "ports/tern-tv/update_sources.sh",
    "ports/tern-tv/tern.gptk",
    "INSTALL.txt",
)
_FULL_REQUIRED_ARCS = (
    BUNDLE_ARC + "/bin/mpv",
    BUNDLE_ARC + "/BUILD_INFO.txt",
    BUNDLE_ARC + "/licenses/runtime/LIBRARIES.tsv",
)
_BASE_EXEC_ARCS = (
    "ports_scripts/tern-tv.sh",
    "ports/tern-tv/update_sources.sh",
)
_FULL_EXEC_ARCS = (
    BUNDLE_ARC + "/bin/mpv",
    BUNDLE_ARC + "/bin/ffmpeg",
    BUNDLE_ARC + "/bin/ffprobe",
)
# uiux18 in-app update payload (split launcher + per-build VERSION).
_UPDATE_REQUIRED_ARCS = (VERSION_ARC, RUN_ARC, SELFUPDATE_ARC)
_UPDATE_EXEC_ARCS = (RUN_ARC, SELFUPDATE_ARC)
# Per-variant lists (AUDIT-5 F2): full also needs the hardware-decode bundle.
REQUIRED_ARCS = {
    "full": _BASE_REQUIRED_ARCS + _UPDATE_REQUIRED_ARCS + _FULL_REQUIRED_ARCS + (SOURCE_FULL_ARC,),
    "lean": _BASE_REQUIRED_ARCS + _UPDATE_REQUIRED_ARCS + (SOURCE_FULL_ARC,),
}
EXEC_ARCS = {
    "full": _BASE_EXEC_ARCS + _UPDATE_EXEC_ARCS + _FULL_EXEC_ARCS,
    "lean": _BASE_EXEC_ARCS + _UPDATE_EXEC_ARCS,
}
# Pre-uiux18 zips have no VERSION/run.sh/selfupdate.sh; verify_release accepts
# that legacy layout so released old zips can still be checked.
LEGACY_REQUIRED_ARCS = {
    "full": _BASE_REQUIRED_ARCS + _FULL_REQUIRED_ARCS,
    "lean": _BASE_REQUIRED_ARCS,
}
LEGACY_EXEC_ARCS = {
    "full": _BASE_EXEC_ARCS + _FULL_EXEC_ARCS,
    "lean": _BASE_EXEC_ARCS,
}
_AUTO_CONFIG = object()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def arc_exclusion_reason(arc: str) -> str | None:
    """Return why a zip path must not ship (F22), or None if it is allowed."""
    parts = arc.split("/")
    if "samples" in parts:
        return "samples directory"
    if "__pycache__" in parts:
        return "bytecode cache"
    name = parts[-1]
    if name == "run_mpv_probe.sh":
        return "probe script"
    if name.startswith("."):
        return "hidden file"
    suffix = Path(name).suffix.lower()
    if suffix in TEST_VIDEO_SUFFIXES:
        return "test video"
    if suffix in SCRIPT_SUFFIXES and PROBE_SCRIPT_RE.search(name):
        return "probe/smoke/test script"
    return None


def bundle_excluded(rel_posix: str) -> bool:
    """True when a path relative to gate3a-mpv must be left out of the zip."""
    return arc_exclusion_reason(BUNDLE_ARC + "/" + rel_posix) is not None


def excluded_bundle_paths() -> list[str]:
    if not BUNDLE_SRC.is_dir():
        return []
    out = []
    for p in sorted(BUNDLE_SRC.rglob("*")):
        if p.is_file():
            rel = p.relative_to(BUNDLE_SRC).as_posix()
            if bundle_excluded(rel):
                out.append(BUNDLE_ARC + "/" + rel)
    return out


def normalize_variant(variant: str) -> str:
    v = str(variant or "").strip().lower()
    if v not in VARIANT_CHOICES:
        raise SystemExit("invalid variant %r: choose full, lean or both" % (variant,))
    return v


def variants_for(variant: str) -> tuple[str, ...]:
    v = normalize_variant(variant)
    return VARIANTS if v == "both" else (v,)


def is_bundle_only_license(name: str) -> bool:
    return name.startswith(BUNDLE_ONLY_LICENSE_PREFIXES)


def readme_ship_decision():
    """AUDIT-7 U4: return (ship, reason) for the repo README.md.

    Only a short README is shipped. An oversized README is omitted from the
    payload (not a build failure: the public repo keeps the full file) and the
    build prints why; --verify rejects a zip that still carries a too-large one.
    """
    p = ROOT / "README.md"
    if not p.is_file():
        return False, "README.md missing — omitted"
    size = p.stat().st_size
    if size > README_MAX_BYTES:
        return False, "README.md %d bytes > %d — omitted (short README only)" % (size, README_MAX_BYTES)
    return True, "README.md %d bytes <= %d — shipped" % (size, README_MAX_BYTES)


def payload(variant: str = "full"):
    """Return [(source_path, arcname), ...] for every file in one release variant.

    Lean (AUDIT-5 F2) leaves out every gate3a-mpv path and the bundle-only
    licence texts, and does not require the bundle to exist on disk.
    """
    variant = normalize_variant(variant)
    if variant == "both":
        raise SystemExit("payload() builds one variant at a time: pass full or lean")
    items = []
    for p in sorted((ROOT / "src").glob("*.lua")):
        items.append((p, "ports/tern-tv/src/" + p.name))
    for p in sorted((ROOT / "assets" / "fonts").glob("*")):
        if p.is_file():
            items.append((p, "ports/tern-tv/fonts/" + p.name))
    gpl2_in_assets = False
    for p in sorted((ROOT / "assets" / "licenses").glob("*")):
        if not p.is_file():
            continue
        if variant == "lean" and is_bundle_only_license(p.name):
            continue
        if p.name == "GPL-2.0.txt":
            gpl2_in_assets = True
        items.append((p, "ports/tern-tv/licenses/" + p.name))
    if not gpl2_in_assets:
        # Legacy fallback until assets/licenses/GPL-2.0.txt is present. The
        # GPLv2 text shipped today is copied out of the hardware bundle; a lean
        # build normally gets it from assets/licenses instead.
        gpl2_bundle = BUNDLE_SRC / "licenses" / "COPYING.GPLv2"
        if gpl2_bundle.is_file():
            items.append((gpl2_bundle, "ports/tern-tv/licenses/GPL-2.0.txt"))
    # AUDIT-5 L licence texts (owned by the licence task; lead adds enforcement
    # later). Shipped in both variants when the repo files are present.
    license_src = ROOT / "LICENSE"
    if license_src.is_file():
        items.append((license_src, "ports/tern-tv/LICENSE"))
    source_src = ROOT / "assets" / "SOURCE.txt"
    if not source_src.is_file():
        source_src = ROOT / "SOURCE.txt"
    if source_src.is_file():
        items.append((source_src, "ports/tern-tv/SOURCE.txt"))
        items.append((source_src, SOURCE_FULL_ARC))
    # uiux18: VERSION is synthetic (built in fill_variant_blobs); use config.lua
    # only as a real source path for ZipInfo metadata.  The data is replaced by
    # render_version_text() before anything is written.
    items.append((CONFIG_PATH, VERSION_ARC))
    # AUDIT-5 L1 option A: gptokeyb is not shipped in either variant.
    items += [
        (ROOT / "fonts.conf", "ports/tern-tv/fonts.conf"),
        (ROOT / "deploy" / "tern.gptk", "ports/tern-tv/tern.gptk"),
        (ROOT / "deploy" / "fallback.conf", "ports/tern-tv/fallback.conf"),
        (ROOT / "deploy" / "update_sources.sh", "ports/tern-tv/update_sources.sh"),
        # uiux18 in-app update: stub -> ports_scripts entry; slot-aware launcher -> run.sh;
        # downloader/stager -> selfupdate.sh (all inside each app copy).
        (ROOT / "deploy" / "stub.sh", STUB_ARC),
        (ROOT / "deploy" / "tern-tv.sh", RUN_ARC),
        (ROOT / "deploy" / "selfupdate.sh", SELFUPDATE_ARC),
        (ROOT / "deploy" / "tern-tv.png", "ports_scripts/images/tern-tv.png"),
        (ROOT / "deploy" / "gamelist-entry.xml", "gamelist-entry.xml"),
        (ROOT / "deploy" / "INSTALL.txt", "INSTALL.txt"),
        (ROOT / "THIRD_PARTY.md", "THIRD_PARTY.md"),
        (ROOT / "THIRD_PARTY.md", "ports/tern-tv/THIRD_PARTY.md"),
    ]
    for p in sorted((ROOT / "deploy" / "icons").glob("*.png")):
        items.append((p, "ports/tern-tv/icons/" + p.name))
    # AUDIT-7 U4: docs/ is internal and never enters the payload. README.md is
    # added only when it is the short front page (readme_ship_decision()).
    ship_readme, _readme_reason = readme_ship_decision()
    if ship_readme:
        items.append((ROOT / "README.md", README_ARC))
    if variant == "full":
        if not BUNDLE_SRC.is_dir():
            raise SystemExit("missing Gate3a bundle: " + str(BUNDLE_SRC))
        for p in sorted(BUNDLE_SRC.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(BUNDLE_SRC).as_posix()
            if bundle_excluded(rel):
                continue
            items.append((p, BUNDLE_ARC + "/" + rel))
    elif any(arc == BUNDLE_ARC or arc.startswith(BUNDLE_ARC + "/") for _, arc in items):
        raise SystemExit("lean payload must not contain gate3a-mpv paths")

    arcs = [arc for _, arc in items]
    if len(arcs) != len(set(arcs)):
        raise SystemExit("duplicate payload paths: " + ", ".join(sorted({a for a in arcs if arcs.count(a) > 1})))
    for _, arc in items:
        reason = arc_exclusion_reason(arc)
        if reason is not None:
            raise SystemExit("refusing to ship excluded payload path %s (%s)" % (arc, reason))
    return items


def payload_bytes(src: Path, arc: str) -> bytes:
    """Read a payload file; filter gate3a-mpv/SHA256SUMS to the shipped files."""
    data = Path(src).read_bytes()
    if arc == BUNDLE_ARC + "/SHA256SUMS":
        kept = []
        for raw in data.decode("utf-8").splitlines():
            parts = raw.split(None, 1)
            if len(parts) == 2:
                ref = parts[1].strip()
                ref_rel = ref[2:] if ref.startswith("./") else ref
                if arc_exclusion_reason(BUNDLE_ARC + "/" + ref_rel) is not None:
                    continue
            kept.append(raw)
        data = ("\n".join(kept) + "\n").encode("utf-8")
    return data


def render_source_text(text: str, build_id: str, variant: str, env=None) -> str:
    """Fill the six SOURCE.txt placeholders for one build artifact.

    {BUILD_ID} is the requested build id and {VARIANT} is full|lean.
    TERN_SOURCE_URL / TERN_SOURCE_SHA256 / TERN_CONTACT override the honest
    "not provided yet" defaults. Any {...} left afterwards fails the build.
    """
    if variant not in VARIANTS:
        raise SystemExit("render_source_text needs one variant (full|lean), got %r" % (variant,))
    env = os.environ if env is None else env

    def env_or(name: str, default: str) -> str:
        value = env.get(name)
        value = "" if value is None else str(value).strip()
        return value or default

    values = {
        "BUILD_ID": str(build_id),
        "VARIANT": variant,
        "GPL_COMPONENTS": SOURCE_GPL_FULL if variant == "full" else SOURCE_GPL_LEAN,
        "SOURCE_URL": env_or("TERN_SOURCE_URL", SOURCE_DEFAULT_URL),
        "SOURCE_SHA256": env_or("TERN_SOURCE_SHA256", SOURCE_DEFAULT_SHA256),
        "CONTACT": env_or("TERN_CONTACT", SOURCE_DEFAULT_CONTACT),
    }
    out = text
    for key, value in values.items():
        out = out.replace("{" + key + "}", value)
    left = sorted(set(re.findall(r"\{[^{}]*\}", out)))
    if left:
        raise SystemExit("SOURCE.txt has unfilled placeholders after substitution: " + ", ".join(left))
    return out


def read_config_identity(config_path: Path | None = None) -> dict:
    """Read APP_VERSION / APP_BUILD / APP_SEQ from src/config.lua (no Lua needed)."""
    p = Path(config_path or CONFIG_PATH)
    if not p.is_file():
        raise SystemExit("missing config file: %s" % p)
    return parse_config_identity_text(p.read_text(encoding="utf-8"), source=str(p))


def parse_config_identity_text(text: str, source: str = "config") -> dict:
    """Parse the three identity fields from config.lua text (file or git blob)."""
    def str_field(name: str) -> str:
        m = re.search(r'^Config\.' + re.escape(name) + r'\s*=\s*"([^"]*)"', text, re.M)
        if not m or not m.group(1).strip():
            raise SystemExit("Config.%s missing or empty in %s" % (name, source))
        return m.group(1).strip()

    m_seq = re.search(r'^Config\.APP_SEQ\s*=\s*(\d+)\s*$', text, re.M)
    if not m_seq:
        raise SystemExit("Config.APP_SEQ missing or not an integer in %s" % source)
    return {"version": str_field("APP_VERSION"), "label": str_field("APP_BUILD"),
            "seq": int(m_seq.group(1))}


# ------------------------------------------------------- VERSIONING.md §7 ---
def is_flight_version(version) -> bool:
    return bool(VERSION_RE.match(str(version or "")))


def flight_date(version: str) -> date:
    m = VERSION_RE.match(str(version or ""))
    if not m:
        raise SystemExit("not a flight number: %r" % version)
    yy, mm, dd, _s = m.groups()
    return date(2000 + int(yy), int(mm), int(dd))  # raises ValueError for 26.02.30


def flight_seq(version: str) -> int:
    m = VERSION_RE.match(str(version or ""))
    if not m:
        raise SystemExit("not a flight number: %r" % version)
    yy, mm, dd, s = m.groups()
    date(2000 + int(yy), int(mm), int(dd))  # rejects invalid dates
    return int(yy + mm + dd) * 100 + (1 if not s else ord(s) - ord("a") + 1)


def next_flight(taken, now: datetime | None = None) -> str:
    day = (now or datetime.now(timezone.utc)).strftime("%y.%m.%d")
    for s in [""] + [chr(c) for c in range(ord("b"), ord("z") + 1)]:
        if day + s not in taken:
            return day + s
    raise SystemExit("26 flights today — the tern needs a rest")


def parse_cuts_text(text: str) -> list[str]:
    """Cut versions from cuts.txt text: one per line, # comments/blank ignored."""
    out = []
    for raw in text.splitlines():
        s = raw.split("#", 1)[0].strip()
        if s:
            out.append(s)
    return out


def read_cuts(path: Path | str | None = None) -> list[str]:
    p = Path(path) if path is not None else CUTS_PATH
    if not p.is_file():
        return []
    return parse_cuts_text(p.read_text(encoding="utf-8"))


def write_cuts(versions, path: Path | str | None = None) -> Path:
    p = Path(path) if path is not None else CUTS_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(str(v) for v in versions) + ("\n" if versions else ""),
                 encoding="utf-8", newline="\n")
    return p


def append_cut(version: str, path: Path | str | None = None) -> Path:
    flight_seq(version)  # reject non-flight / impossible dates before recording
    p = Path(path) if path is not None else CUTS_PATH
    if version in read_cuts(p):
        raise SystemExit("flight version already cut: %s" % version)
    p.parent.mkdir(parents=True, exist_ok=True)
    old = p.read_text(encoding="utf-8") if p.is_file() else ""
    sep = "" if (not old or old.endswith("\n")) else "\n"
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(sep + str(version) + "\n")
    return p


def git_tags(root: Path | str | None = None) -> list[str]:
    repo = Path(root) if root is not None else ROOT
    try:
        proc = subprocess.run(["git", "-C", str(repo), "tag", "--list"],
                              capture_output=True, text=True, timeout=10)
        if proc.returncode == 0:
            return [l.strip() for l in proc.stdout.splitlines() if l.strip()]
    except Exception:  # noqa: BLE001 - clean copies / no git
        pass
    return []


def git_tag_versions(root: Path | str | None = None) -> list[str]:
    return [t[1:] for t in git_tags(root) if t.startswith("v")]


def taken_versions(root: Path | str | None = None, cuts_path: Path | str | None = None) -> set[str]:
    return set(git_tag_versions(root)) | set(read_cuts(cuts_path))


# ------------------------------------------------ AUDIT-11 Y1 git guards ---
# The release cut becomes a single self-contained commit, and --pre-tag
# checks the commit that will receive v<flight> before anyone tags it.
PRE_TAG_PATHS = ("src/config.lua", "release/cuts.txt", "release/tern-update.json")


def _git(repo: Path | str, *args, timeout: int = 30):
    """Run git in repo; return CompletedProcess or None when git is unavailable."""
    try:
        return subprocess.run(["git", "-C", str(repo), *[str(a) for a in args]],
                              capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def _git_text(proc) -> str:
    if proc is None:
        return ""
    return proc.stdout.decode("utf-8", "replace") if isinstance(proc.stdout, bytes) else str(proc.stdout)


def _git_err(proc) -> str:
    if proc is None:
        return "git unavailable"
    raw = proc.stderr if proc.stderr else proc.stdout
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "replace")
    return str(raw or "").strip()


def git_worktree_root(root: Path | str | None = None) -> Path | None:
    """Return root only when it is itself the top of a git worktree.

    Temp copies under tests/.tmp see the enclosing tern-tv repo as their git
    toplevel; those must skip the git guard/auto-commit (AUDIT-11 Y1).
    """
    repo = Path(root) if root is not None else ROOT
    proc = _git(repo, "rev-parse", "--show-toplevel")
    if proc is None or proc.returncode != 0:
        return None
    top = _git_text(proc).strip()
    if not top:
        return None
    try:
        if os.path.normcase(str(Path(top).resolve())) != os.path.normcase(str(repo.resolve())):
            return None
        return repo.resolve()
    except OSError:
        return None


def _git_status(root: Path, paths=()):
    args = ["status", "--porcelain=v1", "--untracked-files=all"]
    if paths:
        args += ["--", *paths]
    proc = _git(root, *args)
    if proc is None or proc.returncode != 0:
        return None, _git_err(proc) or "git status failed"
    return _git_text(proc), None


def _cut_owned_relpaths(root: Path, *, build_id: str, variant: str, out_dir: Path,
                        update_json: bool, update_json_out, config_path: Path,
                        cuts_path: Path) -> list[str]:
    """The only files a git-worktree cut may auto-commit (AUDIT-11 Y1)."""
    root = Path(root).resolve()
    rels: list[str] = []
    exact = {"src/config.lua", "release/cuts.txt", "release/tern-update.json"}
    candidates = [Path(config_path), Path(cuts_path)]
    if update_json:
        candidates.append(Path(update_json_out) if update_json_out is not None
                          else Path(out_dir) / UPDATE_JSON_NAME)
    for v in variants_for(variant):
        candidates.append(Path(out_dir) / (release_stem(build_id, v) + ".zip.sha256"))
    for p in candidates:
        try:
            rp = Path(p).resolve()
            rel = rp.relative_to(root).as_posix()
        except (OSError, ValueError):
            continue
        if rel in exact:
            if rp.is_file() and rel not in rels:
                rels.append(rel)
        elif (rel.startswith("release/") and rel.endswith(".zip.sha256")
              and rp.name.startswith(build_id + "-") and rp.is_file() and rel not in rels):
            rels.append(rel)
    return rels


def _commit_cut_files(root: Path, rels: list[str], *, version: str, build_id: str):
    if not rels:
        raise SystemExit("cut: no cut-owned files to commit; commit the cut first")
    add = _git(root, "add", "--", *rels)
    if add is None or add.returncode != 0:
        raise SystemExit("cut: git add failed; commit the cut first:\n" + _git_err(add))
    msg = "cut: %s (%s)" % (version, build_id)
    commit = _git(root, "commit", "--only", "-m", msg, "--", *rels)
    if commit is None or commit.returncode != 0:
        raise SystemExit("cut: git commit failed; commit the cut first:\n" + _git_err(commit))
    status, err = _git_status(root, ("src/config.lua", "release/"))
    if err is not None or (status and status.strip()):
        raise SystemExit("cut: cut files are not clean after commit; commit the cut first:\n"
                         + (status if status else "") + (err or ""))
    sha = _git_text(_git(root, "rev-parse", "--short", "HEAD")).strip()
    print("cut committed %s: %s" % (sha or "?", msg))


def pre_tag_check(ref: str = "HEAD", root: Path | str | None = None) -> int:
    """Validate that REF (default HEAD) is safe to tag as v<last cut>."""
    repo = Path(root) if root is not None else ROOT

    def fail(msg: str) -> int:
        print("PRE-TAG FAILED: " + msg)
        return 1

    root_res = git_worktree_root(repo)
    if root_res is None:
        return fail("not the root of a git worktree: %s" % repo)
    ref = (ref or "HEAD").strip() or "HEAD"
    proc = _git(root_res, "rev-parse", "--verify", "--quiet", ref + "^{commit}")
    if proc is None:
        return fail("git unavailable")
    if proc.returncode != 0:
        return fail("unknown ref %r" % ref)
    sha = _git_text(proc).strip()
    if not sha:
        return fail("cannot resolve %r to a commit" % ref)

    status, err = _git_status(root_res, PRE_TAG_PATHS)
    if err is not None:
        return fail(err)
    if status and status.strip():
        return fail("uncommitted changes in cut-owned files; commit them first:\n" + status.rstrip())

    texts: dict[str, str] = {}
    for rel in PRE_TAG_PATHS:
        p = _git(root_res, "show", "%s:%s" % (sha, rel))
        if p is None or p.returncode != 0:
            return fail("missing %s in %s (%s)" % (rel, sha[:12], _git_err(p)))
        try:
            texts[rel] = p.stdout.decode("utf-8")
        except UnicodeDecodeError:
            return fail("%s in %s is not valid UTF-8" % (rel, sha[:12]))

    cuts = parse_cuts_text(texts["release/cuts.txt"])
    if not cuts:
        return fail("release/cuts.txt has no cuts in %s" % sha[:12])
    last = cuts[-1]
    try:
        want_seq = flight_seq(last)
    except (SystemExit, ValueError) as e:
        return fail("last cut %r is not a valid flight: %s" % (last, e))

    try:
        ident = parse_config_identity_text(texts["src/config.lua"],
                                           source="%s:src/config.lua" % sha[:12])
    except SystemExit as e:
        return fail(str(e))
    if ident["version"] != last:
        return fail("Config.APP_VERSION %r != last cut %r" % (ident["version"], last))
    if ident["label"] != last:
        return fail("Config.APP_BUILD %r != last cut %r" % (ident["label"], last))
    if ident["seq"] != want_seq:
        return fail("Config.APP_SEQ %r != flight_seq(%s) = %d" % (ident["seq"], last, want_seq))

    try:
        info = json.loads(texts["release/tern-update.json"])
    except ValueError as e:
        return fail("release/tern-update.json is not valid JSON: %s" % e)
    if not isinstance(info, dict):
        return fail("release/tern-update.json is not a JSON object")
    if info.get("version") != last:
        return fail("tern-update.json version %r != last cut %r" % (info.get("version"), last))
    if info.get("seq") != want_seq:
        return fail("tern-update.json seq %r != flight_seq(%s) = %d" % (info.get("seq"), last, want_seq))
    # Optional consistency checks when the standard fields are present.
    if "build" in info and info.get("build") != "%s-%s" % (FLIGHT_BUILD_PREFIX, last):
        return fail("tern-update.json build %r != %r" % (info.get("build"),
                                                        "%s-%s" % (FLIGHT_BUILD_PREFIX, last)))
    if "label" in info and info.get("label") != last:
        return fail("tern-update.json label %r != last cut %r" % (info.get("label"), last))

    tag = "v" + last
    tag_proc = _git(root_res, "rev-parse", "--verify", "--quiet", "refs/tags/%s^{commit}" % tag)
    at_same = False
    if tag_proc is not None and tag_proc.returncode == 0:
        tag_sha = _git_text(tag_proc).strip()
        if tag_sha != sha:
            return fail("tag %s already exists at %s, not at target %s; refusing to move/reuse it" % (
                tag, tag_sha[:12], sha[:12]))
        at_same = True
    print("PRE-TAG OK: %s seq %d at %s%s" % (
        last, want_seq, sha[:12], " (tag already at target)" if at_same else ""))
    return 0




def latest_published_seq(tags=None, exclude_version: str | None = None) -> int:
    """Highest published seq from git tags: v<flight> and legacy uiuxNN."""
    if tags is None:
        tags = git_tags()
    best = 0
    for tag in tags:
        tag = str(tag)
        if tag.startswith("v") and VERSION_RE.match(tag[1:]):
            v = tag[1:]
            if exclude_version is not None and v == exclude_version:
                continue
            try:
                best = max(best, flight_seq(v))
            except (SystemExit, ValueError):
                pass
        else:
            m = re.fullmatch(r"uiux(\d+)", tag)
            if m:
                best = max(best, int(m.group(1)))
    return best


def release_tag(version: str, label: str | None = None) -> str:
    """Git tag used in asset URLs: v<flight> for flight versions, label for legacy."""
    if is_flight_version(version):
        return "v" + str(version)
    return str(label if label is not None else version)


def write_config_identity(version: str, seq: int, config_path: Path | str | None = None) -> Path:
    """Write APP_VERSION / APP_BUILD (alias) / APP_SEQ into src/config.lua."""
    p = Path(config_path) if config_path is not None else CONFIG_PATH
    text = p.read_text(encoding="utf-8")
    text, n1 = re.subn(r'^Config\.APP_VERSION\s*=\s*"[^"]*"',
                       'Config.APP_VERSION = "%s"' % version, text, count=1, flags=re.M)
    text, n2 = re.subn(r'^Config\.APP_BUILD\s*=\s*"[^"]*"',
                       'Config.APP_BUILD = "%s"' % version, text, count=1, flags=re.M)
    text, n3 = re.subn(r'^Config\.APP_SEQ\s*=\s*\d+',
                       'Config.APP_SEQ = %d' % int(seq), text, count=1, flags=re.M)
    if (n1, n2, n3) != (1, 1, 1):
        raise SystemExit("could not update APP_VERSION/APP_BUILD/APP_SEQ in %s" % p)
    p.write_text(text, encoding="utf-8", newline="\n")
    return p


def flight_version_problems(version: str, seq, build, label=None, *, allow_published: bool = False,
                            tags=None) -> list[str]:
    """VERSIONING.md §7 flight checks shared by zip and update-json verify."""
    probs: list[str] = []
    # Only YY.MM.DD-shaped values are flight candidates; old 4-digit legacy
    # versions (2027.01.07) stay verifiable without these checks.
    if not re.match(r"^\d{2}\.", str(version or "")):
        return probs
    if not VERSION_RE.match(str(version)):
        probs.append("flight version %r is not a valid YY.MM.DD[b-z] flight number" % version)
        return probs
    try:
        want = flight_seq(version)
    except (SystemExit, ValueError) as e:
        probs.append("flight version %r is invalid: %s" % (version, e))
        return probs
    sval = None
    try:
        sval = int(seq)
    except (TypeError, ValueError):
        pass
    if sval is None:
        probs.append("flight version %s has a missing/invalid seq" % version)
    elif sval != want:
        probs.append("flight seq %r does not match flight_seq(%s) = %d" % (seq, version, want))
    expected_build = "%s-%s" % (FLIGHT_BUILD_PREFIX, version)
    if str(build or "") != expected_build:
        probs.append("flight build id %r does not match expected %r" % (build, expected_build))
    if label is not None and str(label) != str(version):
        probs.append("flight label %r must equal version %r" % (label, version))
    if tags is None:
        tags = git_tags()
    if ("v" + version) in tags and not allow_published:
        probs.append("flight version %s is already a published tag v%s (use --allow-published to re-verify)" % (
            version, version))
    latest = latest_published_seq(tags, exclude_version=(version if allow_published else None))
    if sval is not None and sval <= latest:
        probs.append("flight seq %d is not higher than the latest published release seq %d" % (sval, latest))
    return probs


def flight_published_warning(version: str, published) -> str | None:
    if not VERSION_RE.match(str(version or "")) or not isinstance(published, str) or len(published) < 10:
        return None
    try:
        vd = flight_date(version)
        pd = date.fromisoformat(published[:10])
    except (ValueError, SystemExit):
        return None
    if abs((pd - vd).days) > 1:
        return ("WARNING: published date %s differs from flight version date %s by more than one day" % (
            published[:10], vd.isoformat()))
    return None


def _git_commit() -> str:
    """Best-effort short commit for VERSION; TERN_COMMIT overrides in render_version_text."""
    try:
        proc = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, timeout=10)
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except Exception:  # noqa: BLE001 - clean source copies may not have git
        pass
    return "unknown"


def render_version_text(build_id: str, env=None, identity: dict | None = None, commit: str | None = None) -> str:
    """The synthetic ports/tern-tv/VERSION.  build = requested id; identity from Config."""
    env = os.environ if env is None else env
    ident = identity or read_config_identity()
    c = str(commit if commit is not None else env.get(COMMIT_ENV, "")).strip()
    if not c:
        c = _git_commit()
    lines = [
        "build=" + str(build_id),
        "seq=%d" % int(ident["seq"]),
        "version=" + str(ident["version"]),
        "label=" + str(ident["label"]),
        "commit=" + c,
    ]
    return "\n".join(lines) + "\n"


def fill_variant_blobs(blobs, build_id: str, variant: str, identity: dict | None = None, commit: str | None = None):
    """Render SOURCE*.txt and the synthetic VERSION per artifact; other blobs unchanged."""
    ident = identity or read_config_identity()
    version_text = render_version_text(build_id, identity=ident, commit=commit)
    out = []
    for p, arc, data in blobs:
        if arc == SOURCE_ARC or arc == SOURCE_FULL_ARC:
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError as e:
                raise SystemExit("SOURCE.txt is not valid UTF-8: %s" % e)
            # SOURCE-full.txt always carries the full variant's text, in both
            # the full and the lean zip (same build / same source fields).
            source_variant = "full" if arc == SOURCE_FULL_ARC else variant
            data = render_source_text(text, build_id, source_variant).encode("utf-8")
        elif arc == VERSION_ARC:
            data = version_text.encode("utf-8")
        out.append((p, arc, data))
    return out


def is_executable(arc: str) -> bool:
    # AUDIT-5 L1 option A: gptokeyb is not shipped, so only shell scripts and
    # the full variant's bundle binaries are marked executable.
    return arc.endswith(".sh") or arc.startswith(BUNDLE_ARC + "/bin/")


def make_build_id(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return "%s-%s" % (DEFAULT_PREFIX, now.strftime("%Y%m%d-%H%M%S"))


def validate_build_id(value: str) -> str:
    v = str(value).strip()
    if not v or len(v) > BUILD_ID_MAX or not BUILD_ID_RE.match(v):
        raise SystemExit(
            "invalid build id %r: use letters, digits, '.', '_' or '-' "
            "(start alphanumeric; max %d chars)" % (value, BUILD_ID_MAX)
        )
    return v


def requested_build_id(cli_id: str | None, env_id: str | None) -> str | None:
    for value in (cli_id, env_id):
        if value is not None and str(value).strip() != "":
            return validate_build_id(value)
    return None


def release_stem(build_id: str, variant: str) -> str:
    """Zip/sidecar stem for one variant: <build-id>-full or <build-id>-lean."""
    return "%s-%s" % (build_id, variant)


def _variant_paths_free(out_dir: Path, build_id: str, variants) -> bool:
    for v in variants:
        stem = release_stem(build_id, v)
        if (out_dir / (stem + ".zip")).exists() or (out_dir / (stem + ".zip.sha256")).exists():
            return False
    return True


def _variant_paths(out_dir: Path, build_id: str, variants) -> list[tuple[str, Path]]:
    return [(v, out_dir / (release_stem(build_id, v) + ".zip")) for v in variants]


def next_destinations(out_dir: Path, requested: str | None, variants):
    """Pick a free build id for every requested variant.

    Explicit ids must not exist (zip or sidecar for any requested variant);
    automatic ids bump -2, -3, ... until every requested variant is free.
    """
    variants = tuple(variants)
    if requested is not None:
        for v in variants:
            stem = release_stem(requested, v)
            dest = out_dir / (stem + ".zip")
            sidecar = out_dir / (stem + ".zip.sha256")
            if dest.exists() or sidecar.exists():
                raise SystemExit("refusing to overwrite existing release: " + str(dest))
        return requested, _variant_paths(out_dir, requested, variants)
    base = make_build_id()
    n = 1
    while True:
        bid = base if n == 1 else "%s-%d" % (base, n)
        if _variant_paths_free(out_dir, bid, variants):
            return bid, _variant_paths(out_dir, bid, variants)
        n += 1


def build_release(requested: str | None = None, out_dir: Path | str = OUT_DIR,
                  dry_run: bool = False, variant: str = DEFAULT_VARIANT, *,
                  update_json: bool = False, update_json_out=None, notes_zh=None,
                  min_seq=None, published=None, commit=None) -> int:
    out_dir = Path(out_dir)
    variants = variants_for(variant)
    identity = read_config_identity()
    prepared = []
    for v in variants:
        items = payload(v)
        missing = [str(p) for p, _ in items if not p.is_file()]
        if missing:
            raise SystemExit("missing files: " + ", ".join(missing))
        blobs = [(p, arc, payload_bytes(p, arc)) for p, arc in items]
        prepared.append((v, blobs))

    _ship_readme, _readme_why = readme_ship_decision()
    print("AUDIT-7 U4 payload rule: docs/ excluded; %s; INSTALL.txt max %d lines" % (
        _readme_why, INSTALL_MAX_LINES))

    if dry_run:
        bid, dests = next_destinations(out_dir, requested, variants)
        print("DRY-RUN build id: " + bid)
        for (v, dest), (_, blobs) in zip(dests, prepared):
            blobs = fill_variant_blobs(blobs, bid, v, identity=identity, commit=commit)
            total = sum(len(data) for _, _, data in blobs)
            print("DRY-RUN variant: " + v)
            print("DRY-RUN zip: " + str(dest))
            print("DRY-RUN payload: %d files, %d bytes" % (len(blobs), total))
        excl = excluded_bundle_paths()
        print("DRY-RUN excluded from gate3a-mpv: " + (", ".join(excl) if excl else "none"))
        if update_json:
            print("DRY-RUN update json: " + str(Path(update_json_out) if update_json_out else out_dir / UPDATE_JSON_NAME) + " (not written)")
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    created = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Reserve every destination with exclusive create before writing anything,
    # so an existing sidecar/zip (or a concurrent build) can never leave a
    # half-built variant pair behind.
    while True:
        bid, dests = next_destinations(out_dir, requested, variants)
        opened: list[tuple[str, Path, object]] = []
        collision = None
        try:
            for v, dest in dests:
                try:
                    opened.append((v, dest, open(dest, "xb")))
                except FileExistsError:
                    collision = dest
                    break
        except BaseException:
            for _, dest, fh in opened:
                try:
                    fh.close()
                except OSError:
                    pass
                try:
                    dest.unlink()
                except OSError:
                    pass
            raise
        if collision is not None:
            for _, dest, fh in opened:
                try:
                    fh.close()
                except OSError:
                    pass
                try:
                    dest.unlink()
                except OSError:
                    pass
            if requested is not None:
                raise SystemExit("refusing to overwrite existing release: " + str(collision))
            continue  # an automatic id collided in a race; next suffix
        break

    built: list[tuple[str, Path, Path, str, int]] = []
    created_sidecars: list[Path] = []
    try:
        for (v, dest, fh), (_, blobs) in zip(opened, prepared):
            blobs = fill_variant_blobs(blobs, bid, v, identity=identity, commit=commit)
            sidecar = dest.with_name(dest.name + ".sha256")
            manifest = {"build": bid, "variant": v, "created_utc": created, "files": []}
            with fh:
                with zipfile.ZipFile(fh, "w", zipfile.ZIP_DEFLATED) as zf:
                    for p, arc, data in blobs:
                        zi = zipfile.ZipInfo.from_file(p, arc)
                        zi.compress_type = zipfile.ZIP_DEFLATED
                        zi.external_attr = (0o755 if is_executable(arc) else 0o644) << 16
                        zf.writestr(zi, data)
                        manifest["files"].append({
                            "path": arc,
                            "size": len(data),
                            "sha256": hashlib.sha256(data).hexdigest(),
                        })
                    zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
                    zf.writestr("manifest.sha256", "".join(
                        "%s  %s\n" % (x["sha256"], x["path"]) for x in manifest["files"]))
            sha = sha256_file(dest)
            with open(sidecar, "x", encoding="utf-8", newline="\n") as sf:
                created_sidecars.append(sidecar)
                sf.write("%s  %s\n" % (sha, dest.name))
            built.append((v, dest, sidecar, sha, len(blobs)))
    except BaseException:
        # Only remove artifacts this build just created (never a pre-existing file).
        for _, dest, fh in opened:
            try:
                fh.close()
            except OSError:
                pass
        for _, dest, _ in opened:
            try:
                dest.unlink()
            except OSError:
                pass
        for sidecar in created_sidecars:
            try:
                sidecar.unlink()
            except OSError:
                pass
        raise

    for v, dest, sidecar, sha, n in built:
        print("built %s — %d payload files, %d bytes (variant %s)" % (dest, n, dest.stat().st_size, v))
    print("build id " + bid)
    for v, dest, sidecar, sha, n in built:
        print("sha256 %s  %s" % (sha, dest.name))
    for v, dest, sidecar, sha, n in built:
        rc = verify_release(dest, config=identity)
        if rc != 0:
            raise SystemExit(rc)
    if update_json:
        write_update_json(bid, out_dir, identity=identity, notes_zh=notes_zh,
                          min_seq=min_seq, published=published, out_path=update_json_out)
    return 0


def cut_release(out_dir: Path | str | None = None, *, variant: str = DEFAULT_VARIANT,
                dry_run: bool = False, update_json: bool = False, update_json_out=None,
                notes_zh=None, min_seq=None, published=None, commit=None, now=None,
                cuts_path: Path | str | None = None, config_path: Path | str | None = None,
                root: Path | str | None = None) -> int:
    """VERSIONING.md §7: pick the next flight, record it, write config, build.

    AUDIT-11 Y1: in a real git worktree --cut is atomic.  The tree must be clean
    before the cut; after a successful build the cut-owned files are committed
    automatically and checked clean.  Temp copies whose git toplevel is not
    their root (tests/.tmp) intentionally skip both the guard and auto-commit.
    --cut --dry-run keeps its read-only, no-git behaviour.
    """
    base_root = Path(root) if root is not None else ROOT
    git_root = None
    if not dry_run:
        git_root = git_worktree_root(base_root)
        if git_root is not None:
            dirty, err = _git_status(git_root)
            if err is not None:
                raise SystemExit("cut refused: " + err)
            if dirty and dirty.strip():
                raise SystemExit("cut refused: working tree is not clean; commit or stash changes before --cut:\n"
                                 + dirty.rstrip())
    version = next_flight(taken_versions(root=base_root, cuts_path=cuts_path), now=now)
    build_id = "%s-%s" % (FLIGHT_BUILD_PREFIX, version)
    seq = flight_seq(version)
    if dry_run:
        print("DRY-RUN cut: version %s" % version)
        print("DRY-RUN cut: build id %s (seq %d)" % (build_id, seq))
        return 0
    cfg_path = Path(config_path) if config_path is not None else CONFIG_PATH
    cp_path = Path(cuts_path) if cuts_path is not None else CUTS_PATH
    out_path = Path(out_dir) if out_dir is not None else OUT_DIR
    if git_root is not None:
        # The auto-commit scope is fixed (AUDIT-11 Y1): standard identity files
        # and release/*.sha256 sidecars, with the update JSON at its canonical
        # release/tern-update.json path.  Refuse non-standard layouts rather
        # than leave uncommitted cut outputs behind.
        if cfg_path.resolve() != (git_root / "src" / "config.lua").resolve() or \
                cp_path.resolve() != (git_root / "release" / "cuts.txt").resolve():
            raise SystemExit("cut: in a git worktree, --cut requires the standard "
                             "src/config.lua and release/cuts.txt paths")
        if out_path.resolve() != (git_root / "release").resolve():
            raise SystemExit("cut: in a git worktree, --cut must write into release/ "
                             "(the auto-committed sidecar directory)")
        if update_json:
            uj = Path(update_json_out) if update_json_out is not None else out_path / UPDATE_JSON_NAME
            if uj.resolve() != (git_root / "release" / UPDATE_JSON_NAME).resolve():
                raise SystemExit("cut: in a git worktree, --update-json must write "
                                 "release/tern-update.json")
    append_cut(version, cp_path)
    write_config_identity(version, seq, cfg_path)
    print("cut: version %s seq %d build id %s" % (version, seq, build_id))
    try:
        rc = build_release(build_id, out_path,
                           variant=variant, update_json=update_json, update_json_out=update_json_out,
                           notes_zh=notes_zh, min_seq=min_seq, published=published, commit=commit)
    except BaseException:
        if git_root is not None:
            print("cut: build failed after recording %s; cut files are left uncommitted "
                  "(the version stays consumed) — commit the cut first or fix and retry" % version)
        raise
    if rc != 0:
        return rc
    if git_root is not None:
        rels = _cut_owned_relpaths(git_root, build_id=build_id, variant=variant,
                                   out_dir=out_path, update_json=update_json,
                                   update_json_out=update_json_out, config_path=cfg_path,
                                   cuts_path=cp_path)
        _commit_cut_files(git_root, rels, version=version, build_id=build_id)
        if not update_json:
            print("cut: note — no --update-json written; --pre-tag requires release/tern-update.json "
                  "to match this cut")
    return rc


def verify_release(zip_path: Path | str, *, config=_AUTO_CONFIG, check_config: bool | None = None,
                   previous_json=None, allow_published: bool = False) -> int:
    """Verify manifest completeness, variant rules, payload hygiene and bundle SHA256SUMS.

    uiux18 adds VERSION/run.sh/selfupdate.sh checks.  A zip without any of
    those three files is treated as a pre-uiux18 legacy zip and uses the old
    required-arc lists.  The VERSION-vs-Config and seq-vs-previous checks are
    parameterised: config=_AUTO_CONFIG checks new-format zips against the
    current src/config.lua, config=None (or check_config=False) skips it, and
    previous_json adds the strictly-greater seq check when supplied.
    """
    zip_path = Path(zip_path)
    problems: list[str] = []
    if not zip_path.is_file():
        print("VERIFY FAILED: no such zip: %s" % zip_path)
        return 1
    try:
        zf = zipfile.ZipFile(zip_path)
    except Exception as e:  # noqa: BLE001 - report any bad archive
        print("VERIFY FAILED: cannot open %s: %s" % (zip_path, e))
        return 1
    with zf:
        bad = zf.testzip()
        if bad is not None:
            problems.append("CRC failure: %s" % bad)
        names = zf.namelist()
        dupes = sorted({n for n in names if names.count(n) > 1})
        if dupes:
            problems.append("duplicate zip entries: " + ", ".join(dupes))
        for required in ("manifest.json", "manifest.sha256"):
            if required not in names:
                problems.append("missing " + required)
        manifest = {}
        if "manifest.json" in names:
            try:
                manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            except Exception as e:  # noqa: BLE001
                problems.append("manifest.json is not valid JSON: %s" % e)
        if not isinstance(manifest, dict):
            problems.append("manifest.json is not a JSON object")
            manifest = {}
        files = manifest.get("files", []) if isinstance(manifest, dict) else []
        mpaths = [f.get("path") for f in files if isinstance(f, dict)]
        payload_names = set(names) - {"manifest.json", "manifest.sha256"}
        if set(mpaths) != payload_names:
            only_m = sorted(set(mpaths) - payload_names)
            only_z = sorted(payload_names - set(mpaths))
            problems.append("manifest/payload mismatch: only in manifest=%s; only in zip=%s" % (only_m, only_z))
        for f in files:
            if not isinstance(f, dict) or "path" not in f:
                problems.append("bad manifest entry: %r" % (f,))
                continue
            try:
                data = zf.read(f["path"])
            except KeyError:
                problems.append("manifest lists missing zip entry: " + str(f.get("path")))
                continue
            if len(data) != f.get("size"):
                problems.append("size mismatch: %s (%d != %s)" % (f["path"], len(data), f.get("size")))
            if hashlib.sha256(data).hexdigest() != f.get("sha256"):
                problems.append("sha256 mismatch: " + str(f["path"]))
        if "manifest.sha256" in names:
            expected = "".join("%s  %s\n" % (f.get("sha256"), f.get("path")) for f in files)
            actual = zf.read("manifest.sha256").decode("utf-8")
            if actual != expected:
                problems.append("manifest.sha256 does not match manifest.json entries")

        # AUDIT-5 F2: variant comes from the manifest; the -full/-lean name
        # suffix is a fallback/cross-check. A manifest without "variant" is
        # rejected (pre-F2 zips fail verify), and a lean zip must not contain
        # any gate3a-mpv path while a full zip must carry the bundle.
        stem = zip_path.name[:-4] if zip_path.name.endswith(".zip") else zip_path.stem
        suffix_variant = next((v for v in VARIANTS if stem.endswith("-" + v)), None)
        manifest_variant = manifest.get("variant")
        if manifest_variant in VARIANTS:
            variant = manifest_variant
            if suffix_variant is not None and suffix_variant != variant:
                problems.append("manifest variant %r does not match zip name suffix %r" % (variant, suffix_variant))
        else:
            variant = suffix_variant or "full"
            problems.append("manifest missing valid variant %r (expected 'full' or 'lean')" % (manifest_variant,))
        if suffix_variant is None:
            problems.append("zip name must end with -full.zip or -lean.zip: " + zip_path.name)
        build = manifest.get("build")
        if build is None or str(build) == "":
            problems.append("manifest missing build id")
        else:
            expected_stem = release_stem(str(build), variant)
            if stem != expected_stem:
                problems.append("manifest build %r + variant %r does not match zip name %r (expected %r)" % (
                    build, variant, stem, expected_stem))
        # uiux18: VERSION/run.sh/selfupdate.sh identify the split-launcher format.
        version_present = VERSION_ARC in names
        update_present = RUN_ARC in names or SELFUPDATE_ARC in names
        legacy = not version_present and not update_present
        version_fields: dict = {}
        if version_present:
            try:
                vtext = zf.read(VERSION_ARC).decode("utf-8")
            except UnicodeDecodeError:
                problems.append("VERSION is not valid UTF-8")
                vtext = ""
            for rawline in vtext.splitlines():
                if not rawline.strip():
                    continue
                if "=" not in rawline:
                    problems.append("bad VERSION line: %r" % rawline)
                    continue
                k, v = rawline.split("=", 1)
                version_fields[k.strip()] = v.strip()
            for k in ("build", "seq", "version", "label", "commit"):
                if not version_fields.get(k):
                    problems.append("VERSION missing " + k)
            vb = version_fields.get("build")
            if vb and build is not None and str(vb) != str(build):
                problems.append("VERSION build %r does not match manifest build %r" % (vb, build))
            seq_s = version_fields.get("seq", "")
            if seq_s and not re.fullmatch(r"[0-9]+", str(seq_s)):
                problems.append("VERSION seq is not an integer: %r" % seq_s)
            elif seq_s:
                version_fields["_seq"] = int(seq_s)
            if check_config is False:
                cfg = None
            elif config is _AUTO_CONFIG:
                cfg = read_config_identity()
            else:
                cfg = config
            if cfg is not None:
                if isinstance(cfg, (str, Path)):
                    cfg = read_config_identity(Path(cfg))
                if version_fields.get("version") != str(cfg.get("version")):
                    problems.append("VERSION version %r does not match config.lua %r" % (
                        version_fields.get("version"), cfg.get("version")))
                if version_fields.get("label") != str(cfg.get("label")):
                    problems.append("VERSION label %r does not match config.lua %r" % (
                        version_fields.get("label"), cfg.get("label")))
                if "_seq" in version_fields and int(version_fields["_seq"]) != int(cfg.get("seq")):
                    problems.append("VERSION seq %r does not match Config.APP_SEQ %r" % (
                        version_fields.get("_seq"), cfg.get("seq")))
        elif update_present:
            problems.append("missing required payload file: " + VERSION_ARC)
        if version_present:
            problems.extend(flight_version_problems(
                version_fields.get("version", ""), version_fields.get("_seq"), build,
                version_fields.get("label"), allow_published=allow_published))
        if previous_json is not None and not legacy:
            prev = previous_json
            if isinstance(prev, (str, Path)):
                try:
                    prev = json.loads(Path(prev).read_text(encoding="utf-8"))
                except Exception as e:  # noqa: BLE001
                    problems.append("cannot read previous update json: %s" % e)
                    prev = None
            if isinstance(prev, dict):
                try:
                    pseq = int(prev.get("seq"))
                except (TypeError, ValueError):
                    problems.append("previous update json has invalid seq")
                    pseq = None
                if pseq is not None and "_seq" in version_fields and int(version_fields["_seq"]) <= pseq:
                    problems.append("VERSION seq %d is not greater than previous update seq %d" % (
                        int(version_fields["_seq"]), pseq))
            elif prev is not None:
                problems.append("previous update json is not a JSON object")
        bundle_paths = [n for n in names if n == BUNDLE_ARC or n.startswith(BUNDLE_ARC + "/")]
        if variant == "lean":
            if bundle_paths:
                problems.append("lean zip must not contain gate3a-mpv paths: " + ", ".join(bundle_paths[:5]) + (" ..." if len(bundle_paths) > 5 else ""))
            for n in names:
                base = n.rsplit("/", 1)[-1]
                if n.startswith("ports/tern-tv/licenses/") and is_bundle_only_license(base):
                    problems.append("lean zip ships a bundle-only licence text: " + n)
        elif not bundle_paths:
            problems.append("full zip is missing the gate3a-mpv hardware-decode bundle")
        if variant == "full":
            # AUDIT-5 L: every packaged runtime library must have a copyright text
            # recorded in LIBRARIES.tsv, and no row may say MISSING.
            runtime_tsv_arc = BUNDLE_ARC + "/licenses/runtime/LIBRARIES.tsv"
            if runtime_tsv_arc in names:
                try:
                    rrows = zf.read(runtime_tsv_arc).decode("utf-8-sig").splitlines()
                except Exception as e:  # noqa: BLE001
                    problems.append("cannot read runtime LIBRARIES.tsv: %s" % e)
                    rrows = []
                if rrows and not rrows[0].startswith("file\tpackage\tversion\tsource_package\t"):
                    problems.append("runtime LIBRARIES.tsv header is malformed")
                elif rrows:
                    rdata = [r for r in rrows[1:] if r.strip()]
                    missing_rows = [r for r in rdata if "MISSING" in r]
                    if missing_rows:
                        problems.append("runtime LIBRARIES.tsv has MISSING entries: %d" % len(missing_rows))
                    packaged = [r for r in rdata if "\tbuilt-from-source\t" not in r]
                    pkg_names = {r.split("\t")[1] for r in packaged if len(r.split("\t")) > 1}
                    rprefix = BUNDLE_ARC + "/licenses/runtime/"
                    copyrights = {n[len(rprefix):-len(".copyright")] for n in names
                                  if n.startswith(rprefix) and n.endswith(".copyright")}
                    lack = sorted(pkg_names - copyrights)
                    if lack:
                        problems.append("runtime licence texts missing for: " + ", ".join(lack[:8]))
        for n in names:
            reason = arc_exclusion_reason(n)
            if reason is not None:
                problems.append("excluded content shipped: %s (%s)" % (n, reason))
        # AUDIT-7 U4: internal docs/ never ship; README only while short;
        # INSTALL.txt stays at the zip root but is capped at 60 lines.
        docs_bad = sorted(n for n in names if n == DOCS_PREFIX.rstrip("/") or n.startswith(DOCS_PREFIX))
        if docs_bad:
            problems.append("AUDIT-7 U4: docs/ must not be shipped: " + ", ".join(docs_bad[:8])
                            + (" ..." if len(docs_bad) > 8 else ""))
        if README_ARC in names:
            readme_data = zf.read(README_ARC)
            if len(readme_data) > README_MAX_BYTES:
                problems.append("AUDIT-7 U4: README.md is too large to ship: %d bytes > %d" % (
                    len(readme_data), README_MAX_BYTES))
        if INSTALL_ARC in names:
            install_lines = len(zf.read(INSTALL_ARC).splitlines())
            if install_lines > INSTALL_MAX_LINES:
                problems.append("AUDIT-7 U4: INSTALL.txt is too long: %d lines > %d" % (
                    install_lines, INSTALL_MAX_LINES))
        req_arcs = LEGACY_REQUIRED_ARCS[variant] if legacy else REQUIRED_ARCS[variant]
        exe_arcs = LEGACY_EXEC_ARCS[variant] if legacy else EXEC_ARCS[variant]
        for req in req_arcs:
            if req not in names:
                problems.append("missing required payload file: " + req)
        for arc in exe_arcs:
            if arc in names:
                info = zf.getinfo(arc)
                if not ((info.external_attr >> 16) & 0o111):
                    problems.append("not marked executable: " + arc)
        # T5: SOURCE.txt must describe this artifact; SOURCE-full.txt (shipped
        # in both variants) must describe the full variant of the same build.
        for s_arc, s_variant in ((SOURCE_ARC, variant), (SOURCE_FULL_ARC, "full")):
            if s_arc not in names:
                continue
            try:
                stext = zf.read(s_arc).decode("utf-8")
            except UnicodeDecodeError:
                problems.append(s_arc + " is not valid UTF-8")
                continue
            if build is not None and ("Build: %s   Variant: %s" % (build, s_variant)) not in stext:
                problems.append("%s has wrong Build/Variant line (expected %r)" % (
                    s_arc, "Build: %s   Variant: %s" % (build, s_variant)))
            if re.search(r"\{[^{}]*\}", stext):
                problems.append(s_arc + " has unfilled placeholders")
            wanted_gpl = SOURCE_GPL_FULL if s_variant == "full" else SOURCE_GPL_LEAN
            other_gpl = SOURCE_GPL_LEAN if s_variant == "full" else SOURCE_GPL_FULL
            if wanted_gpl not in stext:
                problems.append("%s is missing its %s GPL components text" % (s_arc, s_variant))
            if other_gpl in stext:
                problems.append("%s carries the wrong variant's GPL components text" % s_arc)
        if variant == "full" and SOURCE_ARC in names and SOURCE_FULL_ARC in names:
            if zf.read(SOURCE_ARC) != zf.read(SOURCE_FULL_ARC):
                problems.append("full zip SOURCE.txt and SOURCE-full.txt must be identical")
        sums_arc = BUNDLE_ARC + "/SHA256SUMS"
        if sums_arc in names:
            bundle_files = {n[len(BUNDLE_ARC) + 1:] for n in names
                            if n.startswith(BUNDLE_ARC + "/") and n != sums_arc}
            listed: dict[str, str] = {}
            for line in zf.read(sums_arc).decode("utf-8").splitlines():
                parts = line.split(None, 1)
                if len(parts) != 2:
                    problems.append("bad SHA256SUMS line: %r" % line)
                    continue
                ref = parts[1].strip()
                if ref.startswith("./"):
                    ref = ref[2:]
                listed[ref] = parts[0]
            if set(listed) != bundle_files:
                problems.append("bundle SHA256SUMS coverage mismatch: only listed=%s; only shipped=%s" % (
                    sorted(set(listed) - bundle_files), sorted(bundle_files - set(listed))))
            for ref, digest in listed.items():
                if ref in bundle_files:
                    if hashlib.sha256(zf.read(BUNDLE_ARC + "/" + ref)).hexdigest() != digest:
                        problems.append("bundle SHA256SUMS hash mismatch: " + ref)

    if problems:
        print("VERIFY FAILED: " + str(zip_path))
        for p in problems:
            print("  - " + p)
        return 1
    print("VERIFY OK: %s — %d payload files, build %s (%s)" % (zip_path, len(files), manifest.get("build"), variant))
    print("sha256 " + sha256_file(zip_path))
    return 0


def bundle_id_for_zip(zip_path: Path | str) -> str:
    """First 12 hex of sha256(shipped gate3a-mpv/SHA256SUMS) in a full zip."""
    with zipfile.ZipFile(Path(zip_path)) as zf:
        try:
            data = zf.read(BUNDLE_ARC + "/SHA256SUMS")
        except KeyError:
            raise SystemExit("no %s/SHA256SUMS in %s" % (BUNDLE_ARC, zip_path))
    return hashlib.sha256(data).hexdigest()[:12]


def write_update_json(build_id: str, out_dir: Path | str = OUT_DIR, *, identity: dict | None = None,
                      notes_zh=None, min_seq=None, published=None, out_path=None) -> dict:
    """Write tern-update.json (schema 1) from the two built zips + sidecars."""
    out_dir = Path(out_dir)
    ident = identity or read_config_identity()
    label = str(ident["label"])
    tag = release_tag(str(ident["version"]), label)
    assets = {}
    for v in ("lean", "full"):
        zp = out_dir / (release_stem(build_id, v) + ".zip")
        sp = zp.with_name(zp.name + ".sha256")
        if not zp.is_file():
            raise SystemExit("--update-json needs both release zips; missing " + str(zp))
        if not sp.is_file():
            raise SystemExit("--update-json needs the zip sidecar; missing " + str(sp))
        sha = sha256_file(zp)
        side = sp.read_text(encoding="utf-8").strip().split()
        if not side or side[0].lower() != sha:
            raise SystemExit("sidecar sha256 does not match %s" % zp.name)
        assets[v] = {
            "url": "%s/%s/%s-%s.zip" % (UPDATE_URL_BASE, tag, build_id, v),
            "size": zp.stat().st_size,
            "sha256": sha,
        }
    full_zip = out_dir / (release_stem(build_id, "full") + ".zip")
    bid = bundle_id_for_zip(full_zip)
    if min_seq is None:
        env_min = os.environ.get("TERN_MIN_SEQ", "").strip()
        if env_min:
            try:
                min_seq = int(env_min)
            except ValueError:
                raise SystemExit("TERN_MIN_SEQ is not an integer: %r" % env_min)
        else:
            min_seq = UPDATE_MIN_SEQ
    min_seq = int(min_seq)
    if published is None:
        published = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    notes = []
    if notes_zh is not None:
        for n in ([notes_zh] if isinstance(notes_zh, str) else list(notes_zh)):
            s = str(n).strip()
            if s:
                notes.append(s)
    info = {
        "schema": UPDATE_SCHEMA,
        "build": str(build_id),
        "seq": int(ident["seq"]),
        "version": str(ident["version"]),
        "label": label,
        "published": str(published),
        "min_seq": min_seq,
        "bundle_id": bid,
        "notes_zh": notes,
        "assets": assets,
    }
    dest = Path(out_path) if out_path is not None else out_dir / UPDATE_JSON_NAME
    dest.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(info, ensure_ascii=False, indent=2) + "\n"
    if len(text.encode("utf-8")) >= 65536:
        raise SystemExit("tern-update.json is larger than 64 KB")
    dest.write_text(text, encoding="utf-8", newline="\n")
    print("wrote %s" % dest)
    return info


def verify_update_json(path: Path | str, *, out_dir: Path | str | None = None, config=None,
                       previous_json=None, allow_published: bool = False) -> int:
    """Verify tern-update.json fields, tag-pinned URLs, zip sizes/hashes and bundle_id."""
    p = Path(path)
    problems: list[str] = []
    try:
        info = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print("VERIFY UPDATE JSON FAILED: cannot read %s: %s" % (p, e))
        return 1
    if not isinstance(info, dict):
        print("VERIFY UPDATE JSON FAILED: %s is not a JSON object" % p)
        return 1
    if info.get("schema") != UPDATE_SCHEMA:
        problems.append("schema must be %d" % UPDATE_SCHEMA)
    for key in ("build", "version", "label", "published", "bundle_id"):
        if not isinstance(info.get(key), str) or not info.get(key, "").strip():
            problems.append("missing/invalid string field: " + key)
    for key in ("seq", "min_seq"):
        v = info.get(key)
        if not isinstance(v, int) or isinstance(v, bool):
            problems.append("missing/invalid integer field: " + key)
    seq = info.get("seq") if isinstance(info.get("seq"), int) and not isinstance(info.get("seq"), bool) else None
    min_seq = info.get("min_seq") if isinstance(info.get("min_seq"), int) and not isinstance(info.get("min_seq"), bool) else None
    if seq is not None and min_seq is not None and min_seq > seq:
        problems.append("min_seq %d is greater than seq %d" % (min_seq, seq))
    pub = info.get("published")
    if isinstance(pub, str) and pub and not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", pub):
        problems.append("published is not UTC RFC3339 (YYYY-MM-DDTHH:MM:SSZ): %r" % pub)
    if isinstance(info.get("bundle_id"), str) and info["bundle_id"] and not re.fullmatch(r"[0-9a-f]{12}", info["bundle_id"]):
        problems.append("bundle_id must be 12 lowercase hex characters")
    notes = info.get("notes_zh")
    if not isinstance(notes, list) or any(not isinstance(n, str) for n in notes):
        problems.append("notes_zh must be a list of strings")
    assets = info.get("assets")
    if not isinstance(assets, dict):
        problems.append("assets must be an object")
        assets = {}
    build = info.get("build") if isinstance(info.get("build"), str) else ""
    label = info.get("label") if isinstance(info.get("label"), str) else ""
    version = info.get("version") if isinstance(info.get("version"), str) else ""
    tag = release_tag(version, label)
    zout = Path(out_dir) if out_dir is not None else p.parent
    zip_paths: dict[str, Path] = {}
    for v in ("lean", "full"):
        a = assets.get(v)
        if not isinstance(a, dict):
            problems.append("assets.%s missing" % v)
            continue
        url, size, sha = a.get("url"), a.get("size"), a.get("sha256")
        expected = "%s/%s/%s-%s.zip" % (UPDATE_URL_BASE, tag, build, v) if build and tag else ""
        if not isinstance(url, str) or not expected or url != expected:
            problems.append("assets.%s URL is not tag-pinned to %s/%s: %r" % (v, tag, build, url))
        if not isinstance(size, int) or isinstance(size, bool) or size <= 0:
            problems.append("assets.%s size is not a positive integer" % v)
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", sha):
            problems.append("assets.%s sha256 is not 64 hex characters" % v)
        zp = zout / ("%s-%s.zip" % (build, v))
        zip_paths[v] = zp
        if not zp.is_file():
            problems.append("asset zip not found for %s: %s" % (v, zp))
            continue
        if isinstance(size, int) and not isinstance(size, bool) and zp.stat().st_size != size:
            problems.append("assets.%s size mismatch: json %s != zip %d" % (v, size, zp.stat().st_size))
        if isinstance(sha, str) and re.fullmatch(r"[0-9a-fA-F]{64}", sha):
            actual = sha256_file(zp)
            if actual.lower() != sha.lower():
                problems.append("assets.%s sha256 mismatch: json %s != zip %s" % (v, sha, actual))
    full_zip = zip_paths.get("full")
    if full_zip is not None and full_zip.is_file():
        try:
            actual_bid = bundle_id_for_zip(full_zip)
        except Exception as e:  # noqa: BLE001
            problems.append("cannot compute bundle_id from full zip: %s" % e)
        else:
            if isinstance(info.get("bundle_id"), str) and actual_bid != info["bundle_id"]:
                problems.append("bundle_id mismatch: json %r != sha256(gate3a/SHA256SUMS)[:12] %r" % (info.get("bundle_id"), actual_bid))
    if config is not None:
        cfg = read_config_identity(Path(config)) if isinstance(config, (str, Path)) else config
        if info.get("seq") != cfg.get("seq"):
            problems.append("seq does not match Config.APP_SEQ: %r != %r" % (info.get("seq"), cfg.get("seq")))
        if info.get("version") != cfg.get("version"):
            problems.append("version does not match Config.APP_VERSION: %r != %r" % (info.get("version"), cfg.get("version")))
        if info.get("label") != cfg.get("label"):
            problems.append("label does not match Config.APP_BUILD: %r != %r" % (info.get("label"), cfg.get("label")))
    if version:
        problems.extend(flight_version_problems(version, seq, build, label,
                                                allow_published=allow_published))
    if previous_json is not None:
        prev = previous_json
        if isinstance(prev, (str, Path)):
            try:
                prev = json.loads(Path(prev).read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                problems.append("cannot read previous update json: %s" % e)
                prev = None
        if isinstance(prev, dict):
            try:
                pseq = int(prev.get("seq"))
            except (TypeError, ValueError):
                problems.append("previous update json has invalid seq")
                pseq = None
            if pseq is not None and seq is not None and seq <= pseq:
                problems.append("seq %d is not greater than previous update seq %d" % (seq, pseq))
        elif prev is not None:
            problems.append("previous update json is not a JSON object")
    warning = flight_published_warning(version, pub)
    if warning:
        print(warning)
    if problems:
        print("VERIFY UPDATE JSON FAILED: " + str(p))
        for x in problems:
            print("  - " + x)
        return 1
    print("VERIFY UPDATE JSON OK: %s — build %s seq %s" % (p, info.get("build"), info.get("seq")))
    return 0

def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Build (or verify) the portable Tern TV beta zips: full (with the gate3a-mpv bundle) and lean.",
        epilog=("AUDIT-7 U4 payload rule: docs/ is never shipped; README.md only when <= %d bytes; "
                "INSTALL.txt must be <= %d lines. --verify enforces all three." % (
                    README_MAX_BYTES, INSTALL_MAX_LINES)),
    )
    p.add_argument("build_id", nargs="?", metavar="BUILD_ID",
                   help="explicit build id; overrides env %s (default: UTC timestamp)" % BUILD_ID_ENV)
    p.add_argument("--build-id", dest="build_id_opt", metavar="ID",
                   help="explicit build id (alternative to the positional form)")
    p.add_argument("--out-dir", default=None, metavar="DIR",
                   help="output directory (default: %s)" % OUT_DIR)
    p.add_argument("--variant", choices=VARIANT_CHOICES, default=DEFAULT_VARIANT,
                   help="release variant(s) to build: full, lean or both (default: both)")
    p.add_argument("--dry-run", action="store_true",
                   help="validate payload and show the chosen id/path without writing")
    p.add_argument("--cut", action="store_true",
                   help="cut a new flight version: pick next_flight(), append release/cuts.txt, "
                        "write APP_VERSION/APP_BUILD/APP_SEQ in src/config.lua, then build as tern-tv-<version>")
    p.add_argument("--update-json", action="store_true",
                   help="after building both variants, write <out-dir>/tern-update.json (schema 1)")
    p.add_argument("--update-json-out", metavar="PATH", default=None,
                   help="path for the --update-json file (default: <out-dir>/tern-update.json)")
    p.add_argument("--note-zh", action="append", default=[], metavar="TEXT",
                   help="release-note line for tern-update.json notes_zh (repeatable)")
    p.add_argument("--min-seq", type=int, default=None, metavar="N",
                   help="tern-update.json min_seq (default: %d or TERN_MIN_SEQ)" % UPDATE_MIN_SEQ)
    p.add_argument("--published", default=None, metavar="UTC",
                   help="published timestamp for tern-update.json (default: now UTC)")
    p.add_argument("--verify", metavar="ZIP_OR_JSON",
                   help="verify an existing release zip (or tern-update.json) instead of building; "
                        "also rejects docs/ entries and oversized README.md/INSTALL.txt (AUDIT-7 U4)")
    p.add_argument("--verify-update-json", metavar="JSON", default=None,
                   help="verify a tern-update.json (sizes/hashes/URLs/bundle_id)")
    p.add_argument("--previous-update-json", metavar="JSON", default=None,
                   help="previous tern-update.json for the seq-greater-than check")
    p.add_argument("--no-config-check", action="store_true",
                   help="skip the VERSION-vs-src/config.lua check for --verify")
    p.add_argument("--check-config", action="store_true",
                   help="require --verify-update-json to match the current src/config.lua")
    p.add_argument("--allow-published", action="store_true",
                   help="re-verify an already tagged/published flight release (skip tag duplicate and exclude its own tag)")
    p.add_argument("--pre-tag", nargs="?", const="HEAD", default=None, metavar="REF",
                   help="AUDIT-11 Y1: validate REF (default HEAD) before tagging: Config/cuts/"
                        "tern-update.json agree with the last cut, no uncommitted cut files, "
                        "and v<version> does not point at another commit")
    args = p.parse_args(argv)
    if args.build_id and args.build_id_opt:
        p.error("give BUILD_ID either positionally or with --build-id, not both")
    if args.pre_tag is not None:
        if (args.cut or args.verify or args.verify_update_json or args.build_id or args.build_id_opt):
            p.error("--pre-tag cannot be combined with build/cut/verify options")
    if args.cut:
        if args.build_id or args.build_id_opt:
            p.error("--cut chooses the version and build id; do not pass BUILD_ID/--build-id")
        if args.verify or args.verify_update_json:
            p.error("--cut cannot be combined with --verify/--verify-update-json")
        if os.environ.get(BUILD_ID_ENV, "").strip():
            p.error("--cut chooses the version; unset %s" % BUILD_ID_ENV)
    return args


def main(argv=None) -> int:
    args = parse_args(argv)
    out_dir = Path(args.out_dir) if args.out_dir else None
    if args.pre_tag is not None:
        return pre_tag_check(args.pre_tag)
    if args.cut:
        return cut_release(out_dir, variant=args.variant, dry_run=args.dry_run,
                           update_json=args.update_json, update_json_out=args.update_json_out,
                           notes_zh=args.note_zh, min_seq=args.min_seq, published=args.published)
    if args.verify_update_json or (args.verify and str(args.verify).lower().endswith(".json")):
        jpath = args.verify_update_json or args.verify
        cfg = read_config_identity() if args.check_config else None
        return verify_update_json(Path(jpath), out_dir=out_dir, config=cfg,
                                  previous_json=args.previous_update_json,
                                  allow_published=args.allow_published)
    if args.verify:
        return verify_release(Path(args.verify),
                              check_config=(False if args.no_config_check else None),
                              previous_json=args.previous_update_json,
                              allow_published=args.allow_published)
    cli_id = args.build_id_opt or args.build_id
    requested = requested_build_id(cli_id, os.environ.get(BUILD_ID_ENV))
    return build_release(requested, out_dir or OUT_DIR, dry_run=args.dry_run, variant=args.variant,
                         update_json=args.update_json, update_json_out=args.update_json_out,
                         notes_zh=args.note_zh, min_seq=args.min_seq, published=args.published)


if __name__ == "__main__":
    raise SystemExit(main())

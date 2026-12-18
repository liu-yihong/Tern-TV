#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the portable Tern TV beta zips (full and lean) from src/assets/deploy + docs.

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
import zipfile
from datetime import datetime, timezone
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
# Licence texts that only cover components inside the gate3a-mpv bundle: lean
# omits them, while font / pypinyin / GPL-2.0 / Tern TV licence texts stay.
BUNDLE_ONLY_LICENSE_PREFIXES = ("MPP-", "libdrm-", "libdisplay-info-")
# AUDIT-5 L: assets/SOURCE.txt -> ports/tern-tv/SOURCE.txt, with its six
# placeholders filled per artifact at build time (see render_source_text).
SOURCE_ARC = "ports/tern-tv/SOURCE.txt"
SOURCE_GPL_FULL = ("mpv, FFmpeg, libplacebo, libdrm, libdisplay-info, LuaJIT and "
                   "the Ubuntu runtime libraries in gate3a-mpv/lib (see THIRD_PARTY.md)")
SOURCE_GPL_LEAN = "none — the lean zip ships no third-party GPL/LGPL binaries"
SOURCE_DEFAULT_URL = "（本版本尚未随附源码包）"
SOURCE_DEFAULT_SHA256 = "（尚未提供）"
SOURCE_DEFAULT_CONTACT = "Tern TV 维护者（见仓库提交记录）"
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
# Per-variant lists (AUDIT-5 F2): full also needs the hardware-decode bundle.
REQUIRED_ARCS = {
    "full": _BASE_REQUIRED_ARCS + _FULL_REQUIRED_ARCS,
    "lean": _BASE_REQUIRED_ARCS,
}
EXEC_ARCS = {
    "full": _BASE_EXEC_ARCS + _FULL_EXEC_ARCS,
    "lean": _BASE_EXEC_ARCS,
}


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
    # AUDIT-5 L1 option A: gptokeyb is not shipped in either variant.
    items += [
        (ROOT / "fonts.conf", "ports/tern-tv/fonts.conf"),
        (ROOT / "deploy" / "tern.gptk", "ports/tern-tv/tern.gptk"),
        (ROOT / "deploy" / "fallback.conf", "ports/tern-tv/fallback.conf"),
        (ROOT / "deploy" / "update_sources.sh", "ports/tern-tv/update_sources.sh"),
        (ROOT / "deploy" / "tern-tv.sh", "ports_scripts/tern-tv.sh"),
        (ROOT / "deploy" / "tern-tv.png", "ports_scripts/images/tern-tv.png"),
        (ROOT / "deploy" / "gamelist-entry.xml", "gamelist-entry.xml"),
        (ROOT / "deploy" / "INSTALL.txt", "INSTALL.txt"),
        (ROOT / "THIRD_PARTY.md", "THIRD_PARTY.md"),
        (ROOT / "THIRD_PARTY.md", "ports/tern-tv/THIRD_PARTY.md"),
    ]
    for p in sorted((ROOT / "deploy" / "icons").glob("*.png")):
        items.append((p, "ports/tern-tv/icons/" + p.name))
    for p in sorted((ROOT / "docs").glob("*.md")):
        items.append((p, "docs/" + p.name))
    items.append((ROOT / "README.md", "README.md"))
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


def fill_variant_blobs(blobs, build_id: str, variant: str):
    """Render SOURCE.txt per artifact; other blobs are returned unchanged."""
    out = []
    for p, arc, data in blobs:
        if arc == SOURCE_ARC:
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError as e:
                raise SystemExit("SOURCE.txt is not valid UTF-8: %s" % e)
            data = render_source_text(text, build_id, variant).encode("utf-8")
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
                  dry_run: bool = False, variant: str = DEFAULT_VARIANT) -> int:
    out_dir = Path(out_dir)
    variants = variants_for(variant)
    prepared = []
    for v in variants:
        items = payload(v)
        missing = [str(p) for p, _ in items if not p.is_file()]
        if missing:
            raise SystemExit("missing files: " + ", ".join(missing))
        blobs = [(p, arc, payload_bytes(p, arc)) for p, arc in items]
        prepared.append((v, blobs))

    if dry_run:
        bid, dests = next_destinations(out_dir, requested, variants)
        print("DRY-RUN build id: " + bid)
        for (v, dest), (_, blobs) in zip(dests, prepared):
            blobs = fill_variant_blobs(blobs, bid, v)
            total = sum(len(data) for _, _, data in blobs)
            print("DRY-RUN variant: " + v)
            print("DRY-RUN zip: " + str(dest))
            print("DRY-RUN payload: %d files, %d bytes" % (len(blobs), total))
        excl = excluded_bundle_paths()
        print("DRY-RUN excluded from gate3a-mpv: " + (", ".join(excl) if excl else "none"))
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
            blobs = fill_variant_blobs(blobs, bid, v)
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
        rc = verify_release(dest)
        if rc != 0:
            raise SystemExit(rc)
    return 0


def verify_release(zip_path: Path | str) -> int:
    """Verify manifest completeness, variant rules, payload hygiene and bundle SHA256SUMS."""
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
        for req in REQUIRED_ARCS[variant]:
            if req not in names:
                problems.append("missing required payload file: " + req)
        for arc in EXEC_ARCS[variant]:
            if arc in names:
                info = zf.getinfo(arc)
                if not ((info.external_attr >> 16) & 0o111):
                    problems.append("not marked executable: " + arc)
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


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Build (or verify) the portable Tern TV beta zips: full (with the gate3a-mpv bundle) and lean.",
    )
    p.add_argument("build_id", nargs="?", metavar="BUILD_ID",
                   help="explicit build id; overrides env %s (default: UTC timestamp)" % BUILD_ID_ENV)
    p.add_argument("--build-id", dest="build_id_opt", metavar="ID",
                   help="explicit build id (alternative to the positional form)")
    p.add_argument("--out-dir", default=str(OUT_DIR), metavar="DIR",
                   help="output directory (default: %s)" % OUT_DIR)
    p.add_argument("--variant", choices=VARIANT_CHOICES, default=DEFAULT_VARIANT,
                   help="release variant(s) to build: full, lean or both (default: both)")
    p.add_argument("--dry-run", action="store_true",
                   help="validate payload and show the chosen id/path without writing")
    p.add_argument("--verify", metavar="ZIP",
                   help="verify an existing release zip instead of building")
    args = p.parse_args(argv)
    if args.build_id and args.build_id_opt:
        p.error("give BUILD_ID either positionally or with --build-id, not both")
    return args


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.verify:
        return verify_release(Path(args.verify))
    cli_id = args.build_id_opt or args.build_id
    requested = requested_build_id(cli_id, os.environ.get(BUILD_ID_ENV))
    return build_release(requested, Path(args.out_dir), dry_run=args.dry_run, variant=args.variant)


if __name__ == "__main__":
    raise SystemExit(main())

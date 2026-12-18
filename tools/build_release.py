#!/usr/bin/env python3
"""Build the portable Tern TV beta zip from src/assets/deploy + docs.

Audit F22 / F14 fixes:
  * Build id is dynamic: positional BUILD_ID, --build-id, or env TERN_BUILD_ID,
    else a UTC timestamp tern-tv-beta-YYYYMMDD-HHMMSS. An explicitly requested
    id is never allowed to overwrite an existing zip; automatic ids get a -2,
    -3, ... suffix. The zip is opened with exclusive create ('xb'), so a repeated
    or concurrent build cannot clobber a published artifact. A sidecar
    <id>.zip.sha256 is written alongside it.
  * gate3a-mpv/samples, gate3a-mpv/run_mpv_probe.sh and any other test-video /
    probe / smoke / test-video script are excluded from the payload; the
    bundle's SHA256SUMS is filtered to match the shipped files.
  * fallback.conf, THIRD_PARTY.md (root and app dir), GPL-2.0.txt for gptokeyb,
    and all bundled fonts / licence texts are shipped. manifest.json
    and manifest.sha256 cover every payload file.

Usage:
  python tools/build_release.py [BUILD_ID] [--build-id ID] [--out-dir DIR] [--dry-run]
  python tools/build_release.py --verify release/tern-tv-beta-YYYYMMDD-HHMMSS.zip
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

BUNDLE_SRC = ROOT / "github-build" / "artifact-gate3a" / "gate3a-mpv"
BUNDLE_ARC = "ports/tern-tv/gate3a-mpv"
TEST_VIDEO_SUFFIXES = {
    ".h264", ".h265", ".hevc", ".264", ".265", ".mp4", ".mkv", ".ts",
    ".m2ts", ".flv", ".avi", ".mov", ".webm", ".mpg", ".mpeg", ".m4v", ".wmv",
}
SCRIPT_SUFFIXES = {".sh", ".py", ".bat", ".cmd", ".ps1"}
PROBE_SCRIPT_RE = re.compile(r"(probe|smoke|sample|test[-_]?video)", re.IGNORECASE)

# Files that must be present in a release zip (checked by --verify).
REQUIRED_ARCS = (
    "ports_scripts/tern-tv.sh",
    "ports_scripts/images/tern-tv.png",
    "ports/tern-tv/fallback.conf",
    "ports/tern-tv/THIRD_PARTY.md",
    "THIRD_PARTY.md",
    "ports/tern-tv/licenses/GPL-2.0.txt",
    "ports/tern-tv/update_sources.sh",
    "ports/tern-tv/tern.gptk",
    "ports/tern-tv/bin/gptokeyb",
    "ports/tern-tv/gate3a-mpv/bin/mpv",
    "ports/tern-tv/gate3a-mpv/BUILD_INFO.txt",
    "INSTALL.txt",
)
EXEC_ARCS = (
    "ports_scripts/tern-tv.sh",
    "ports/tern-tv/update_sources.sh",
    "ports/tern-tv/bin/gptokeyb",
    "ports/tern-tv/gate3a-mpv/bin/mpv",
    "ports/tern-tv/gate3a-mpv/bin/ffmpeg",
    "ports/tern-tv/gate3a-mpv/bin/ffprobe",
)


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


def payload():
    """Return [(source_path, arcname), ...] for every file in the release."""
    items = []
    for p in sorted((ROOT / "src").glob("*.lua")):
        items.append((p, "ports/tern-tv/src/" + p.name))
    for p in sorted((ROOT / "assets" / "fonts").glob("*")):
        if p.is_file():
            items.append((p, "ports/tern-tv/fonts/" + p.name))
    for p in sorted((ROOT / "assets" / "licenses").glob("*")):
        if p.is_file():
            items.append((p, "ports/tern-tv/licenses/" + p.name))
    items.append((ROOT / "assets" / "bin" / "gptokeyb", "ports/tern-tv/bin/gptokeyb"))
    # gptokeyb is GPL-2.0-or-later: ship the canonical GPLv2 text beside it.
    items.append((BUNDLE_SRC / "licenses" / "COPYING.GPLv2", "ports/tern-tv/licenses/GPL-2.0.txt"))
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
    if not BUNDLE_SRC.is_dir():
        raise SystemExit("missing Gate3a bundle: " + str(BUNDLE_SRC))
    for p in sorted(BUNDLE_SRC.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(BUNDLE_SRC).as_posix()
        if bundle_excluded(rel):
            continue
        items.append((p, BUNDLE_ARC + "/" + rel))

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


def is_executable(arc: str) -> bool:
    return (
        arc.endswith(".sh")
        or arc == "ports/tern-tv/bin/gptokeyb"
        or arc.startswith(BUNDLE_ARC + "/bin/")
    )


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


def next_destination(out_dir: Path, requested: str | None) -> tuple[str, Path]:
    """Pick a free <id>.zip path. Explicit ids must not exist; auto ids bump."""
    if requested is not None:
        dest = out_dir / (requested + ".zip")
        sidecar = out_dir / (requested + ".zip.sha256")
        if dest.exists() or sidecar.exists():
            raise SystemExit("refusing to overwrite existing release: " + str(dest))
        return requested, dest
    base = make_build_id()
    n = 1
    while True:
        bid = base if n == 1 else "%s-%d" % (base, n)
        dest = out_dir / (bid + ".zip")
        sidecar = out_dir / (bid + ".zip.sha256")
        if not dest.exists() and not sidecar.exists():
            return bid, dest
        n += 1


def build_release(requested: str | None = None, out_dir: Path | str = OUT_DIR,
                  dry_run: bool = False) -> int:
    out_dir = Path(out_dir)
    items = payload()
    missing = [str(p) for p, _ in items if not p.is_file()]
    if missing:
        raise SystemExit("missing files: " + ", ".join(missing))
    blobs = [(p, arc, payload_bytes(p, arc)) for p, arc in items]

    if dry_run:
        bid, dest = next_destination(out_dir, requested)
        total = sum(len(data) for _, _, data in blobs)
        print("DRY-RUN build id: " + bid)
        print("DRY-RUN zip: " + str(dest))
        print("DRY-RUN payload: %d files, %d bytes" % (len(blobs), total))
        excl = excluded_bundle_paths()
        print("DRY-RUN excluded from gate3a-mpv: " + (", ".join(excl) if excl else "none"))
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    created = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    while True:
        bid, dest = next_destination(out_dir, requested)
        sidecar = dest.with_name(dest.name + ".sha256")
        try:
            fh = open(dest, "xb")
        except FileExistsError:
            if requested is not None:
                raise SystemExit("refusing to overwrite existing release: " + str(dest))
            continue  # an automatic id collided in a race; next suffix
        break

    manifest = {"build": bid, "created_utc": created, "files": []}
    sidecar_created = False
    try:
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
            sf.write("%s  %s\n" % (sha, dest.name))
            sidecar_created = True
    except BaseException:
        # Only remove artifacts this build just created (never a pre-existing file).
        try:
            dest.unlink()
        except OSError:
            pass
        if sidecar_created:
            try:
                sidecar.unlink()
            except OSError:
                pass
        raise

    print("built %s — %d payload files, %d bytes" % (dest, len(blobs), dest.stat().st_size))
    print("build id " + bid)
    print("sha256 " + sha)
    rc = verify_release(dest)
    if rc != 0:
        raise SystemExit(rc)
    return 0


def verify_release(zip_path: Path | str) -> int:
    """Verify manifest completeness, payload hygiene and bundle SHA256SUMS."""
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
        stem = zip_path.name[:-4] if zip_path.name.endswith(".zip") else zip_path.stem
        if manifest.get("build") != stem:
            problems.append("manifest build %r does not match zip name %r" % (manifest.get("build"), stem))
        for n in names:
            reason = arc_exclusion_reason(n)
            if reason is not None:
                problems.append("excluded content shipped: %s (%s)" % (n, reason))
        for req in REQUIRED_ARCS:
            if req not in names:
                problems.append("missing required payload file: " + req)
        for arc in EXEC_ARCS:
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
    print("VERIFY OK: %s — %d payload files, build %s" % (zip_path, len(files), manifest.get("build")))
    print("sha256 " + sha256_file(zip_path))
    return 0


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Build (or verify) the portable Tern TV beta zip.",
    )
    p.add_argument("build_id", nargs="?", metavar="BUILD_ID",
                   help="explicit build id; overrides env %s (default: UTC timestamp)" % BUILD_ID_ENV)
    p.add_argument("--build-id", dest="build_id_opt", metavar="ID",
                   help="explicit build id (alternative to the positional form)")
    p.add_argument("--out-dir", default=str(OUT_DIR), metavar="DIR",
                   help="output directory (default: %s)" % OUT_DIR)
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
    return build_release(requested, Path(args.out_dir), dry_run=args.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())

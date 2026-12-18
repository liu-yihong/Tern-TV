#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Add the GPL-3.0-or-later SPDX header to Tern TV's own source files (AUDIT-5 L).

Tern TV's own code is licensed GPL-3.0-or-later (see LICENSE and THIRD_PARTY.md
section 0). This helper prepends the SPDX identifier to every project-owned
source file that does not have one yet. It is idempotent: files that already
carry an SPDX-License-Identifier line are left untouched.

Usage (from anywhere; paths are relative to the tern-tv repo root):

    python tools/add_spdx_headers.py             # add missing headers in place
    python tools/add_spdx_headers.py --check     # report only; exit 1 if any missing
    python tools/add_spdx_headers.py --dry-run   # show what would change, write nothing
    python tools/add_spdx_headers.py --list      # list the covered files and exit

Covered (project-owned code only):

  * src/*.lua, EXCEPT the generated glyph atlases src/glyphs_*.lua and
    src/pinyin_data.lua. Those keep their source licences: SIL OFL 1.1 for
    the glyph atlases and MIT for the pinyin data (THIRD_PARTY.md sections 3-4).
  * tools/*.py (including this script)
  * tests/*.py (top level only; snapshots under tests/baseline/ are not touched)
  * deploy/*.sh and deploy/*.py
  * github-build/scripts/*.sh, *.py, *.lua (the build/patch scripts; they are
    distributed in the release source archive and are Tern TV's own code)

Not covered: docs, README, notes, config/text files (tern.gptk, fallback.conf,
INSTALL.txt, gamelist-entry.xml), mascot art and icons, third-party data, and
the ad-hoc probe scripts under spike/.

The comment prefix follows the file type: '-- ' for Lua, '# ' for Python and
shell. A leading shebang line stays first; the SPDX line is inserted after it.
Line endings and a final newline are preserved.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPDX_LINE = "SPDX-License-Identifier: GPL-3.0-or-later"
PREFIX = {".lua": "-- ", ".py": "# ", ".sh": "# "}

# Globs relative to the repo root. Non-recursive on purpose: tests/.tmp, tests/
# baseline snapshots, spike/ probes and build caches must not be touched.
COVERED_GLOBS = (
    "src/*.lua",
    "tools/*.py",
    "tests/*.py",
    "deploy/*.sh",
    "deploy/*.py",
    "github-build/scripts/*.sh",
    "github-build/scripts/*.py",
    "github-build/scripts/*.lua",
)
GENERATED_EXCLUDES = ("src/glyphs_fallback.lua", "src/glyphs_unifont.lua",
                      "src/glyphs_fusion.lua", "src/pinyin_data.lua")


def covered_files(root: Path = ROOT) -> list[Path]:
    """Return the project-owned source files that should carry the SPDX line."""
    files: list[Path] = []
    for pattern in COVERED_GLOBS:
        for p in sorted(root.glob(pattern)):
            if not p.is_file():
                continue
            rel = p.relative_to(root).as_posix()
            if rel.startswith("src/glyphs_") or rel in GENERATED_EXCLUDES:
                continue
            files.append(p)
    return files


def has_spdx(text: str) -> bool:
    """True if the file's leading comment block already names an SPDX licence."""
    for line in text.splitlines()[:8]:
        stripped = line.strip()
        if stripped.startswith("#!") or stripped in ("", "--", "#"):
            continue
        if stripped.startswith("--"):
            stripped = stripped[2:].strip()
        elif stripped.startswith("#"):
            stripped = stripped[1:].strip()
        else:
            return False
        if "SPDX-License-Identifier" in stripped:
            return True
    return False


def add_header(text: str, path: Path) -> str:
    """Return text with the SPDX comment line inserted after a shebang, if any."""
    ext = path.suffix.lower()
    if ext not in PREFIX:
        raise ValueError(f"no comment syntax for {path}")
    header = PREFIX[ext] + SPDX_LINE
    newline = "\r\n" if "\r\n" in text else "\n"
    had_final_newline = text.endswith(("\n", "\r"))
    lines = text.splitlines()
    if lines and lines[0].startswith("#!"):
        out = [lines[0], header] + lines[1:]
    else:
        out = [header] + lines
    result = newline.join(out)
    if had_final_newline or not lines:
        result += newline
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Add the GPL-3.0-or-later SPDX header to Tern TV's own source files.")
    parser.add_argument("--root", default=str(ROOT), metavar="DIR",
                        help="tern-tv repo root (default: parent of tools/)")
    parser.add_argument("--check", action="store_true",
                        help="report files missing the SPDX line; exit 1 if any")
    parser.add_argument("--dry-run", action="store_true",
                        help="show what would change without writing")
    parser.add_argument("--list", action="store_true",
                        help="list the covered files and exit")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    files = covered_files(root)
    if args.list:
        for p in files:
            print(p.relative_to(root).as_posix())
        print(f"{len(files)} covered files")
        return 0
    missing = []
    for p in files:
        text = p.read_bytes().decode("utf-8")
        if has_spdx(text):
            continue
        missing.append(p)
        if not args.check and not args.dry_run:
            p.write_bytes(add_header(text, p).encode("utf-8"))
    rels = [p.relative_to(root).as_posix() for p in missing]
    if args.check:
        if rels:
            print(f"MISSING SPDX header in {len(rels)} of {len(files)} covered files:")
            for rel in rels:
                print("  " + rel)
            return 1
        print(f"OK: all {len(files)} covered files carry an SPDX-License-Identifier")
        return 0
    verb = "would add" if args.dry_run else "added"
    for rel in rels:
        print(f"{verb} SPDX header: {rel}")
    print(f"{verb} {len(rels)} of {len(files)} covered files; {len(files) - len(rels)} already had one")
    return 0


if __name__ == "__main__":
    sys.exit(main())

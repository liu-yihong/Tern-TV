#!/usr/bin/env bash
# Tern TV — collect licence texts (and optionally sources) for the distro
# libraries copied into the hardware-decode bundle.
#
# Run it on the SAME build host/runner that produced the bundle (Ubuntu 22.04
# aarch64 in github-build), right after gate3a_make_bundle.sh, while the
# packages the libraries came from are still installed:
#
#   collect_runtime_licenses.sh <bundle_dir> [--sources <dir>]
#
# For every file in <bundle_dir>/lib it:
#   * finds the host copy and the Debian/Ubuntu package that owns it (dpkg -S),
#   * copies /usr/share/doc/<package>/copyright to
#     <bundle_dir>/licenses/runtime/<package>.copyright (DEP-5 or free text),
#   * writes <bundle_dir>/licenses/runtime/LIBRARIES.tsv with
#     file, package, version, source package, the first License: field of the
#     copyright file (a hint only: read the file), and whether the bundled copy
#     is byte-identical to the host copy.
# Libraries no package owns are the ones the gate scripts built from source
# (FFmpeg, mpv, MPP, RGA, libplacebo, libdrm, libdisplay-info, LuaJIT); they are
# listed as "built-from-source" and stay covered by THIRD_PARTY.md section 2.
#
# --sources <dir>: also download the exact source package of every library
# (apt-get source --download-only <src>=<version>) into <dir>, for the
# release's companion source archive.  Needs deb-src entries in apt sources.
#
# Exit status: 0 = every packaged library has a copyright file;
#              1 = usage error; 2 = some library unresolved or text missing.
set -euo pipefail

BUNDLE="${1:-}"; shift || true
SRC_DIR=""
while [ $# -gt 0 ]; do
  case "$1" in
    --sources) SRC_DIR="${2:?--sources needs a directory}"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 1 ;;
  esac
done
[ -n "$BUNDLE" ] && [ -d "$BUNDLE/lib" ] || { echo "usage: $0 <bundle_dir> [--sources <dir>]" >&2; exit 1; }

OUT="$BUNDLE/licenses/runtime"
mkdir -p "$OUT"
TSV="$OUT/LIBRARIES.tsv"
printf 'file\tpackage\tversion\tsource_package\tfirst_license_field\thost_copy_matches\n' > "$TSV"

TRIPLET="$(dpkg-architecture -qDEB_HOST_MULTIARCH 2>/dev/null || gcc -print-multiarch 2>/dev/null || echo aarch64-linux-gnu)"
SEARCH_DIRS="/lib/$TRIPLET /usr/lib/$TRIPLET /lib /usr/lib /usr/local/lib"

missing=0
declare -A SRC_SEEN=()

for f in "$BUNDLE"/lib/*; do
  [ -f "$f" ] || continue
  name="$(basename "$f")"
  host=""
  for d in $SEARCH_DIRS; do
    if [ -e "$d/$name" ]; then host="$d/$name"; break; fi
  done
  pkg=""
  if [ -n "$host" ]; then
    for p in "$(readlink -f "$host")" "$host"; do
      # Skip "diversion by/from" lines; keep "<package>[:arch]: <path>".
      pkg="$(dpkg -S "$p" 2>/dev/null | grep -v 'diversion' | head -n1 | cut -d: -f1 || true)"
      [ -n "$pkg" ] && break
    done
  fi
  if [ -z "$pkg" ]; then
    printf '%s\tbuilt-from-source\t-\t-\tsee THIRD_PARTY.md section 2\t-\n' "$name" >> "$TSV"
    continue
  fi
  ver="$(dpkg-query -W -f='${Version}' "$pkg" 2>/dev/null || echo '?')"
  srcpkg="$(dpkg-query -W -f='${source:Package}' "$pkg" 2>/dev/null || echo "$pkg")"
  srcver="$(dpkg-query -W -f='${source:Version}' "$pkg" 2>/dev/null || echo "$ver")"
  same="no"
  if [ "$(sha256sum < "$f" | cut -d' ' -f1)" = "$(sha256sum < "$(readlink -f "$host")" | cut -d' ' -f1)" ]; then same="yes"; fi
  copyright="/usr/share/doc/$pkg/copyright"
  # Some -dev/-common splits keep the text under the source package's doc dir.
  [ -f "$copyright" ] || copyright="/usr/share/doc/$srcpkg/copyright"
  if [ -f "$copyright" ]; then
    cp -f "$copyright" "$OUT/$pkg.copyright"
    lic="$(grep -m1 -E '^License:' "$copyright" | sed 's/^License:[[:space:]]*//' || true)"
    [ -n "$lic" ] || lic="free-text, see $pkg.copyright"
  else
    lic="MISSING copyright file"; missing=$((missing + 1))
  fi
  printf '%s\t%s\t%s\t%s=%s\t%s\t%s\n' "$name" "$pkg" "$ver" "$srcpkg" "$srcver" "$lic" "$same" >> "$TSV"
  SRC_SEEN["$srcpkg=$srcver"]=1
done

if [ -n "$SRC_DIR" ]; then
  mkdir -p "$SRC_DIR"
  for s in "${!SRC_SEEN[@]}"; do
    ( cd "$SRC_DIR" && apt-get source --download-only "$s" >/dev/null 2>&1 ) \
      || { echo "WARN: could not fetch source $s" >&2; missing=$((missing + 1)); }
  done
fi

total=$(($(wc -l < "$TSV") - 1))
built=$(grep -c $'\tbuilt-from-source\t' "$TSV" || true)
echo "libraries: $total  packaged: $((total - built))  built-from-source: $built  problems: $missing"
echo "wrote $TSV and $(ls "$OUT"/*.copyright 2>/dev/null | wc -l) copyright files"
[ "$missing" -eq 0 ] || exit 2

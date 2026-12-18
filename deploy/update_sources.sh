#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Tern TV — IPTV source updater.
# Fetches the managed playlists into /storage/roms/TV atomically.
# Any failed download/validation leaves the existing target file untouched.
#
# Usage: update_sources.sh [progress_file] [cancel_file] [pid_file]
#   Positional args override the env vars TERN_UPDATE_PROGRESS_FILE,
#   TERN_UPDATE_CANCEL_FILE and TERN_UPDATE_PID_FILE. An explicit empty
#   positional arg disables that channel.
#
# Sources: the eight built-in playlists below, then link sources recorded by the
#   app as `name<TAB>url` in ${TERN_HOME:-$HOME}/sources_links.txt
#   (TERN_LINKS_FILE overrides the path; if TERN_HOME is unset and $HOME has no
#   links file, the script's own directory is tried).  Each valid link is
#   fetched into $TV/$name and counted in TOTAL after the built-ins.  Links
#   never replace a built-in name or each other.  Malformed, unsafe or
#   duplicate records are skipped with a WARN line on stderr.
#
# stdout: OK <name> <bytes> bytes
#         FAIL <name> <reason> (kept existing)
#         SUMMARY ok=<n> fail=<m> total=<t>      normal completion; exit = fail count
#         CANCELLED ok=<n> fail=<m> total=<t>    cancel file or INT/TERM/HUP; exit 130
#         total = 8 built-ins + valid link records (old parsers may ignore it)
# stderr: WARN links: <reason>       one skipped links-file record
#
# Progress file (truncated at start, then appended):
#         PROGRESS 0 <total> starting
#         PROGRESS i <total> <name>          immediately before source i starts
#         PROGRESS i <total> <name> ok|fail  after the OK/FAIL line for source i
#
# Cancel file: its existence cancels the run (contents are ignored). The caller
# creates it and should remove any stale copy before a new run; this script
# never deletes the cancel file. It is checked before going online, before each
# source, after each download and every ~0.2 s while curl/wget runs.
#
# PID file: holds this shell's PID ($$). Killing it with TERM/INT/HUP triggers
# the same cleanup + CANCELLED line; SIGKILL cannot be trapped, so prefer the
# cancel file. The PID file is removed on every normal/cancelled exit.
#
# Download rule (F9): curl first; wget only when curl exits non-zero. Any
# non-zero exit from the command actually used rejects the download: partial
# data is never validated into success. Validation + atomic mv otherwise
# unchanged.
TV="${TERN_TV_DIR:-/storage/roms/TV}"
BUILTIN_TOTAL=8
TOTAL=$BUILTIN_TOTAL
OK=0
FAIL=0
INDEX=0
DL_PID=""
TMPDIR=""
PID_FILE=""
PROGRESS_FILE=""
CANCEL_FILE=""
TAB=$(printf '\t')
SCRIPT_DIR=$(CDPATH= cd "$(dirname "$0")" 2>/dev/null && pwd) || SCRIPT_DIR="."
BUILTIN_NAMES=" guovin_api.m3u guovin_full.m3u yuechan_gntv.m3u yuechan_hunan.m3u iptvorg_zho.m3u iptvorg_hk.m3u iptvorg_tw.m3u iptvorg_us.m3u "
LINKS_COUNT=0
LINKS_NORMALIZED=""

if [ "$#" -ge 1 ]; then PROGRESS_FILE="$1"; else PROGRESS_FILE="${TERN_UPDATE_PROGRESS_FILE:-}"; fi
if [ "$#" -ge 2 ]; then CANCEL_FILE="$2"; else CANCEL_FILE="${TERN_UPDATE_CANCEL_FILE:-}"; fi
if [ "$#" -ge 3 ]; then PID_FILE="$3"; else PID_FILE="${TERN_UPDATE_PID_FILE:-}"; fi

# AUDIT-5 S2: links file = the app's Config.HOME (TERN_HOME) when available;
# fall back to $HOME (tests/manual shell use) and then the script directory.
links_home="${TERN_HOME:-$HOME}"
if [ ! -f "$links_home/sources_links.txt" ]; then
  if [ -n "${HOME:-}" ] && [ -f "$HOME/sources_links.txt" ]; then links_home="$HOME";
  elif [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/sources_links.txt" ]; then links_home="$SCRIPT_DIR"; fi
fi
LINKS_FILE="${TERN_LINKS_FILE:-$links_home/sources_links.txt}"

progress() {
  [ -n "$PROGRESS_FILE" ] || return 0
  printf '%s\n' "$*" >> "$PROGRESS_FILE" 2>/dev/null || true
}

warn_links() {
  printf 'WARN links: %s\n' "$*" >&2
}

# Safe link-source file name: no '/', no tab/newline, no '..', not hidden or
# option-like, only [A-Za-z0-9._-], max 120 chars, and .m3u/.m3u8/.txt.
valid_link_name() {
  vname="$1"
  [ -n "$vname" ] || return 1
  [ "${#vname}" -le 120 ] || return 1
  case "$vname" in
    .*|-*|*[!A-Za-z0-9._-]*) return 1 ;;
    *..*) return 1 ;;
  esac
  vlower=$(printf '%s' "$vname" | tr 'A-Z' 'a-z')
  case "$vlower" in
    *.m3u|*.m3u8|*.txt) return 0 ;;
  esac
  return 1
}

# Validate the links file once, build the normalized fetch list and count the
# valid records so TOTAL/PROGRESS can include links from the first line.
collect_links() {
  LINKS_COUNT=0
  LINKS_NORMALIZED=""
  SEEN_NAMES="|"
  SEEN_URLS='
'
  [ -f "$LINKS_FILE" ] || return 0
  cr=$(printf '\r')
  lineno=0
  while IFS= read -r raw || [ -n "$raw" ]; do
    lineno=$((lineno + 1))
    line=${raw%"$cr"}
    [ -n "$line" ] || continue
    case "$line" in
      *"$TAB"*) ;;
      *) warn_links "line $lineno: missing tab; skipped"; continue ;;
    esac
    lname=${line%%"$TAB"*}
    lurl=${line#*"$TAB"}
    case "$lurl" in
      *"$TAB"*) warn_links "line $lineno: extra tab in URL; skipped"; continue ;;
    esac
    if ! valid_link_name "$lname"; then
      warn_links "line $lineno: unsafe link-source name; skipped"
      continue
    fi
    llower=$(printf '%s' "$lname" | tr 'A-Z' 'a-z')
    case "$BUILTIN_NAMES" in
      *" $llower "*) warn_links "line $lineno: $lname collides with a built-in source; skipped"; continue ;;
    esac
    case "$lurl" in
      http://*|https://*) ;;
      *) warn_links "line $lineno: URL must start with http:// or https://; skipped"; continue ;;
    esac
    case "$lurl" in
      *[[:space:]]*|*[[:cntrl:]]*) warn_links "line $lineno: unsafe URL; skipped"; continue ;;
    esac
    case "$SEEN_NAMES" in
      *"|$lname|"*) warn_links "line $lineno: duplicate source name $lname; skipped"; continue ;;
    esac
    case "
$SEEN_URLS" in
      *"
$lurl
"*) warn_links "line $lineno: duplicate URL; skipped"; continue ;;
    esac
    SEEN_NAMES="${SEEN_NAMES}${lname}|"
    SEEN_URLS="${SEEN_URLS}${lurl}
"
    LINKS_NORMALIZED="${LINKS_NORMALIZED}${lname}${TAB}${lurl}
"
    LINKS_COUNT=$((LINKS_COUNT + 1))
  done < "$LINKS_FILE"
  return 0
}

cancel_requested() {
  [ -n "$CANCEL_FILE" ] && [ -e "$CANCEL_FILE" ]
}

cleanup() {
  if [ -n "$DL_PID" ]; then
    kill "$DL_PID" 2>/dev/null || true
    DL_PID=""
  fi
  if [ -n "$TMPDIR" ] && [ -d "$TMPDIR" ]; then rm -rf "$TMPDIR"; fi
  if [ -n "$PID_FILE" ]; then rm -f "$PID_FILE" 2>/dev/null || true; fi
}

abort_cancel() {
  cleanup
  echo "CANCELLED ok=$OK fail=$FAIL total=$TOTAL"
  exit 130
}

on_signal() {
  cleanup
  echo "CANCELLED ok=$OK fail=$FAIL total=$TOTAL"
  exit 130
}

trap cleanup 0
trap on_signal 1 2 15

# Start the given downloader in the background so the cancel file can stop it
# promptly. Returns the downloader's exit status, or 2 when cancel killed it.
run_fetch() {
  tool="$1"; tmp="$2"; url="$3"
  case "$tool" in
    curl) curl -fsSL --connect-timeout 6 --max-time 20 -o "$tmp" "$url" >/dev/null 2>&1 & ;;
    wget) wget -q -T 20 -O "$tmp" "$url" >/dev/null 2>&1 & ;;
    *) return 127 ;;
  esac
  child=$!
  DL_PID=$child
  while kill -0 "$child" 2>/dev/null; do
    # A finished-but-unreaped child still answers kill -0; /proc (Linux/device)
    # reports its state as Z. On hosts without /proc the shell reaps promptly.
    if [ -r "/proc/$child/stat" ]; then
      case "$(cat "/proc/$child/stat" 2>/dev/null)" in
        *") Z "*) break ;;
      esac
    fi
    if cancel_requested; then
      kill "$child" 2>/dev/null || true
      sleep 0.1
      kill -9 "$child" 2>/dev/null || true
      wait "$child" 2>/dev/null || true
      DL_PID=""
      return 2
    fi
    sleep 0.2
  done
  wait "$child" 2>/dev/null
  rc=$?
  DL_PID=""
  return "$rc"
}

update_one() {
  name="$1"; url="$2"
  INDEX=$((INDEX + 1))
  if cancel_requested; then abort_cancel; fi
  progress "PROGRESS $INDEX $TOTAL $name"
  tmp="$TMPDIR/$name"
  rm -f "$tmp"
  curl_rc=0
  wget_rc="not run"
  run_fetch curl "$tmp" "$url"
  curl_rc=$?
  if [ "$curl_rc" = 2 ]; then abort_cancel; fi
  if [ "$curl_rc" != 0 ]; then
    # Only fall back to wget when curl itself failed; never reuse curl's partial file.
    rm -f "$tmp"
    if cancel_requested; then abort_cancel; fi
    run_fetch wget "$tmp" "$url"
    wget_rc=$?
    if [ "$wget_rc" = 2 ]; then abort_cancel; fi
  fi
  if cancel_requested; then abort_cancel; fi
  if [ "$curl_rc" != 0 ] && [ "$wget_rc" != 0 ]; then
    rm -f "$tmp"
    echo "FAIL $name download failed (curl rc=$curl_rc, wget rc=$wget_rc) (kept existing)"
    FAIL=$((FAIL + 1))
    progress "PROGRESS $INDEX $TOTAL $name fail"
    return
  fi
  size=0
  if [ -f "$tmp" ]; then size=$(wc -c < "$tmp" 2>/dev/null | tr -d '[:space:]'); fi
  case "$size" in ''|*[!0-9]*) size=0 ;; esac
  reason=""
  if [ "$size" -lt 300 ]; then reason="download too small ($size bytes)";
  elif grep -qiE '<!doctype|<html|403 forbidden|404 not found|access denied' "$tmp" 2>/dev/null; then reason="HTML/error page received";
  else
    n=$(grep -c '://' "$tmp" 2>/dev/null || true)
    case "$n" in ''|*[!0-9]*) n=0 ;; esac
    if [ "$n" -lt 10 ]; then reason="only $n URLs in downloaded data"; fi
  fi
  if [ -n "$reason" ]; then
    rm -f "$tmp"
    echo "FAIL $name $reason (kept existing)"
    FAIL=$((FAIL + 1))
    progress "PROGRESS $INDEX $TOTAL $name fail"
    return
  fi
  chmod 644 "$tmp" 2>/dev/null || true
  if mv -f "$tmp" "$TV/$name" 2>/dev/null; then
    echo "OK $name $size bytes"
    OK=$((OK + 1))
    progress "PROGRESS $INDEX $TOTAL $name ok"
  else
    rm -f "$tmp"
    echo "FAIL $name cannot replace target (kept existing)"
    FAIL=$((FAIL + 1))
    progress "PROGRESS $INDEX $TOTAL $name fail"
  fi
}

# Link sources are additional to the eight built-ins (AUDIT-5 S2).  Read them
# first so TOTAL is final before any progress line, summary or cancel.
collect_links
TOTAL=$((BUILTIN_TOTAL + LINKS_COUNT))

# A pre-existing cancel file cancels before anything is created or downloaded.
if cancel_requested; then echo "CANCELLED ok=0 fail=0 total=$TOTAL"; exit 130; fi

TMPDIR="$TV/.update.$$"
mkdir -p "$TV" 2>/dev/null
if ! mkdir -p "$TMPDIR" 2>/dev/null; then
  echo "FAIL setup cannot create temp dir"; echo "SUMMARY ok=0 fail=$TOTAL total=$TOTAL"; exit "$TOTAL"
fi
if [ -n "$PID_FILE" ]; then printf '%s\n' "$$" > "$PID_FILE" 2>/dev/null || true; fi
if [ -n "$PROGRESS_FILE" ]; then : > "$PROGRESS_FILE" 2>/dev/null || true; fi
progress "PROGRESS 0 $TOTAL starting"
if [ "$LINKS_COUNT" -gt 0 ]; then
  printf '%s' "$LINKS_NORMALIZED" > "$TMPDIR/links.list" 2>/dev/null || true
fi

update_one guovin_api.m3u "https://guovin.github.io/iptv-api/result.m3u"
update_one guovin_full.m3u "https://raw.githubusercontent.com/Guovin/iptv-api/gd/output/result.m3u"
update_one yuechan_gntv.m3u "https://raw.githubusercontent.com/YueChan/Live/main/GNTV.m3u"
update_one yuechan_hunan.m3u "https://raw.githubusercontent.com/YueChan/Live/main/Hunan.txt"
update_one iptvorg_zho.m3u "https://iptv-org.github.io/iptv/languages/zho.m3u"
update_one iptvorg_hk.m3u "https://iptv-org.github.io/iptv/countries/hk.m3u"
update_one iptvorg_tw.m3u "https://iptv-org.github.io/iptv/countries/tw.m3u"
update_one iptvorg_us.m3u "https://iptv-org.github.io/iptv/countries/us.m3u"
if [ "$LINKS_COUNT" -gt 0 ] && [ -s "$TMPDIR/links.list" ]; then
  while IFS="$TAB" read -r link_name link_url; do
    [ -n "$link_name" ] || continue
    update_one "$link_name" "$link_url"
  done < "$TMPDIR/links.list"
fi
echo "SUMMARY ok=$OK fail=$FAIL total=$TOTAL"
exit "$FAIL"

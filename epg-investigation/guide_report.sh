#!/bin/sh
# Tern TV — programme-guide (EPG) readiness report.  Read-only: it never
# changes a playlist, a setting or anything the app reads.
#
# Usage (on the handheld, over SSH):
#   sh guide_report.sh                 # offline: what each source says about guides
#   sh guide_report.sh --fetch         # also download each advertised guide and measure it
#   sh guide_report.sh --fetch URL...  # ...plus extra candidate guides to compare
#
# Sources: every *.m3u, *.m3u8 and *.txt in $TERN_TV_DIR (default /storage/roms/TV),
# the same files the app lists.  The report goes to stdout and to
# $TERN_TV_DIR/.guide_report.log (a dotfile, so the app never lists it as a source).
#
# Per source:  entries, how many carry tvg-id / tvg-name, and the advertised
#              guide URL(s) (x-tvg-url / url-tvg / tvg-url in the #EXTM3U line).
# Per guide (--fetch): download result, size, channels, programmes, the date span,
#              how many programmes are on air now, and for every source how many
#              of its channels the guide covers — by tvg-id and by normalised name
#              (Chinese guides are usually matched by name, not id).
#
# Needs only busybox: sh, awk, sed, grep, gzip, date, curl or wget.

TV="${TERN_TV_DIR:-/storage/roms/TV}"
REPORT="$TV/.guide_report.log"
FETCH=0
EXTRA=""
for a in "$@"; do
  case "$a" in
    --fetch) FETCH=1 ;;
    -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
    *) EXTRA="$EXTRA $a" ;;
  esac
done
[ -n "$EXTRA" ] && FETCH=1

WORK="${TMPDIR:-/tmp}/tern-guide.$$"
mkdir -p "$WORK" || { echo "cannot create $WORK"; exit 1; }
trap 'rm -rf "$WORK"' 0
trap 'rm -rf "$WORK"; exit 130' 1 2 15

: > "$WORK/report"
out() { printf '%s\n' "$*" | tee -a "$WORK/report"; }

# Shared awk helper: normalise a channel name the way people write them
# (CCTV1 = CCTV-1 = CCTV-1 综合 (1080p) = cctv1高清).  Byte-wise, so it works
# in busybox awk on UTF-8 text.
NORM_AWK='
function norm(s) {
  s = toupper(s)
  gsub(/\([^)]*\)/, "", s); gsub(/（[^）]*）/, "", s); gsub(/\[[^]]*\]/, "", s)
  gsub(/[ \t_·-]/, "", s)
  sub(/(HD|FHD|UHD|4K|8K|高清|超清|标清|频道|综合)$/, "", s)
  return s
}'

# ---- 1. sources --------------------------------------------------------------
out "Tern TV guide report  $(date '+%Y-%m-%d %H:%M %Z')  TV=$TV"
out ""
out "SOURCES"
N=0
for f in "$TV"/*.m3u "$TV"/*.m3u8 "$TV"/*.txt; do
  [ -f "$f" ] || continue
  N=$((N + 1))
  name=$(basename "$f")
  # One pass: stats line on stdout, "id<TAB>normname" keys to a side file,
  # guide URLs (comma-separated in the header) to another.
  awk -v keys="$WORK/keys.$N" -v urls="$WORK/urls.$N" "$NORM_AWK"'
    { sub(/\r$/, "") }
    !hdr && /^#EXTM3U/ {
      hdr = 1
      if (match($0, /(x-tvg-url|url-tvg|tvg-url)="[^"]*"/)) {
        u = substr($0, RSTART, RLENGTH); sub(/^[^"]*"/, "", u); sub(/"$/, "", u)
        n = split(u, parts, ",")
        for (i = 1; i <= n; i++) if (parts[i] != "") { print parts[i] > urls; nurl++ }
      }
      next
    }
    /^#EXTINF/ {
      m3u = 1; ent++
      id = ""; tn = ""
      if (match($0, /tvg-id="[^"]+"/))   { id = substr($0, RSTART + 8, RLENGTH - 9); nid++ }
      if (match($0, /tvg-name="[^"]+"/)) { tn = substr($0, RSTART + 10, RLENGTH - 11); nname++ }
      disp = $0; sub(/^.*,/, "", disp)
      print id "\t" norm(tn != "" ? tn : disp) > keys
      next
    }
    !m3u && /,/ && /:\/\// && !/#genre#/ {
      ent++; disp = $0; sub(/,.*/, "", disp)
      print "\t" norm(disp) > keys
    }
    END {
      printf "%s entries=%d tvg-id=%d tvg-name=%d guide-urls=%d\n", (m3u ? "m3u" : "txt"), ent, nid, nname, nurl
    }' "$f" > "$WORK/stat.$N"
  printf '%s\n' "$name" > "$WORK/name.$N"
  gl=$( [ -s "$WORK/urls.$N" ] && tr '\n' ' ' < "$WORK/urls.$N" )
  out "  $name: $(cat "$WORK/stat.$N")${gl:+  guide: $gl}"
done
[ "$N" -gt 0 ] || out "  (no .m3u/.m3u8/.txt files in $TV)"

if [ "$FETCH" != 1 ]; then
  out ""
  out "Run with --fetch to download the guides and measure coverage."
  cp "$WORK/report" "$REPORT" 2>/dev/null
  exit 0
fi

# ---- 2. guides -----------------------------------------------------------------
# Distinct guide URLs: advertised ones first, then the extra candidates.
cat "$WORK"/urls.* 2>/dev/null > "$WORK/all_urls"
for u in $EXTRA; do printf '%s\n' "$u" >> "$WORK/all_urls"; done
awk '!seen[$0]++' "$WORK/all_urls" > "$WORK/guides"

NOW_UTC=$(date -u '+%Y%m%d%H%M%S')
out ""
out "GUIDES  (now = $NOW_UTC UTC)"
G=0
while read -r url; do
  [ -n "$url" ] || continue
  G=$((G + 1))
  raw="$WORK/g$G.raw"; xml="$WORK/g$G.xml"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL --connect-timeout 8 --max-time 120 -o "$raw" "$url" 2>/dev/null; rc=$?
  else
    wget -q -T 120 -O "$raw" "$url" 2>/dev/null; rc=$?
  fi
  if [ "$rc" != 0 ] || [ ! -s "$raw" ]; then
    out "  [$G] $url"
    out "      download FAILED (rc=$rc)"
    continue
  fi
  bytes=$(wc -c < "$raw" | tr -d ' ')
  if gzip -t "$raw" 2>/dev/null; then gzip -dc "$raw" > "$xml"; else mv "$raw" "$xml"; fi
  xbytes=$(wc -c < "$xml" | tr -d ' ')
  # RS=">" makes each tag one record, so minified one-line XML works too.
  awk -v now="$NOW_UTC" -v gkeys="$WORK/gkeys.$G" "$NORM_AWK"'
    function days(y, m, d) {            # days since 1970-01-01 (civil calendar)
      y -= (m <= 2); era = int(y / 400); yoe = y - era * 400
      doy = int((153 * (m + (m > 2 ? -3 : 9)) + 2) / 5) + d - 1
      doe = yoe * 365 + int(yoe / 4) - int(yoe / 100) + doy
      return era * 146097 + doe - 719468
    }
    function utcmin(t,   tz, sign, off) {  # "YYYYMMDDhhmmss +0800" -> minutes UTC
      off = 0
      if (match(t, /[+-][0-9][0-9][0-9][0-9]/)) {
        tz = substr(t, RSTART, 5); sign = (substr(tz, 1, 1) == "-") ? -1 : 1
        off = sign * (substr(tz, 2, 2) * 60 + substr(tz, 4, 2))
      }
      return days(substr(t,1,4)+0, substr(t,5,2)+0, substr(t,7,2)+0) * 1440 + substr(t,9,2) * 60 + substr(t,11,2) - off
    }
    function attr(s, a,   v) {
      if (!match(s, a "=\"[^\"]*\"")) return ""
      v = substr(s, RSTART, RLENGTH); sub(/^[^"]*"/, "", v); sub(/"$/, "", v); return v
    }
    BEGIN { RS = ">"; nowm = utcmin(now " +0000"); first = ""; last = "" }
    /<channel[ \t\n]/ { ch++; cid = attr($0, "id"); if (cid != "") print "id\t" cid > gkeys; next }
    /<\/display-name$/ { t = $0; sub(/<\/display-name$/, "", t); gsub(/^[ \t\n]+|[ \t\n]+$/, "", t)
                         if (t != "") print "name\t" norm(t) > gkeys; next }
    /<programme[ \t\n]/ {
      pr++; st = attr($0, "start"); sp = attr($0, "stop")
      if (st == "") next
      d = substr(st, 1, 8)
      if (first == "" || d < first) first = d
      if (last == "" || d > last) last = d
      if (sp != "" && utcmin(st) <= nowm && nowm < utcmin(sp)) { onair++; live[attr($0, "channel")] = 1 }
    }
    END {
      for (c in live) nlive++
      printf "channels=%d programmes=%d dates=%s..%s on-air-now=%d programmes on %d channels\n", ch, pr, first, last, onair, nlive
    }' "$xml" > "$WORK/gstat.$G"
  out "  [$G] $url"
  out "      downloaded $bytes bytes ($xbytes bytes XML)  $(cat "$WORK/gstat.$G")"
  # Coverage of every source by this guide.
  i=0
  while [ "$i" -lt "$N" ]; do
    i=$((i + 1))
    [ -s "$WORK/keys.$i" ] || continue
    cov=$(awk -F '\t' '
      FNR == NR { if ($1 == "id") gid[$2] = 1; else gname[$2] = 1; next }
      { rows++; k = $2; if (!(k in seen)) { seen[k] = 1; u++; if (k in gname) un++ }
        if ($1 != "" && ($1 in gid)) bid++; if (k in gname) bn++ }
      END { printf "%d/%d rows by tvg-id, %d/%d rows by name (%d/%d distinct names)", bid, rows, bn, rows, un, u }
    ' "$WORK/gkeys.$G" "$WORK/keys.$i")
    out "      $(cat "$WORK/name.$i"): $cov"
  done
done < "$WORK/guides"
[ "$G" -gt 0 ] || out "  (no guide URLs advertised and none given)"

cp "$WORK/report" "$REPORT" 2>/dev/null && out "" && out "saved: $REPORT"
exit 0

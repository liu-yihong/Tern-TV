#!/usr/bin/env python3
"""Generate Tern TV bitmap glyph atlases.

Usage (from any directory; needs Pillow):
    python tern-tv/spike/make_glyphs_atlases.py
    python tern-tv/spike/make_glyphs_atlases.py --check   # verify existing atlases only

Outputs in tern-tv/src/:
- glyphs_unifont.lua : Unifont 16px for dos386/amber/green (+ universal fallback)
- glyphs_fusion.lua  : Fusion Pixel 12px proportional for classic mono
- glyphs_fallback.lua: broad lazy-loaded Unifont fallback for characters outside
  the curated UI/playlist set (CJK Unified + Ext A, kana, punctuation, fullwidth).

UX4: the curated charset is every character used in tern-tv/src/*.lua (so every
Chinese character in tv.lua UI strings and every other UI source), plus the
probe/playlist sources and the box-drawing/arrow symbols. Both curated atlases
get exactly the same charset. Generation verifies that every character used in
the UI source files exists with ink in BOTH atlases and fails otherwise, so the
mono theme never falls back to the 16px Unifont for UI text (the old missing 全
rendered as a 16px fallback whose bottom stroke read as an underline).
glyphs_fallback.lua stays a broad fallback for everything else.
"""
import pathlib
import re
import sys
import time
from PIL import Image, ImageDraw, ImageFont

PROJECT = pathlib.Path(__file__).resolve().parents[1]  # tern-tv/ (contains src/, assets/)
SRC = PROJECT / 'src'
FONTS = PROJECT / 'assets' / 'fonts'
OUT = SRC
TV_LUA = SRC / 'tv.lua'
EXTRA_SOURCES = [
    PROJECT / 'spike' / 'p2b_bitmap_probe.lua',
    PROJECT.parent / 'work' / 'tv_migration' / 'app' / 'TV' / 'guovin2.m3u',
    PROJECT.parent / 'work' / 'tv_migration' / 'app' / 'TV' / 'live.m3u',
]
SYMBOLS = '─│┌┐└┘├┤┬┴┼▀▄█░▒▓·×—…←↑→↓►●★♦›'


def source_files():
    """All UI/source Lua files whose characters the bitmap themes may draw."""
    return sorted(p for p in SRC.glob('*.lua') if not p.name.startswith('glyphs_'))


def collect_charset():
    paths = source_files() + EXTRA_SOURCES
    cs = set(chr(i) for i in range(32, 127))
    cs |= set(SYMBOLS)
    for q in paths:
        if q.exists():
            cs |= set(q.read_text(encoding='utf-8', errors='replace'))
    return {c for c in cs if c not in '\r\n\t' and ord(c) <= 0xFFFF}


def chars_of(path):
    return {c for c in path.read_text(encoding='utf-8')
            if c not in '\r\n\t' and 32 <= ord(c) <= 0xFFFF}


def ui_charset():
    """Every character in the UI source files (superset of their string literals)."""
    out = set()
    for p in source_files():
        out |= chars_of(p)
    return out


def rows_of(im, w=None):
    out = []
    for y in range(16):
        bits = 0
        for x in range(16):
            if im.getpixel((x, y)) > 100:
                bits |= 1 << (15 - x)
        out.append('%04X' % bits)
    return ''.join(out)


def make_entries(font, chars, skip_empty=False, skip_rows=None):
    ent = []
    for ch in sorted(chars, key=ord):
        try:
            im = Image.new('L', (16, 16), 0)
            ImageDraw.Draw(im).text((0, 0), ch, font=font, fill=255)
            rows = rows_of(im)
            if skip_empty and all(r == '0000' for r in [rows[i*4:i*4+4] for i in range(16)]):
                continue
            if skip_rows and rows == skip_rows:
                continue
            w = int(round(font.getlength(ch))) if ch != ' ' else 0
            if w <= 0:
                w = 4 if ch == ' ' else 8
            if w > 16:
                w = 16
            ent.append((ord(ch), w, rows))
        except Exception as e:
            print('skip', repr(ch), e)
    return ent


UNIFONT_NOTICE = (
    'SPDX-License-Identifier: OFL-1.1',
    'GNU Unifont 18.0.02 — https://unifoundry.com/unifont/ — SIL Open Font License 1.1 (assets/licenses/Unifont-OFL-1.1.txt)',
)
FUSION_NOTICE = (
    'SPDX-License-Identifier: OFL-1.1',
    'Fusion Pixel Font (fusion-pixel-12px-proportional-zh_hans.ttf) — Copyright (c) 2022, TakWolf — SIL Open Font License 1.1 (assets/licenses/FusionPixel-OFL-1.1.txt)',
)


def write_lua(path, header, entries, notices=()):
    lines = ['-- ' + n for n in notices] + ['-- ' + header, 'return {']
    for cp, w, h in entries:
        lines.append('  [%d] = { %d, "%s" },' % (cp, w, h))
    lines.append('}')
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('%s: entries=%d bytes=%d' % (path, len(entries), path.stat().st_size))


def load_entries(path):
    """Read an existing atlas back: codepoint -> (width, 64-hex-row bitmap)."""
    s = path.read_text(encoding='utf-8')
    return {int(m.group(1)): (int(m.group(2)), m.group(3))
            for m in re.finditer(r'^\s*\[(\d+)\] = \{ (\d+), "([0-9A-F]+)" \},', s, re.M)}


def verify_curated(uni, fus):
    """Every UI-source character must exist with ink in BOTH curated atlases."""
    ui = ui_charset()
    problems = []
    for name, table in (('glyphs_unifont', uni), ('glyphs_fusion', fus)):
        for ch in sorted(ui, key=ord):
            g = table.get(ord(ch))
            if g is None:
                problems.append('%s: missing U+%04X %r' % (name, ord(ch), ch))
            elif ch != ' ' and g[1].strip('0') == '':
                problems.append('%s: blank U+%04X %r' % (name, ord(ch), ch))
    if problems:
        raise SystemExit('UI glyph coverage FAILED (%d problems):\n  %s' % (len(problems), '\n  '.join(problems[:40])))
    if set(uni) != set(fus):
        raise SystemExit('curated atlases have different charsets: only unifont=%d only fusion=%d'
                         % (len(set(uni) - set(fus)), len(set(fus) - set(uni))))
    tv = chars_of(TV_LUA)
    cjk = [c for c in tv if '\u4e00' <= c <= '\u9fff']
    return ('verified: %d UI-source chars (%d in tv.lua, %d CJK in tv.lua) all present with ink in both curated atlases'
            % (len(ui), len(tv), len(cjk)))


def load_unifont_base_codepoints():
    p = OUT / 'glyphs_unifont.lua'
    s = p.read_text(encoding='utf-8')
    return {int(x) for x in re.findall(r'^\s*\[(\d+)\] = \{', s, re.M)}


def check_only():
    uni = load_entries(OUT / 'glyphs_unifont.lua')
    fus = load_entries(OUT / 'glyphs_fusion.lua')
    print(verify_curated(uni, fus))
    print('atlas entries: unifont=%d fusion=%d' % (len(uni), len(fus)))
    return 0


def main():
    if '--check' in sys.argv[1:]:
        return check_only()
    t0 = time.time()
    allchars = collect_charset()
    print('charset %d (UI sources %d, tv.lua %d)' % (len(allchars), len(ui_charset()), len(chars_of(TV_LUA))))
    ufont = ImageFont.truetype(str(FONTS / 'unifont-18.0.02.otf'), 16)
    uent = make_entries(ufont, allchars)
    write_lua(OUT / 'glyphs_unifont.lua', 'Generated from unifont-18.0.02.otf at 16px with Pillow; 16 rows/glyph, 16-bit rows.', uent, UNIFONT_NOTICE)
    ff = ImageFont.truetype(str(FONTS / 'fusion-pixel-12px-proportional-zh_hans.ttf'), 12)
    fent = make_entries(ff, allchars)
    write_lua(OUT / 'glyphs_fusion.lua', 'Generated from fusion-pixel-12px-proportional-zh_hans.ttf at 12px with Pillow; same charset as Unifont; 16 rows/glyph.', fent, FUSION_NOTICE)
    # Verify from the files on disk: every UI-source char, in both atlases, with ink.
    print(verify_curated(load_entries(OUT / 'glyphs_unifont.lua'), load_entries(OUT / 'glyphs_fusion.lua')))
    # broad fallback: only codepoints not in the curated Unifont table
    base = load_unifont_base_codepoints()
    ranges = [(0x00A0, 0x024F), (0x2000, 0x206F), (0x3000, 0x30FF),
              (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xFF00, 0xFFEF)]
    extra = set()
    for a, b in ranges:
        for cp in range(a, b + 1):
            if cp not in base:
                extra.add(chr(cp))
    # skip surrogate/invalid range just in case
    extra = {c for c in extra if not (0xD800 <= ord(c) <= 0xDFFF)}
    print('fallback candidates', len(extra))
    probe_im = Image.new('L', (16, 16), 0)
    ImageDraw.Draw(probe_im).text((0, 0), chr(0x0378), font=ufont, fill=255)
    notdef = rows_of(probe_im)
    fent2 = make_entries(ufont, extra, skip_empty=True, skip_rows=notdef)
    write_lua(OUT / 'glyphs_fallback.lua', 'Lazy broad fallback: real Unifont 16px glyphs for characters missing from the curated UI/playlist set (CJK 4E00-9FFF, Ext-A 3400-4DBF, kana, punctuation, fullwidth); missing-in-font placeholders excluded so unknown glyphs fall back to ?. Loaded only on first unknown glyph.', fent2, UNIFONT_NOTICE)
    print('done %.1fs' % (time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())

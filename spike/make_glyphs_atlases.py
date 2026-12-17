#!/usr/bin/env python3
"""Generate Tern TV bitmap glyph atlases (run from repo root).

- glyphs_unifont.lua : Unifont 16px for dos386/amber/green (+ universal fallback)
- glyphs_fusion.lua  : Fusion Pixel 12px proportional for classic mono
- glyphs_fallback.lua: broad lazy-loaded Unifont fallback for characters outside
  the curated UI/playlist set (CJK Unified + Ext A, kana, punctuation, fullwidth).
"""
import glob, pathlib, re, time
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path('.')
SRC = ROOT / 'tern-tv/src'
OUT = SRC

def collect_charset():
    paths = glob.glob('tern-tv/src/*.lua') + ['tern-tv/spike/p2b_bitmap_probe.lua',
             'work/tv_migration/app/TV/guovin2.m3u', 'work/tv_migration/app/TV/live.m3u']
    cs = set(chr(i) for i in range(32, 127))
    cs |= set('─│┌┐└┘├┤┬┴┼▀▄█░▒▓·×—…←↑→↓►●★♦›')
    for p in paths:
        q = pathlib.Path(p)
        if q.exists():
            cs |= set(q.read_text(encoding='utf-8', errors='replace'))
    return {c for c in cs if c not in '\r\n\t' and ord(c) <= 0xFFFF}

def rows_of(im, w):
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
            rows = rows_of(im, 0)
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

def write_lua(path, header, entries):
    lines = ['-- ' + header, 'return {']
    for cp, w, h in entries:
        lines.append('  [%d] = { %d, "%s" },' % (cp, w, h))
    lines.append('}')
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('%s: entries=%d bytes=%d' % (path, len(entries), path.stat().st_size))

def load_unifont_base_codepoints():
    p = OUT / 'glyphs_unifont.lua'
    s = p.read_text(encoding='utf-8')
    return {int(x) for x in re.findall(r'^\s*\[(\d+)\] = \{', s, re.M)}

def main():
    t0 = time.time()
    allchars = collect_charset()
    print('charset', len(allchars))
    ufont = ImageFont.truetype('tern-tv/assets/fonts/unifont-18.0.02.047.otf' if False else 'tern-tv/assets/fonts/unifont-18.0.02.otf', 16)
    uent = make_entries(ufont, allchars)
    write_lua(OUT / 'glyphs_unifont.lua', 'Generated from unifont-18.0.02.otf at 16px with Pillow; 16 rows/glyph, 16-bit rows.', uent)
    ff = ImageFont.truetype('tern-tv/assets/fonts/fusion-pixel-12px-proportional-zh_hans.ttf', 12)
    fent = make_entries(ff, allchars)
    write_lua(OUT / 'glyphs_fusion.lua', 'Generated from fusion-pixel-12px-proportional-zh_hans.ttf at 12px with Pillow; same charset as Unifont; 16 rows/glyph.', fent)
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
    notdef = rows_of(probe_im, 16)
    fent2 = make_entries(ufont, extra, skip_empty=True, skip_rows=notdef)
    write_lua(OUT / 'glyphs_fallback.lua', 'Lazy broad fallback: real Unifont 16px glyphs for characters missing from the curated UI/playlist set (CJK 4E00-9FFF, Ext-A 3400-4DBF, kana, punctuation, fullwidth); missing-in-font placeholders excluded so unknown glyphs fall back to ?. Loaded only on first unknown glyph.', fent2)
    print('done %.1fs' % (time.time() - t0))

if __name__ == '__main__':
    main()
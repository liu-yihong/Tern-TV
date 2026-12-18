import pathlib, glob
from PIL import Image, ImageDraw, ImageFont
paths=glob.glob('tern-tv/src/*.lua')+['tern-tv/spike/p2b_bitmap_probe.lua','work/tv_migration/app/TV/guovin2.m3u','work/tv_migration/app/TV/live.m3u']
cs=set(chr(i) for i in range(32,127))
cs |= set('─│┌┐└┘├┤┬┴┼▀▄█░▒▓·×—…←↑→↓►●★♦›')
for p in paths: cs |= set(pathlib.Path(p).read_text(encoding='utf-8'))
cs -= {'\r','\n','\t'}
font=ImageFont.truetype('tern-tv/assets/fonts/unifont-18.0.02.otf',16)
entries=[]
for ch in sorted(cs):
    cp=ord(ch)
    if cp>0xffff: continue
    im=Image.new('L',(16,16),0); ImageDraw.Draw(im).text((0,0),ch,font=font,fill=255)
    w=int(round(font.getlength(ch))) if ch!=' ' else 8
    if w==0: w=8
    rows=[]
    for y in range(16):
        bits=0
        for x in range(16):
            if im.getpixel((x,y))>100: bits |= 1<<(15-x)
        rows.append('%04X'%bits)
    entries.append((cp,w,''.join(rows)))
out=['-- SPDX-License-Identifier: OFL-1.1','-- GNU Unifont 18.0.02 — https://unifoundry.com/unifont/ — SIL Open Font License 1.1 (assets/licenses/Unifont-OFL-1.1.txt)','-- Generated from unifont-18.0.02.otf at 16px with Pillow; 16 rows/glyph, 16-bit rows.','return {']
for cp,w,h in entries: out.append('  [%d] = { %d, "%s" },'%(cp,w,h))
out.append('}')
pathlib.Path('tern-tv/src/glyphs_unifont.lua').write_text('\n'.join(out)+'\n',encoding='utf-8')
print('entries',len(entries),'bytes',pathlib.Path('tern-tv/src/glyphs_unifont.lua').stat().st_size)

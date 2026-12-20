# SPDX-License-Identifier: GPL-3.0-or-later
import re, math, os
from PIL import Image, ImageDraw, ImageFont
HERE = __import__('os').path.dirname(__import__('os').path.abspath(__file__))
src = open(__import__('os').path.join(HERE, '..', '..', 'src', 'mascot.lua'), encoding='utf8').read()
def sprite(name):
    m = re.search(r'\n  ' + name + r' = \{\n(.*?)\n  \},', src, re.S); return re.findall(r'"([^"]*)"', m.group(1))
pal = dict(re.findall(r'(\w) = "([0-9A-F]{6})"', re.search(r'\n  modern = \{([^}]*)\}', src).group(1)))
def hexrgb(h): return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def blit(img, rows, x, y, s):
    px = img.load()
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == '.' or ch not in pal: continue
            for dy in range(s):
                for dx in range(s):
                    X, Y = x + c*s + dx, y + r*s + dy
                    if 0 <= X < 1024 and 0 <= Y < 768: px[X, Y] = hexrgb(pal[ch])
F = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
f30, f26, f22 = (ImageFont.truetype(F, s, index=2) for s in (34, 26, 22))
BG, PANEL, LINE, FG, DIM, FOCUS, FOCUSFG = (5,9,13), (14,24,32), (53,88,106), (240,243,245), (170,184,194), (255,213,74), (16,24,31)
def base(sel):
    img = Image.new('RGB', (1024, 768), BG); d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1024, 64), fill=PANEL); d.text((24, 14), "Tern TV", font=f30, fill=FG)
    for i, n in enumerate(["CCTV-1 综合", "CCTV-2 财经", "CCTV-3 综艺", "CCTV-4 中文国际", "CCTV-5 体育", "CCTV-6 电影", "CCTV-7 国防军事", "CCTV-8 电视剧", "CCTV-9 纪录", "CCTV-10 科教"]):
        y = 84 + i * 56
        if i == 0: d.rounded_rectangle((24, y - 6, 1000, y + 42), 8, fill=(27, 45, 57))
        d.text((44, y), n, font=f26, fill=FG if i == 0 else DIM)
    # dim the list, then the dialog card
    img = Image.blend(img, Image.new('RGB', img.size, BG), 0.55); d = ImageDraw.Draw(img)
    d.rounded_rectangle((212, 250, 812, 520), 14, fill=PANEL, outline=LINE, width=2)
    d.text((248, 280), "退出 Tern TV？", font=f30, fill=FG)
    d.text((248, 336), "今天看了 48 分钟 · 最后：CCTV-1 综合", font=f22, fill=DIM)
    for k, (lab, x) in enumerate((("继续看", 248), ("退出", 400))):
        on = (sel == k + 1); w = d.textlength(lab, font=f26) + 48
        d.rounded_rectangle((x, 420, x + w, 474), 10, fill=FOCUS if on else (27, 45, 57))
        d.text((x + 24, 430), lab, font=f26, fill=FOCUSFG if on else FG)
    return img
frames = []
for i in range(6): frames.append(base(1))
for i in range(3): frames.append(base(2))
sleek, glide = sprite("sleek"), [sprite(n) for n in ("glide_up", "glide_mid", "glide_flat", "glide_down")]
for k in range(13):                          # t = 0 .. 960 ms after 退出
    t = k * 80; img = base(2)
    a = min(1, t / 300); img = Image.blend(img, Image.new('RGB', img.size, BG), a); d = ImageDraw.Draw(img)
    S = 6
    if t < 160: blit(img, sleek, 720, 380, S)
    else:                                     # take off to the upper right
        u = (t - 160) / 700; x = int(720 + 520 * u * u); y = int(380 - 300 * u)
        blit(img, glide[(t // 80) % 4], x, y, S)
    g = max(0, min(1, (t - 200) / 250)) * (1 - max(0, min(1, (t - 700) / 260)))
    col = tuple(int(BG[j] + (FG[j] - BG[j]) * g) for j in range(3))
    w = d.textlength("晚安", font=f30); d.text((512 - w / 2, 360), "晚安", font=f30, fill=col)
    if t > 760: img = Image.blend(img, Image.new('RGB', img.size, (0, 0, 0)), min(1, (t - 760) / 200))
    frames.append(img)
outdir = os.path.join(HERE, '..', 'modern-quit-frames'); os.makedirs(outdir, exist_ok=True)
for i, f in enumerate(frames): f.save(os.path.join(outdir, '%04d.png' % i))
print(len(frames))

# SPDX-License-Identifier: GPL-3.0-or-later
import re, math
from PIL import Image, ImageDraw, ImageFont
HERE = __import__('os').path.dirname(__import__('os').path.abspath(__file__))
src = open(__import__('os').path.join(HERE, '..', '..', 'src', 'mascot.lua'), encoding='utf8').read()
def sprite(name):
    m = re.search(r'\n  ' + name + r' = \{\n(.*?)\n  \},', src, re.S)
    return re.findall(r'"([^"]*)"', m.group(1))
pal = dict(re.findall(r'(\w) = "([0-9A-F]{6})"', re.search(r'\n  modern = \{([^}]*)\}', src).group(1)))
BG = (5, 9, 13)
def hexrgb(h): return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
def blit(img, rows, x, y, s, alpha=1.0):
    px = img.load()
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == '.' or ch not in pal: continue
            col = hexrgb(pal[ch])
            for dy in range(s):
                for dx in range(s):
                    X, Y = x + c*s + dx, y + r*s + dy
                    if 0 <= X < 1024 and 0 <= Y < 768:
                        b = px[X, Y]
                        px[X, Y] = tuple(int(b[i] + (col[i]-b[i])*alpha) for i in range(3))
F = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
f_word, f_txt, f_small = ImageFont.truetype(F, 56, index=2), ImageFont.truetype(F, 26, index=2), ImageFont.truetype(F, 20, index=2)
glide = [sprite(n) for n in ("glide_up", "glide_mid", "glide_flat", "glide_down", "glide_mid")]
sleek = sprite("sleek")
steps = [(0, "正在读取设置"), (500, "已读取 8 个节目源"), (900, "已载入 312 个频道 · 24 个分组"), (1400, "正在连接 CCTV-1 综合…"), (2300, "准备就绪")]
milestones = [(450, .25), (850, .5), (1350, .7), (2300, 1.0)]   # real events in the app; sample times here
def ease(u): u = max(0, min(1, u)); return 1 - (1 - u) ** 3
frames = []
for i in range(0, 46):
    t = i * 66
    img = Image.new('RGB', (1024, 768), BG); d = ImageDraw.Draw(img)
    S = 8
    if t < 900:   # glide in from the left
        u = ease(t / 900); x = int(-200 + (512 - 21*S//2 + 200) * u); y = int(250 - 40*math.sin(u*math.pi))
        blit(img, glide[(t // 110) % len(glide)], x, y, S)
    else:
        blit(img, sleek, 512 - 21*S//2, 250, S)
    a = max(0, min(1, (t - 700) / 400))
    if a > 0:
        col = tuple(int(BG[k] + (v - BG[k]) * a) for k, v in enumerate((240, 243, 245)))
        w = d.textlength("Tern TV", font=f_word); d.text((512 - w/2, 390), "Tern TV", font=f_word, fill=col)
    # progress line: jumps to each real milestone with a short ease
    p = 0
    for at, val in milestones:
        if t >= at: p = val
    prev = 0
    for at, val in milestones:
        if t < at: break
        prev_at = at
    d.rectangle((362, 488, 662, 490), fill=(27, 45, 57))
    if p > 0: d.rectangle((362, 488, 362 + int(300 * p), 490), fill=(156, 215, 255))
    msg = [s for at, s in steps if t >= at][-1]
    w = d.textlength(msg, font=f_txt); d.text((512 - w/2, 510), msg, font=f_txt, fill=(170, 184, 194))
    d.text((24, 728), "Tern TV 2026.12.19 (uiux18) · 完整版", font=f_small, fill=(94, 110, 122))
    hint = "按任意键跳过"; w = d.textlength(hint, font=f_small); d.text((1000 - w, 728), hint, font=f_small, fill=(94, 110, 122))
    if t > 2500:  # fade to the list
        k = min(1, (t - 2500) / 400); img = Image.blend(img, Image.new('RGB', (1024, 768), BG), k)
    frames.append(img)
out = __import__('os').path.join(HERE, '..') + __import__('os').path.sep
frames[0].save(out + 'boot-modern.gif', save_all=True, append_images=frames[1:], duration=[66]*(len(frames)-1) + [1200], loop=0)
sheet = Image.new('RGB', (1024*2+16, 768*2+16), 'white')
for k, i in enumerate([6, 16, 24, 34]): sheet.paste(frames[i], ((k % 2) * 1040, (k // 2) * 784))
sheet.save(out + 'boot-modern-frames.png'); print("ok")

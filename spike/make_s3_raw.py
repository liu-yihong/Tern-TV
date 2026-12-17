from PIL import Image, ImageDraw, ImageFont
import numpy as np, pathlib
w, h = 320, 96
img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
draw.rectangle([0, 0, w-1, h-1], outline=(255, 255, 255, 255), width=2)
draw.rectangle([4, 4, w-5, h-5], fill=(10, 24, 60, 255))
for i in range(0, w, 16):
    draw.rectangle([i, h-18, i+7, h-5], fill=(0, 220, 220, 255))
try:
    font = ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', 30)
except Exception:
    font = ImageFont.load_default()
draw.text((12, 12), 'Tern TV  S3', fill=(255, 255, 0, 255), font=font)
draw.text((12, 46), 'BGRA overlay-add', fill=(180, 230, 255, 255), font=font)
arr = np.array(img)
bgra = arr[..., [2, 1, 0, 3]].astype(np.uint8).tobytes()
pathlib.Path('tern-tv/spike/s3_overlay.raw').write_bytes(bgra)
print('wrote', w, h, len(bgra))

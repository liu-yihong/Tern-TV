from PIL import Image, ImageDraw, ImageFont
w,h=300,200
im=Image.new('RGB',(w,h),(8,16,32))
d=ImageDraw.Draw(im)
d.rectangle([2,2,w-3,h-3],outline=(100,200,255),width=2)
try:
    big=ImageFont.truetype('tern-tv/assets/fonts/LiberationSans-Regular.ttf',58)
    sm=ImageFont.truetype('tern-tv/assets/fonts/LiberationSans-Regular.ttf',22)
except Exception:
    big=sm=ImageFont.load_default()
d.text((24,52),'Tern TV',fill=(255,244,180),font=big)
d.text((28,130),'lean single-process',fill=(160,220,255),font=sm)
im.save('tern-tv/deploy/tern-tv.png')
print('icon written')

"""The picture on the display of a pump. python screen.py <out.png> [name]"""
import os, sys


def display(file, name='OGO'):
    """What the pump shows."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1040, 600; im = Image.new('RGB', (W, H), (5, 12, 20)); d = ImageDraw.Draw(im); f = lambda s, n='seguisb.ttf': ImageFont.truetype('C:/Windows/Fonts/' + n, s) if os.path.exists('C:/Windows/Fonts/' + n) else ImageFont.load_default(s)
    d.rectangle((0, 0, W, 92), fill=(16, 92, 122)); d.text((36, 20), name, font=f(48, 'ariblk.ttf'), fill='white'); d.text((W - 36, 26), 'PUMP 3', font=f(38), fill=(210, 240, 250), anchor='ra')
    for i, (k, v, u) in enumerate((('SALE', '86.40', 'EUR'), ('VOLUME', '48.02', 'L'))): y = 122 + i * 170; d.text((40, y + 8), k, font=f(30), fill=(120, 170, 190)); d.text((W - 150, y - 6), v, font=f(132, 'consolab.ttf'), fill=(225, 250, 255), anchor='ra'); d.text((W - 124, y + 74), u, font=f(38), fill=(120, 170, 190))
    d.rounded_rectangle((36, 478, W - 36, 568), 18, fill=(20, 60, 78)); d.text((W / 2, 523), 'THANK YOU.  DRIVE SAFELY', font=f(40), fill=(220, 245, 250), anchor='mm'); im.save(file)


display(*sys.argv[1:3])

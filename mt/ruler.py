"""Helper: crop a region of the stitched image with a coordinate ruler, to place manual fixes.

usage: python3 -m mt.ruler <workdir> <page> [y_from y_to]   (y relative to page top; default whole page)
writes <workdir>/review/ruler_p<page>.png
"""
import sys, os
from PIL import Image, ImageDraw
from .common import jload

def main(wd, page, a=None, b=None):
    offs = jload(os.path.join(wd, 'offs.json')); o, h = offs[page - 1]
    a = 0 if a is None else a; b = h if b is None else b
    big = Image.open(os.path.join(wd, 'big.png'))
    c = big.crop((0, o + a, big.width, o + b)); d = ImageDraw.Draw(c)
    for yy in range(0, b - a, 50):
        d.line([(0, yy), (14, yy)], fill='red', width=2); d.text((16, yy - 6), str(a + yy), fill='red')
    for xx in range(0, big.width, 100):
        d.line([(xx, 0), (xx, 12)], fill='red', width=2); d.text((xx + 3, 12), str(xx), fill='red')
    out = os.path.join(wd, 'review', f'ruler_p{page}.png'); c.save(out); print(out)

if __name__ == '__main__':
    args = [int(x) for x in sys.argv[2:]]
    main(sys.argv[1], *args)

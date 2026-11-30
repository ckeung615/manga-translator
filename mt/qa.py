"""Automatic check after rendering. For every translated bubble it measures "ink" (pixels that
differ from the bubble's own colour) left OUTSIDE the Chinese text that was drawn. Leftover
English, ghosts and smudges show up as ink; clean bubbles score ~0. Writes one sheet with only
the suspicious bubbles plus every manual op, so the final look is a single image.

usage: python3 -m mt.qa <workdir>
"""
import sys, os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from .common import jload

def main(wd, limit=0.003):
    offs = jload(os.path.join(wd, 'offs.json')); tr = jload(os.path.join(wd, 'translations.json'))
    C = {c['id']: c for c in jload(os.path.join(wd, 'cands.json'))}
    tb = jload(os.path.join(wd, 'out', 'text_boxes.json'))
    orig = cv2.imread(os.path.join(wd, 'big.png'), cv2.IMREAD_GRAYSCALE)
    pages = [cv2.imread(os.path.join(wd, 'out', '%03d.jpg' % (i + 1)), cv2.IMREAD_GRAYSCALE) for i in range(len(offs))]
    out = np.vstack(pages)
    flagged = []
    for k in tr.get('bubbles', {}):
        x0, y0, x1, y1 = C[int(k)]['box']
        o = orig[y0:y1, x0:x1]; r = out[y0:y1, x0:x1].astype(int)
        n, lab, st, _ = cv2.connectedComponentsWithStats((o >= 150).astype(np.uint8), connectivity=4)
        comp = (lab == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
        filled = comp.copy(); cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(filled, cnts, -1, 1, -1)
        inner = cv2.erode(filled, np.ones((15, 15), np.uint8)) > 0
        for bx0, by0, bx1, by1 in tb:
            if bx1 > x0 and bx0 < x1 and by1 > y0 and by0 < y1:
                inner[max(0, by0 - y0):max(0, by1 - y0), max(0, bx0 - x0):max(0, bx1 - x0)] = False
        if inner.sum() == 0:
            continue
        med = cv2.medianBlur(out[y0:y1, x0:x1], 31).astype(int)
        ink = (np.abs(r - med) > 30) & inner
        score = ink.sum() / inner.sum()
        if score > limit:
            flagged.append((f'{k} ink {score:.3f}', Image.fromarray(out[max(0, y0 - 8):y1 + 8, max(0, x0 - 8):x1 + 8])))
    for m in tr.get('manual', []):
        o = offs[m['page'] - 1][0]; x0, y0, x1, y1 = m['rect']
        flagged.append((f'manual p{m["page"]}', Image.fromarray(out[max(0, y0 + o - 30):y1 + o + 30, max(0, x0 - 30):x1 + 30])))
    print('suspicious bubbles:', [n for n, _ in flagged if not n.startswith('manual')] or 'none')
    if not flagged:
        return
    CW, CH, cols = 400, 300, 5; rows = (len(flagged) + cols - 1) // cols
    sh = Image.new('RGB', (cols * CW, rows * CH), '#888'); d = ImageDraw.Draw(sh); f = ImageFont.load_default(size=20)
    for i, (n, im) in enumerate(flagged):
        im = im.convert('RGB'); im.thumbnail((CW - 8, CH - 26))
        sh.paste(im, ((i % cols) * CW + 4, (i // cols) * CH + 24)); d.text(((i % cols) * CW + 4, (i // cols) * CH + 2), n, fill='yellow', font=f)
    p = os.path.join(wd, 'review', 'qa.jpg'); sh.save(p, quality=80); print(p)

if __name__ == '__main__':
    main(sys.argv[1])

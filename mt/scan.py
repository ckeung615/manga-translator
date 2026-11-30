"""Find English text that is NOT inside a detected bubble (narration over art, glowing titles,
dark bubbles), so manual ops can be written without hunting for coordinates.

usage: python3 -m mt.scan <workdir>
Prints one line per text block: page, page-relative rect, mean brightness of the letters, text.
Needs tesseract (apt-get install -y tesseract-ocr; pip install pytesseract).
"""
import sys, os, re
import cv2, numpy as np, pytesseract
from .common import jload, page_of

def main(wd):
    img = cv2.imread(os.path.join(wd, 'big.png')); H, W = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    offs = jload(os.path.join(wd, 'offs.json'))
    boxes = [c['box'] for c in jload(os.path.join(wd, 'cands.json'))]
    words = []
    step, ov = 2400, 400
    for top in range(0, H, step):
        g = gray[top:min(H, top + step + ov)]
        for src in (g, 255 - g):           # dark text on light, and light text on dark
            d = pytesseract.image_to_data(src, config='--psm 11', output_type=pytesseract.Output.DICT)
            for k, t in enumerate(d['text']):
                t = t.strip()
                if float(d['conf'][k]) < 75 or not re.fullmatch(r"[A-Za-z][A-Za-z'.,!?\-]*", t) or len(t) < 2:
                    continue
                x, y, w, h = d['left'][k], d['top'][k] + top, d['width'][k], d['height'][k]
                if h < 12 or 'VORTEX' in t.upper() or 'MANGA' in t.upper():
                    continue
                cx, cy = x + w / 2, y + h / 2
                if any(b[0] <= cx <= b[2] and b[1] <= cy <= b[3] for b in boxes):
                    continue
                if any(abs(cx - (o[0] + o[2] / 2)) < 8 and abs(cy - (o[1] + o[3] / 2)) < 8 for o in words):
                    continue
                words.append((x, y, w, h, t))
    words.sort(key=lambda r: (r[1], r[0]))
    groups = []
    for wd_ in words:
        x, y, w, h, t = wd_
        for gp in groups:
            gx0, gy0, gx1, gy1 = gp['r']
            if y < gy1 + 1.2 * h and y + h > gy0 - 1.2 * h and x < gx1 + 3 * h and x + w > gx0 - 3 * h:
                gp['r'] = [min(gx0, x), min(gy0, y), max(gx1, x + w), max(gy1, y + h)]; gp['t'].append(t); break
        else:
            groups.append(dict(r=[x, y, x + w, y + h], t=[t]))
    groups = [g for g in groups if sum(len(t) for t in g['t']) >= 4 and any(len(t) >= 3 for t in g['t'])]
    for gp in groups:
        x0, y0, x1, y1 = gp['r']; p = page_of(offs, y0); o = offs[p - 1][0]
        lum = float(gray[y0:y1, x0:x1].mean())
        pad = max(8, (y1 - y0) // 6)
        print(f"page {p}  rect [{max(0,x0-pad)},{y0-o-pad},{min(W,x1+pad)},{y1-o+pad}]  lum {lum:.0f}  | {' '.join(gp['t'])}")

if __name__ == '__main__':
    main(sys.argv[1])

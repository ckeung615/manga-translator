"""Step 2: stitch pages, find speech bubbles, and make review sheets.

usage: python3 -m mt.detect <workdir>
Outputs in <workdir>:
  big.png            all pages stitched vertically (same width)
  offs.json          [y_offset, height] per page
  cands.json         bubble candidates: id, box [x0,y0,x1,y1], page
  review/overview_NN.jpg  low-res strips, labelled '#page yOFFSET', to spot text outside bubbles
  review/bubbles_NN.jpg  bubble crops labelled "id (pPAGE)"
"""
import sys, os, glob
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from .common import jsave, page_of

def stitch(wd):
    files = sorted(f for f in glob.glob(os.path.join(wd, 'img', '*')) if not f.endswith('.json'))
    ims = []
    for f in files:
        try:
            ims.append(Image.open(f).convert('RGB'))
        except Exception as e:
            print('skip', f, e)
    W = max(set(i.width for i in ims), key=[i.width for i in ims].count)
    ims = [i if i.width == W else i.resize((W, round(i.height * W / i.width)), Image.LANCZOS) for i in ims]
    H = sum(i.height for i in ims)
    big = Image.new('RGB', (W, H), 'white'); offs = []; y = 0
    for i in ims:
        big.paste(i, (0, y)); offs.append((y, i.height)); y += i.height
    big.save(os.path.join(wd, 'big.png'))
    jsave(offs, os.path.join(wd, 'offs.json'))
    return ims, offs

def holes_of(sub, area, allow_edge_x):
    h, w = sub.shape
    inv = (1 - sub).astype(np.uint8)
    m, l2, s2, _ = cv2.connectedComponentsWithStats(inv, connectivity=8)
    hp = nh = 0
    for j in range(1, m):
        hx, hy, hw, hh, ha = s2[j]
        if hy == 0 or hy + hh >= h or ha > 0.25 * area:
            continue
        if (hx == 0 and not allow_edge_x[0]) or (hx + hw >= w and not allow_edge_x[1]):
            continue
        hp += ha; nh += 1
    return hp, nh

def detect(wd, offs):
    img = cv2.imread(os.path.join(wd, 'big.png'))
    H, W = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    white = (gray >= 205).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(white, connectivity=4)
    s = W / 800.0
    cands = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < 2500 * s * s or a > 400000 * s * s or w < 60 * s or h < 40 * s:
            continue
        left, right = x <= 1, x + w >= W - 1
        sub = (lab[y:y + h, x:x + w] == i).astype(np.uint8)
        hp, nh = holes_of(sub, a, (left, right))
        if nh < 3 or hp < 150 * s * s:
            continue
        ratio = hp / (a + hp)
        if ratio < 0.015 or ratio > 0.6:
            continue
        cands.append(dict(box=[int(x), int(y), int(x + w), int(y + h)], area=int(a), holes=int(hp)))
    cands.sort(key=lambda c: (c['box'][1], c['box'][0]))
    for k, c in enumerate(cands):
        c['id'] = k; c['page'] = page_of(offs, c['box'][1])
    jsave(cands, os.path.join(wd, 'cands.json'))
    return cands

def sheets(wd, ims, offs, cands):
    rd = os.path.join(wd, 'review'); os.makedirs(rd, exist_ok=True)
    for f in glob.glob(os.path.join(rd, '*.jpg')):
        os.remove(f)
    f40 = ImageFont.load_default(size=36)
    big = Image.open(os.path.join(wd, 'big.png'))
    W = big.width; seg = int(W * 3.2)
    # low-res overview: 8 tall segments per sheet. Dialogue is NOT meant to be read here (that is
    # what the bubble sheets are for); it is only for spotting big text outside bubbles.
    segs = []
    for p, (o, h) in enumerate(offs, 1):
        for y in range(0, h, seg):
            im = big.crop((0, o + y, W, o + min(h, y + seg)))
            segs.append((p, y, im.resize((W // 2, im.height // 2))))
    for k in range(0, len(segs), 8):
        grp = segs[k:k + 8]; w2 = W // 2
        c = Image.new('RGB', (w2 * len(grp) + 12 * (len(grp) - 1), seg // 2 + 44), 'white')
        d = ImageDraw.Draw(c); x = 0
        for p, y, im in grp:
            c.paste(im, (x, 44)); d.text((x + 6, 2), '#%d y%d' % (p, y), fill='red', font=f40); x += w2 + 12
        c.save(os.path.join(rd, 'overview_%02d.jpg' % (k // 8 + 1)), quality=80)
    CW, CH, cols, per = 280, 200, 7, 42
    f20 = ImageFont.load_default(size=20)
    for s0 in range(0, len(cands), per):
        grp = cands[s0:s0 + per]; rows = (len(grp) + cols - 1) // cols
        sh = Image.new('RGB', (cols * CW, rows * CH), '#888'); d = ImageDraw.Draw(sh)
        for k, c in enumerate(grp):
            x0, y0, x1, y1 = c['box']
            cr = big.crop((max(0, x0 - 10), max(0, y0 - 10), min(big.width, x1 + 10), y1 + 10))
            cr.thumbnail((CW - 8, CH - 30))
            cx, cy = (k % cols) * CW, (k // cols) * CH
            sh.paste(cr, (cx + 4, cy + 28))
            d.text((cx + 4, cy + 2), '%d (p%d y%d)' % (c['id'], c['page'], y0 - offs[c['page'] - 1][0]), fill='yellow', font=f20)
        sh.save(os.path.join(rd, 'bubbles_%02d.jpg' % (s0 // per + 1)), quality=85)

def main(wd):
    ims, offs = stitch(wd)
    cands = detect(wd, offs)
    sheets(wd, ims, offs, cands)
    print(f'{len(ims)} pages, {len(cands)} bubble candidates; review sheets in {wd}/review')

if __name__ == '__main__':
    main(sys.argv[1])

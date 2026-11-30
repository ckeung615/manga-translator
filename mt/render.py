"""Step 3: erase English text and typeset Chinese, then build one self-contained HTML.

usage: python3 -m mt.render <workdir> [output.html]
reads <workdir>/translations.json:
{
  "bubbles": {"12": "一句", "13": ["上面泡泡", "下面泡泡"]},   # candidate id -> text (list = several
                                                             #   text blocks stacked top-to-bottom in one bubble)
  "sfx": [12, 40],                                           # ids drawn big & bold (shouts, sound effects)
  "hard_clean": [81],                                        # ids whose English left blurry/grey ghosts
                                                             # (shadowed lettering): flatten the interior
  # any text may contain "\n" to force line breaks
  "manual": [                                                # text that is not inside a white bubble
    {"op": "cover",  "page": 96, "rect": [200,0,650,180], "shape": "rect|round|ellipse",
     "fill": "#0a0608", "text": "呢個就係……", "color": "#ffffff", "stroke": "#aa4600", "size": 80},
    {"op": "erase_bright", "page": 99, "rect": [...], "threshold": 200, "text": "...", "size": 140,
     "color": "#ffffff", "stroke": "#002840"},
    {"op": "erase_dark", "page": 15, "rect": [...], "threshold": 110, "text": "...", "color": "#1e2c3c"},
    {"op": "bubble", "page": 57, "rect": [...], "text": "啊啊啊！", "size": 110},  # draw a fresh white oval bubble
    {"op": "flatten", "page": 10, "rect": [...]}                                  # smooth away ghost text in a gradient
  ]
}
rect coordinates are relative to the page top (use mt.ruler to read them).
"""
import sys, os, io, base64, html
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from .common import jload, find_font

NOSTART = '，。、！？…）」—'

def hexcol(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def wrap(t, n):
    lines, cur = [], ''
    for ch in t:
        if len(cur) >= n and ch not in NOSTART:
            lines.append(cur); cur = ''
        cur += ch
    if cur:
        lines.append(cur)
    return lines

def fit(text, rw, rh, cap, minsize):
    if '\n' in text:
        L = text.split('\n')
        s = int(min(cap, rw / max(len(l) for l in L), rh / (len(L) * 1.18)))
        return max(s, minsize), L
    for s in range(cap, minsize - 1, -1):
        L = wrap(text, max(1, int(rw // s)))
        k = len(L)
        if k > 1:
            L2 = wrap(text, -(-len(text) // k))
            if len(L2) == k:
                L = L2
        if max(len(l) for l in L) * s <= rw * 1.04 and len(L) * s * 1.18 <= rh:
            return s, L
    return minsize, wrap(text, max(1, int(rw // minsize)))

def run(mask, y, x, axis):
    line = mask[y] if axis == 0 else mask[:, x]
    a = b = x if axis == 0 else y
    while a > 0 and line[a - 1]: a -= 1
    while b < len(line) - 1 and line[b + 1]: b += 1
    return a, b

class Renderer:
    def __init__(self, wd):
        self.wd = wd
        self.img = cv2.imread(os.path.join(wd, 'big.png'))
        self.gray = cv2.cvtColor(self.img, cv2.COLOR_BGR2GRAY)
        self.offs = jload(os.path.join(wd, 'offs.json'))
        self.cands = {c['id']: c for c in jload(os.path.join(wd, 'cands.json'))}
        self.scale = self.img.shape[1] / 800.0
        self.tasks = []

    def bubble(self, cid, texts, sfx, hard=False):
        img, gray, sc = self.img, self.gray, self.scale
        x0, y0, x1, y1 = self.cands[cid]['box']
        g = gray[y0:y1, x0:x1]
        n, lab, st, _ = cv2.connectedComponentsWithStats((g >= 205).astype(np.uint8), connectivity=4)
        i = 1 + int(np.argmax(st[1:, 4])); comp = (lab == i).astype(np.uint8)
        n2, lab2, st2, _ = cv2.connectedComponentsWithStats((g >= 150).astype(np.uint8), connectivity=4)
        ids = np.unique(lab2[comp > 0]); ids = ids[ids > 0]
        if len(ids) == 1 and st2[ids[0], 4] < 1.6 * comp.sum():
            comp = (lab2 == ids[0]).astype(np.uint8)
        cx, cy, cw, ch = cv2.boundingRect(comp); ca = comp.sum()
        h, w = comp.shape
        m, l2, s2, _ = cv2.connectedComponentsWithStats(1 - comp, connectivity=8)
        holes = np.zeros_like(comp)
        for j in range(1, m):
            hx, hy, hw, hh, ha = s2[j]
            if hy == 0 or hy + hh >= h or ha > 0.35 * ca or hh > 0.85 * ch:
                continue
            if (hx == 0 and x0 > 1) or (hx + hw >= w and x1 < img.shape[1] - 1):
                continue
            holes[l2 == j] = 1
        if holes.sum() == 0:
            print('warning: no text found in bubble', cid); return
        full = comp | holes
        reg = img[y0:y1, x0:x1]
        hp = reg[holes > 0].astype(float); gg = hp.mean(1)
        col = tuple(int(v) for v in hp[gg <= np.percentile(gg, 40)].mean(0)[::-1])
        k5 = max(3, int(5 * sc)) | 1
        mask = cv2.dilate(holes, np.ones((k5, k5), np.uint8)) & cv2.dilate(full, np.ones((3, 3), np.uint8))
        out = cv2.inpaint(reg, mask * 255, 4, cv2.INPAINT_TELEA)
        med = cv2.medianBlur(out, 21)
        inner = cv2.erode(full, np.ones((9, 9), np.uint8)) > 0
        sel = inner & (np.abs(out.astype(int) - med.astype(int)).max(2) > 18)
        out[sel] = med[sel]
        if hard:  # blurred/shadowed lettering: flatten every row of the bubble interior to its median colour
            for r in np.nonzero(inner.any(1))[0]:
                cols_r = np.nonzero(inner[r])[0]
                med_r = np.median(out[r, cols_r], axis=0)
                dev = np.abs(out[r, cols_r].astype(int) - med_r).max(1) > 10
                out[r, cols_r[dev]] = med_r
        img[y0:y1, x0:x1] = out
        rows = np.nonzero(holes.any(1))[0]
        groups = [rows]
        if len(texts) > 1:
            gaps = sorted(((rows[k + 1] - rows[k], k) for k in range(len(rows) - 1)), reverse=True)[:len(texts) - 1]
            groups, s0 = [], 0
            for _, k in sorted(gaps, key=lambda q: q[1]):
                groups.append(rows[s0:k + 1]); s0 = k + 1
            groups.append(rows[s0:])
        for t, gr in zip(texts, groups):
            cols = np.nonzero(holes[gr.min():gr.max() + 1].any(0))[0]
            tcx = int((cols.min() + cols.max()) / 2); tcy = int((gr.min() + gr.max()) / 2)
            if not full[tcy, tcx]:
                ys, xs = np.nonzero(holes[gr.min():gr.max() + 1]); tcy = int(np.median(ys)) + gr.min(); tcx = int(np.median(xs))
            c, d = run(full, tcy, tcx, 1)
            if len(texts) > 1:
                span = gr.max() - gr.min()
                c = max(c, gr.min() - int(0.25 * span) - 10); d = min(d, gr.max() + int(0.25 * span) + 10)
            tcy2 = (c + d) / 2
            a2, b2 = run(full, int(tcy2), tcx, 0)
            s, L = fit(t, 0.80 * (b2 - a2), 0.74 * (d - c), int((110 if sfx else 46) * sc), int(14 * sc))
            self.tasks.append(dict(x=x0 + (a2 + b2) / 2, y=y0 + tcy2, s=s, L=L, col=col, stroke=None, bold=sfx))

    def manual(self, m):
        img, sc = self.img, self.scale
        o = self.offs[m['page'] - 1][0]
        x0, y0, x1, y1 = m['rect']; y0 += o; y1 += o
        op = m['op']; reg = img[y0:y1, x0:x1]
        color = hexcol(m.get('color', '#ffffff')); stroke = hexcol(m['stroke']) if m.get('stroke') else None
        if op == 'flatten':
            r = reg.astype(int); mid = slice(r.shape[1] // 3, 2 * r.shape[1] // 3)
            for k in range(r.shape[0]):
                r[k, :] = np.median(r[k, mid], axis=0)
            img[y0:y1, x0:x1] = r.astype(np.uint8); return
        if op == 'cover':
            fill = hexcol(m.get('fill', '#000000'))[::-1]
            shape = m.get('shape', 'round'); mk = np.zeros(reg.shape[:2], np.uint8); hh, ww = mk.shape
            if shape == 'ellipse':
                cv2.ellipse(mk, (ww // 2, hh // 2), (ww // 2, hh // 2), 0, 0, 360, 1, -1)
            elif shape == 'round':
                r = min(hh, ww) // 4
                cv2.rectangle(mk, (r, 0), (ww - r, hh), 1, -1); cv2.rectangle(mk, (0, r), (ww, hh - r), 1, -1)
                for c in [(r, r), (ww - r, r), (r, hh - r), (ww - r, hh - r)]:
                    cv2.circle(mk, c, r, 1, -1)
            else:
                mk[:] = 1
            reg[mk > 0] = fill
        elif op == 'erase_bright':
            t = m.get('threshold', 200)
            mk = ((reg[:, :, 0] > t) & (reg[:, :, 1] > t) & (reg[:, :, 2] > t)).astype(np.uint8)
            mk = cv2.dilate(mk, np.ones((7, 7), np.uint8))
            img[y0:y1, x0:x1] = cv2.inpaint(reg, mk * 255, 6, cv2.INPAINT_TELEA)
        elif op == 'erase_dark':
            t = m.get('threshold', 110)
            mk = (cv2.cvtColor(reg, cv2.COLOR_BGR2GRAY) < t).astype(np.uint8)
            mk = cv2.dilate(mk, np.ones((7, 7), np.uint8))
            img[y0:y1, x0:x1] = cv2.inpaint(reg, mk * 255, 6, cv2.INPAINT_TELEA)
        elif op == 'bubble':
            cx, cy, ax, ay = (x0 + x1) // 2, (y0 + y1) // 2, (x1 - x0) // 2, (y1 - y0) // 2
            cv2.ellipse(img, (cx, cy), (ax, ay), 0, 0, 360, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.ellipse(img, (cx, cy), (ax, ay), 0, 0, 360, (0, 0, 0), max(2, int(3 * sc)), cv2.LINE_AA)
            color = hexcol(m.get('color', '#000000'))
        if m.get('text'):
            pad = 0.72 if op == 'bubble' else 0.92
            cap = int(m.get('size', 80) * sc) if 'size' in m else int(90 * sc)
            s, L = fit(m['text'], (x1 - x0) * pad, (y1 - y0) * pad, cap, int(14 * sc))
            self.tasks.append(dict(x=(x0 + x1) / 2, y=(y0 + y1) / 2, s=s, L=L, col=color, stroke=stroke, bold=True))

    def draw(self, font):
        pil = Image.fromarray(cv2.cvtColor(self.img, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pil)
        self.text_boxes = []
        for t in self.tasks:
            f = ImageFont.truetype(font, t['s']); lh = t['s'] * 1.18
            y = t['y'] - lh * len(t['L']) / 2
            for l in t['L']:
                w = d.textlength(l, font=f)
                self.text_boxes.append([int(t['x'] - w / 2) - 4, int(y) - 4, int(t['x'] + w / 2) + 4, int(y + lh) + 4])
                kw = dict(font=f, fill=t['col'])
                if t['stroke']:
                    kw.update(stroke_width=max(2, t['s'] // 12), stroke_fill=t['stroke'])
                else:
                    kw.update(stroke_width=max(1, t['s'] // 45) if t['bold'] else 1, stroke_fill=t['col'])
                d.text((t['x'] - w / 2, y), l, **kw); y += lh
        return pil

def build_html(pages, title, path):
    parts = []
    for im in pages:
        b = io.BytesIO(); im.save(b, 'JPEG', quality=85)
        parts.append('<img loading="lazy" alt="" src="data:image/jpeg;base64,%s">' % base64.b64encode(b.getvalue()).decode())
    doc = ('<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8">'
           '<meta name="viewport" content="width=device-width,initial-scale=1">'
           '<title>%s</title><style>body{margin:0;background:#111;color:#ddd;font-family:sans-serif}'
           'h1{font-size:16px;font-weight:normal;text-align:center;padding:12px}'
           'main{max-width:800px;margin:auto}img{width:100%%;display:block}</style></head>'
           '<body><h1>%s</h1><main>%s</main></body></html>') % (html.escape(title), html.escape(title), ''.join(parts))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(doc)

def main(wd, out_html=None):
    tr = jload(os.path.join(wd, 'translations.json'))
    meta = jload(os.path.join(wd, 'meta.json')) if os.path.exists(os.path.join(wd, 'meta.json')) else {}
    r = Renderer(wd)
    sfx = set(int(x) for x in tr.get('sfx', []))
    hard = set(int(x) for x in tr.get('hard_clean', []))
    for k, v in tr.get('bubbles', {}).items():
        cid = int(k)
        if cid not in r.cands:
            print('warning: unknown bubble id', cid); continue
        r.bubble(cid, [v] if isinstance(v, str) else v, cid in sfx, cid in hard)
    for m in tr.get('manual', []):
        r.manual(m)
    pil = r.draw(find_font())
    od = os.path.join(wd, 'out'); os.makedirs(od, exist_ok=True)
    pages = []
    for k, (o, h) in enumerate(r.offs):
        p = pil.crop((0, o, pil.width, o + h)); pages.append(p)
        p.save(os.path.join(od, '%03d.jpg' % (k + 1)), quality=88)
    from .common import jsave
    jsave(r.text_boxes, os.path.join(od, 'text_boxes.json'))
    title = tr.get('title') or meta.get('title', 'Translated')
    out_html = out_html or os.path.join(wd, 'translated.html')
    build_html(pages, title, out_html)
    print('wrote', out_html, '(%.1f MB)' % (os.path.getsize(out_html) / 1e6))

if __name__ == '__main__':
    main(*sys.argv[1:])

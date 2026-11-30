"""Shared helpers: paths, fonts, page offsets."""
import json, os, glob, subprocess
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

FONT_CANDIDATES = [
    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
]

def find_font():
    for f in FONT_CANDIDATES:
        if os.path.exists(f):
            return f
    out = subprocess.run(['fc-list', ':lang=zh-tw', 'file'], capture_output=True, text=True).stdout
    for line in out.splitlines():
        p = line.split(':')[0].strip()
        if p:
            return p
    raise SystemExit('No Chinese font found. Install one: apt-get install -y fonts-wqy-zenhei')

def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)

def jsave(obj, p):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)

def page_of(offs, y):
    """1-based page number containing big-image y."""
    return max(i for i, (o, h) in enumerate(offs) if o <= y) + 1

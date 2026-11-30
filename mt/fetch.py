"""Step 1: download a chapter page and its comic images.

usage: python3 -m mt.fetch <chapter-url> <workdir>
"""
import sys, os, re, html, collections, subprocess, concurrent.futures as cf
from urllib.parse import urljoin, urlparse
from .common import jsave

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'

def curl(url, out, referer=None):
    cmd = ['curl', '-sSL', '--fail', '--retry', '3', '-A', UA, '-o', out]
    if referer:
        cmd += ['-e', referer]
    subprocess.run(cmd + [url], check=True)

def main(url, wd):
    os.makedirs(os.path.join(wd, 'img'), exist_ok=True)
    page = os.path.join(wd, 'page.html')
    curl(url, page)
    src = open(page, encoding='utf-8', errors='replace').read()
    title = re.search(r'<title>(.*?)</title>', src, re.S)
    title = html.unescape(title.group(1).strip()) if title else urlparse(url).path.strip('/')
    urls = []
    for tag in re.findall(r'<img\b[^>]*>', src, re.I):
        for attr in ('data-src', 'data-lazy-src', 'data-original', 'src'):
            m = re.search(attr + r'\s*=\s*["\']([^"\']+)["\']', tag, re.I)
            if m and not m.group(1).startswith('data:'):
                urls.append(urljoin(url, html.unescape(m.group(1).strip())))
                break
    urls = [u for u in urls if re.search(r'\.(jpe?g|png|webp|avif)(\?|$)', u, re.I)]
    # chapter images share one directory; keep the most common directory, in page order
    dirs = collections.Counter(u.rsplit('/', 1)[0] for u in urls)
    if not dirs:
        raise SystemExit('No images found on page')
    top = dirs.most_common(1)[0][0]
    seen, imgs = set(), []
    for u in urls:
        if u.rsplit('/', 1)[0] == top and u not in seen:
            seen.add(u); imgs.append(u)
    print(f'{len(imgs)} images from {top}')
    def dl(a):
        i, u = a
        ext = os.path.splitext(urlparse(u).path)[1] or '.jpg'
        p = os.path.join(wd, 'img', f'{i+1:03d}{ext}')
        curl(u, p, referer=url)
        return p
    with cf.ThreadPoolExecutor(12) as ex:
        files = list(ex.map(dl, enumerate(imgs)))
    jsave(dict(url=url, title=title, images=imgs, files=files), os.path.join(wd, 'meta.json'))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])

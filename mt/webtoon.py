"""Look up a series on LINE WEBTOON to get OFFICIAL titles and character names.

usage:
  python3 -m mt.webtoon search "<title words>"            # English and/or Chinese keywords
      -> lines: <lang> <title_no> <official title> <list url>
  python3 -m mt.webtoon episode <lang> <title_no> <episode_no> <workdir>
      -> downloads that episode's images into <workdir>/img and runs mt.detect, so the bubble
         sheets in <workdir>/review/ can be read for the official spellings of names.
Hosts needed on the network allowlist: www.webtoons.com, webtoon-phinf.pstatic.net
"""
import sys, os, re, html, subprocess, concurrent.futures as cf
from urllib.parse import quote

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'

def get(url, out=None, ref=None):
    cmd = ['curl', '-sSL', '--fail', '-A', UA] + (['-e', ref] if ref else []) + (['-o', out] if out else []) + [url]
    r = subprocess.run(cmd, capture_output=True, text=out is None)
    return r.stdout if out is None else r.returncode == 0

def search(q):
    for lang in ('zh-hant', 'en'):
        src = get(f'https://www.webtoons.com/{lang}/search?keyword={quote(q)}') or ''
        for m in re.finditer(r'href="(https://www\.webtoons\.com/%s/[^"]+/list\?title_no=(\d+))"(.*?)<strong class="title">([^<]+)' % lang, src, re.S):
            if '/canvas/' in m.group(1):   # fan-made uploads, not official
                continue
            print(lang, m.group(2), html.unescape(m.group(4)).strip(), m.group(1))

def episode(lang, title_no, ep, wd):
    os.makedirs(os.path.join(wd, 'img'), exist_ok=True)
    src = get(f'https://www.webtoons.com/{lang}/x/x/x/viewer?title_no={title_no}&episode_no={ep}') or ''
    urls = [u for u in re.findall(r'class="_images[^>]*data-url="([^"]+)"', src) if 'warning' not in u]
    if not urls:
        sys.exit('No images (episode locked, wrong number, or blocked host)')
    with cf.ThreadPoolExecutor(12) as ex:
        list(ex.map(lambda a: get(a[1], os.path.join(wd, 'img', '%03d.jpg' % a[0]), 'https://www.webtoons.com/'), enumerate(urls)))
    subprocess.run([sys.executable, '-m', 'mt.detect', wd])

if __name__ == '__main__':
    if sys.argv[1] == 'search':
        search(' '.join(sys.argv[2:]))
    else:
        episode(*sys.argv[2:6])

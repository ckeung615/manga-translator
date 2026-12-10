"""Turn a series catalog page (list of all chapters) into chapter URLs.

usage: python3 -m mt.catalog <catalog_url> <from> [<to>]
Prints one chapter URL per line, in chapter order, for chapters from..to (inclusive).
Works on WordPress manga themes (kingofshojo, lagoonscans, ...) and any page whose chapter
links end in '...chapter-<n>/' or '.../chapter/<n>'.
"""
import sys, re, html, subprocess
from urllib.parse import urljoin

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'

def chapters(url):
    src = subprocess.run(['curl', '-sSL', '--fail', '-A', UA, url], capture_output=True, text=True, check=True).stdout
    found = {}
    for h in re.findall(r'href=["\']([^"\']+)["\']', src):
        u = urljoin(url, html.unescape(h))
        m = re.search(r'chapter[-/_]?(\d+(?:\.\d+)?)/?(?:[?#].*)?$', u, re.I)
        if m:
            n = float(m.group(1))
            found.setdefault(n, u.split('#')[0])
    return found

def main(url, a, b=None):
    a = float(a); b = float(b) if b else a
    found = chapters(url)
    if not found:
        sys.exit('No chapter links found on catalog page')
    for n in sorted(found):
        if a <= n <= b:
            print(found[n])
    missing = [x for x in range(int(a), int(b) + 1) if float(x) not in found]
    if missing:
        print('MISSING', ' '.join(map(str, missing)), file=sys.stderr)

if __name__ == '__main__':
    main(*sys.argv[1:4])

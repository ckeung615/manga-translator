"""Prepare several chapters at once (download + detect + off-bubble scan), so Claude can go
straight to reading. Accepts full URLs and/or a chapter range on a URL.

usage:
  python3 -m mt.batch <scratch_dir> <url> [<url> ...]
  python3 -m mt.batch <scratch_dir> "https://lagoonscans.com/star-embracing-swordmaster-chapter-149/" --to 152
  python3 -m mt.batch <scratch_dir> "https://kingofshojo.com/manga/star-embracing-swordmaster/" --from 140 --to 145
Writes <scratch_dir>/<slug>/ for each chapter and prints one line per chapter:
  READY <slug> <workdir> <pages> pages <bubbles> bubbles   or   FAIL <url> <reason>
"""
import sys, os, re, subprocess

def expand(urls, to):
    if to is None or len(urls) != 1:
        return urls
    u = urls[0]
    m = list(re.finditer(r'(\d+)(?!.*\d)', u))
    if not m:
        return urls
    m = m[-1]; a = int(m.group(1))
    return [u[:m.start()] + str(n) + u[m.end():] for n in range(a, int(to) + 1)]

def slug(u):
    s = re.sub(r'^https?://', '', u).strip('/')
    s = re.sub(r'[^A-Za-z0-9]+', '-', s)
    return s[-60:].strip('-')

def main(argv):
    root = argv[0]; rest = argv[1:]
    to = None
    if '--to' in rest:
        i = rest.index('--to'); to = rest[i + 1]; rest = rest[:i] + rest[i + 2:]
    frm = None
    if '--from' in rest:
        i = rest.index('--from'); frm = rest[i + 1]; rest = rest[:i] + rest[i + 2:]
    if len(rest) == 1 and re.search(r'/(manga|comics?|komik|series)/[^/]+/?$', rest[0]):
        # catalog page: pick chapters frm..to from its list
        from .catalog import chapters
        found = chapters(rest[0]); a = float(frm or to or 0); b = float(to or frm or 0)
        urls = [found[n] for n in sorted(found) if a <= n <= b]
        for x in range(int(a), int(b) + 1):
            if float(x) not in found:
                print('FAIL', f'{rest[0]} 第{x}話', 'not in catalog (not published yet?)', flush=True)
    else:
        urls = expand(rest, to)
    scans = []
    for u in urls:
        wd = os.path.join(root, slug(u)); os.makedirs(wd, exist_ok=True)
        r = subprocess.run([sys.executable, '-m', 'mt.fetch', u, wd], capture_output=True, text=True)
        if r.returncode:
            reason = (r.stderr.strip().splitlines() or ['?'])[-1]
            if '403' in r.stderr or 'tunnel' in r.stderr:
                reason += '  (blocked: site not on network allowlist, or Cloudflare check)'
            if '404' in r.stderr:
                reason += '  (chapter not published yet?)'
            print('FAIL', u, reason, flush=True); continue
        r = subprocess.run([sys.executable, '-m', 'mt.detect', wd], capture_output=True, text=True)
        line = [l for l in r.stdout.splitlines() if 'bubble candidates' in l]
        print('READY', slug(u), wd, (line[0].split(';')[0] if line else ''), flush=True)
        scans.append(subprocess.Popen([sys.executable, '-m', 'mt.scan', wd],
                                      stdout=open(os.path.join(wd, 'scan.txt'), 'w'), stderr=subprocess.DEVNULL))
    for p in scans:
        try:
            p.wait(timeout=600)
        except subprocess.TimeoutExpired:
            p.kill()
    print('SCAN DONE', flush=True)

if __name__ == '__main__':
    main(sys.argv[1:])

"""Prepare a translated chapter for the bookshelf artifact: re-encode out/NNN.jpg pages as
compact WebP (each < 20 MiB, usually < 1 MiB) into <wd>/shelf/, ready for Artifact asset upload.

usage: python3 -m mt.shelf <workdir>
Prints the file list (in page order) to pass to Artifact(asset: true, file_paths: [...]) in
batches of up to 25, then store the returned asset ids, in order, in chapters/<id>.pages.
"""
import sys, os, glob
from PIL import Image

def main(wd):
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'output', 'shelf', os.path.basename(os.path.normpath(wd))); os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(out, '*')):
        os.remove(f)
    files = []
    for p in sorted(glob.glob(os.path.join(wd, 'out', '*.jpg'))):
        im = Image.open(p).convert('RGB')
        # split very tall pages so each image stays light on phones
        step = 3000
        for k, y in enumerate(range(0, im.height, step)):
            dst = os.path.join(out, '%s_%02d.webp' % (os.path.basename(p)[:-4], k))
            im.crop((0, y, im.width, min(im.height, y + step))).save(dst, 'WEBP', quality=78, method=4)
            files.append(dst)
    total = sum(os.path.getsize(f) for f in files)
    print('FILES', len(files), 'TOTAL_MB', round(total / 1e6, 1))
    for f in files:
        print(f)

if __name__ == '__main__':
    main(sys.argv[1])

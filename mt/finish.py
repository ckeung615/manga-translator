"""Render, QA and publish one chapter.

usage: python3 -m mt.finish <workdir> "<作品名>_第N話_中文"
Renders, runs QA, copies the HTML to <repo>/output/<name>.html and prints its path.
"""
import sys, os, shutil, subprocess

def main(wd, name):
    subprocess.run([sys.executable, '-m', 'mt.render', wd], check=True)
    subprocess.run([sys.executable, '-m', 'mt.qa', wd])
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'output')
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, name + '.html')
    shutil.copy(os.path.join(wd, 'translated.html'), dst)
    print('OUTPUT', dst)

if __name__ == '__main__':
    main(*sys.argv[1:3])

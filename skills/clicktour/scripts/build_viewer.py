#!/usr/bin/env python3
"""Rebuild assets/viewer.html (the no-shell page) from the current template, exporter and example project.

usage: build_viewer.py                write assets/viewer.html (the bundled no-shell player; tests compare against it)
       build_viewer.py --out FILE     write the same page to FILE instead, leaving assets/viewer.html alone
       build_viewer.py --check        exit 1 if the checked-in file is out of date
To build a player for your own project use build_preview.py project.json out.html.
Run it after any change to template.html, export-addon.html, mp4-muxer.js or the fonts.
"""
import os
import re
import subprocess
import sys
import tempfile

from _common import ASSETS, HERE, read_text

VIEWER = os.path.join(ASSETS, 'viewer.html')
EXAMPLE = os.path.join(HERE, '..', 'examples', 'acme-tasks', 'project.json')


def comparable(text):
    """Image bytes differ between Pillow builds, so the comparison ignores the pixel data."""
    return re.sub(r'data:image/(?:webp|jpeg|png);base64,[A-Za-z0-9+/=]+', 'data:image', text)


def build(out):
    subprocess.run([sys.executable, os.path.join(HERE, 'build_preview.py'), EXAMPLE, out], check=True)


if __name__ == '__main__':
    if '-h' in sys.argv or '--help' in sys.argv:
        print(__doc__)
        sys.exit(0)
    if '--out' in sys.argv:
        i = sys.argv.index('--out')
        if i + 1 >= len(sys.argv):
            sys.exit('error: --out needs a file name')
        build(sys.argv[i + 1])
        print('wrote ' + sys.argv[i + 1])
    elif '--check' in sys.argv:
        with tempfile.TemporaryDirectory() as folder:
            fresh = os.path.join(folder, 'viewer.html')
            build(fresh)
            if comparable(read_text(fresh)) != comparable(read_text(VIEWER)):
                sys.exit('assets/viewer.html is out of date: run python scripts/build_viewer.py')
        print('assets/viewer.html is up to date')
    else:
        build(VIEWER)

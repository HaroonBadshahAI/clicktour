#!/usr/bin/env python3
"""Build the no-shell player (current template, exporter and example project) as one HTML file.

usage: build_viewer.py                write clicktour-viewer.html in the current folder
       build_viewer.py --out FILE     write it to FILE instead
The file is not stored in the plugin: attach it to each GitHub release so people without a shell can download it.
To build a player for your own project use build_preview.py project.json out.html.
"""
import os
import subprocess
import sys

from _common import HERE

EXAMPLE = os.path.join(HERE, '..', 'examples', 'acme-tasks', 'project.json')


def build(out):
    subprocess.run([sys.executable, os.path.join(HERE, 'build_preview.py'), EXAMPLE, out], check=True)


if __name__ == '__main__':
    if '-h' in sys.argv or '--help' in sys.argv:
        print(__doc__)
        sys.exit(0)
    out = 'clicktour-viewer.html'
    if '--out' in sys.argv:
        i = sys.argv.index('--out')
        if i + 1 >= len(sys.argv):
            sys.exit('error: --out needs a file name')
        out = sys.argv[i + 1]
    build(out)
    print('wrote ' + out)

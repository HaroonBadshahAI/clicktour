#!/usr/bin/env python3
"""What changed between two consecutive screenshots? Evidence for the action that links them.

  diff_shots.py before.png after.png [--out overlay.png] [--json]

Lists the regions whose pixels differ, largest first, in the ORIGINAL pixels of `before`. Use it to
  - confirm two shots really are consecutive steps of one task (a typed value, a toggled switch, an opened dialog show up as regions),
  - find the control the user acted on (the first change usually sits at the control; the rest is the result),
  - decide whether a step is a click (small region, then a big new one) or a typing step (one field changes).
If nothing differs, the shots are the same state: do not invent an action between them. If almost everything
differs, it is a new screen: describe the navigation (tab, menu, link) that leads there, from what you can see.
Needs Pillow + numpy. Images of different sizes are compared after resizing `after` to `before` (reported)."""
import _common  # noqa: F401  (console encoding and wildcards)
import argparse
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

CELL = 8
THRESH = 28      # per-channel difference that counts as changed
MIN_CELLS = 3    # ignore specks (cursor blink, anti-aliasing)


def regions(a, b):
    d = (np.abs(a.astype(int) - b.astype(int)).max(axis=-1) > THRESH)
    H, W = d.shape
    gh, gw = (H + CELL - 1) // CELL, (W + CELL - 1) // CELL
    pad = np.zeros((gh * CELL, gw * CELL), bool)
    pad[:H, :W] = d
    cells = pad.reshape(gh, CELL, gw, CELL).any(axis=(1, 3))
    # union neighbouring changed cells (within 2 cells) into regions
    seen = np.zeros_like(cells)
    out = []
    for gy in range(gh):
        for gx in range(gw):
            if not cells[gy, gx] or seen[gy, gx]:
                continue
            stack, members = [(gy, gx)], []
            seen[gy, gx] = True
            while stack:
                cy, cx = stack.pop()
                members.append((cy, cx))
                for ny in range(max(0, cy - 2), min(gh, cy + 3)):
                    for nx in range(max(0, cx - 2), min(gw, cx + 3)):
                        if cells[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
            if len(members) < MIN_CELLS:
                continue
            ys = [m[0] for m in members]
            xs = [m[1] for m in members]
            x0, y0 = min(xs) * CELL, min(ys) * CELL
            x1, y1 = min(W, (max(xs) + 1) * CELL), min(H, (max(ys) + 1) * CELL)
            out.append({'box': [x0, y0, x1 - x0, y1 - y0], 'changed_px': int(d[y0:y1, x0:x1].sum())})
    return sorted(out, key=lambda r: -r['changed_px']), float(d.mean())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('before')
    ap.add_argument('after')
    ap.add_argument('--out')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    A = Image.open(a.before).convert('RGB')
    B = Image.open(a.after).convert('RGB')
    note = ''
    if A.size != B.size:
        note = f'sizes differ ({A.size} vs {B.size}); `after` resized to `before`'
        B = B.resize(A.size, Image.LANCZOS)
    regs, frac = regions(np.asarray(A), np.asarray(B))
    verdict = 'identical' if not regs else ('new screen' if frac > 0.45 else 'same screen, partial change')
    if a.json:
        print(json.dumps({'verdict': verdict, 'changed_fraction': round(frac, 3), 'note': note, 'regions': regs}, indent=1))
    else:
        print(f'{verdict}: {frac * 100:.1f}% of pixels changed' + (f' ({note})' if note else ''))
        for i, r in enumerate(regs[:12], 1):
            print(f'  {i}. box={r["box"]}  changed={r["changed_px"]}px')
        if len(regs) > 12:
            print(f'  ... {len(regs) - 12} more')
    if a.out:
        ov = B.copy()
        dr = ImageDraw.Draw(ov)
        for i, r in enumerate(regs[:12], 1):
            x, y, w, h = r['box']
            dr.rectangle([x, y, x + w, y + h], outline=(230, 40, 40), width=3)
            dr.text((x + 4, y + 4), str(i), fill=(230, 40, 40))
        ov.save(a.out)
        print('wrote', a.out)
    sys.exit(0)


if __name__ == '__main__':
    main()

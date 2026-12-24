#!/usr/bin/env python3
"""Find the app's own logo in the screenshots and save it as a transparent PNG for the animated graphics.

  python3 logo.py find img/*.png --out logo_candidates.png     # list likely logos (looks at the header / sidebar top-left)
  python3 logo.py crop img/board.png --box 16,22,30,30 --out img/logo.png [--write project.json]
  python3 logo.py use my-logo.png --out img/logo.png [--write project.json]   # a logo file the user supplied wins over a crop

`find` prints numbered candidate boxes (x,y,w,h in the original pixels) and draws them on a sheet: LOOK at the sheet, pick the real logo, then
run `crop` with its box. Auto-detection is only an aid; wordmarks that are plain text and busy artwork may need a hand-picked box.
`crop` / `use` remove a flat background (so the mark sits on any theme), enlarge small marks to at least 160 px, and with `--write`
set brand.logo and, when the mark has a vivid colour, brand.accent from it (the logo colour is the first choice; other UI colours follow
from palette.py). Screenshot pixels are never changed: the logo is copied out, not edited in place.
"""
import argparse
import colorsys
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

from _common import save_project
from palette import contrast_white, hexc, tune


def region(im):
    w, h = im.size
    return (0, 0, min(w, max(int(w * 0.32), 260)), min(h, max(int(h * 0.16), 110)))


def dilate(m, k):
    """Grow every True pixel by k//2 in each direction (numpy only, so the script needs no OpenCV)."""
    r = k // 2
    h, w = m.shape
    p = np.pad(m, r)
    out = np.zeros_like(m)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out |= p[dy:dy + h, dx:dx + w]
    return out


def components(m):
    """Connected blobs of a small boolean mask, as (ys, xs) index arrays."""
    h, w = m.shape
    seen = np.zeros_like(m)
    for y in range(h):
        for x in range(w):
            if m[y, x] and not seen[y, x]:
                stack, ys, xs = [(y, x)], [], []
                seen[y, x] = True
                while stack:
                    cy, cx = stack.pop()
                    ys.append(cy); xs.append(cx)
                    for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
                yield np.array(ys), np.array(xs)


def find(im):
    """Candidate logo boxes (x, y, w, h) near the top-left of one screenshot, best first."""
    x0, y0, x1, y1 = region(im)
    a = np.asarray(im.convert('RGB'))[y0:y1, x0:x1].astype(np.int16)
    # background = the most common colour of the strip
    flat = (a // 6).reshape(-1, 3)
    vals, cnt = np.unique(flat, axis=0, return_counts=True)
    bg = vals[cnt.argmax()] * 6 + 3
    diff = np.abs(a - bg).sum(axis=2)
    mask = (diff > 40).astype(np.uint8)
    k = max(3, int(min(a.shape[:2]) * 0.05) | 1)
    glued = dilate(mask > 0, k)
    out = []
    for ys0, xs0 in components(glued):
        # undo the dilation padding with the real ink inside
        sel = mask[ys0, xs0] > 0
        ys, xs = ys0[sel], xs0[sel]
        if len(xs) < 30:
            continue
        bx, by, bw, bh = int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
        ink = np.zeros((bh, bw), bool)
        ink[ys - by, xs - bx] = True
        if not (14 <= bw <= 220 and 14 <= bh <= 220):
            continue
        ar = bw / bh
        if not 0.55 <= ar <= 1.8:  # words and menus are wide; a logo mark is roughly square
            continue
        fill = ink.mean()
        patch = a[by:by + bh, bx:bx + bw]
        sat = np.mean([colorsys.rgb_to_hls(*(p / 255))[2] for p in patch.reshape(-1, 3)[::7]]) if patch.size else 0
        # prefer: coloured, solid, near the top-left corner, squarish
        score = 2.0 * sat + 1.2 * fill + 0.8 * (1 - abs(1 - ar)) - 0.004 * (bx + by)
        out.append((score, (int(bx + x0), int(by + y0), int(bw), int(bh))))
    out.sort(reverse=True)
    return [b for _, b in out[:4]]


def clean(im):
    """Make a flat background transparent (flood from the corners) and trim."""
    im = im.convert('RGBA')
    a = np.asarray(im).astype(np.int16)
    h, w = a.shape[:2]
    corners = [a[0, 0], a[0, w - 1], a[h - 1, 0], a[h - 1, w - 1]]
    c0 = corners[0]
    if im.getchannel('A').getextrema()[0] < 250:
        return trim(im)  # already has transparency
    if all(np.abs(c[:3] - c0[:3]).sum() < 36 for c in corners):
        near = (np.abs(a[:, :, :3] - c0[:3]).sum(axis=2) < 34).astype(np.uint8)
        seen = np.zeros((h, w), np.uint8)
        stack = [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]
        while stack:
            y, x = stack.pop()
            if y < 0 or x < 0 or y >= h or x >= w or seen[y, x] or not near[y, x]:
                continue
            seen[y, x] = 1
            stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
        arr = np.asarray(im).copy()
        arr[:, :, 3] = np.where(seen > 0, 0, 255)
        im = Image.fromarray(arr, 'RGBA')
    return trim(im)


def trim(im):
    box = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    return im.crop(box) if box else im


def finish(im, out, minside=160):
    im = clean(im)
    w, h = im.size
    note = ''
    if max(w, h) < minside:
        f = minside / max(w, h)
        im = im.resize((round(w * f), round(h * f)), Image.LANCZOS)
        note = f'enlarged from {w}x{h}: small marks look soft, a hi-res logo file is better (use `logo.py use`)'
    elif max(w, h) > 512:
        f = 512 / max(w, h)
        im = im.resize((round(w * f), round(h * f)), Image.LANCZOS)
    pad = Image.new('RGBA', (max(im.size),) * 2, (0, 0, 0, 0))  # square canvas so every clip can place it the same way
    pad.paste(im, ((pad.width - im.width) // 2, (pad.height - im.height) // 2))
    pad.save(out)
    return pad, note


def dominant_vivid(im):
    """The logo's strongest colour as #RRGGBB, or None if it is grey/black/white."""
    a = np.asarray(im.convert('RGBA'))
    px = a[a[:, :, 3] > 200][:, :3].astype(int)
    if len(px) == 0:
        return None
    best, bn = None, 0
    bins = {}
    for r, g, b in px[::3]:
        h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if s >= 0.35 and 0.18 <= l <= 0.8:
            k = int(h * 24) % 24
            e = bins.setdefault(k, [0, 0, 0, 0])
            e[0] += 1; e[1] += r; e[2] += g; e[3] += b
    for e in bins.values():
        if e[0] > bn:
            bn, best = e[0], e
    if not best or bn < len(px[::3]) * 0.08:
        return None
    return '#%02X%02X%02X' % tuple(round(v / best[0]) for v in best[1:])


def write_brand(path, rel, color):
    with open(path, 'r', encoding='utf-8-sig') as f:
        P = json.load(f)
    b = P.setdefault('brand', {})
    b['logo'] = rel
    if color:
        r, g, bl = (int(color[i:i + 2], 16) for i in (1, 3, 5))
        if contrast_white((r, g, bl)) < 3.5:  # keep the logo's hue, darken only as far as white text needs
            h, l, sat = colorsys.rgb_to_hls(r / 255, g / 255, bl / 255)
            color = hexc(*tune(h, sat, l))
        b['accent'] = color
        b['accentFrom'] = 'logo'
    save_project(path, P)
    print('brand.logo =', rel, '| accent from logo =', color or '(logo has no vivid colour: palette.py colours stay)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('find')
    f.add_argument('images', nargs='+')
    f.add_argument('--out', default='logo_candidates.png')
    c = sub.add_parser('crop')
    c.add_argument('image')
    c.add_argument('--box', required=True, help='x,y,w,h in original pixels')
    c.add_argument('--out', required=True)
    c.add_argument('--write')
    u = sub.add_parser('use')
    u.add_argument('file')
    u.add_argument('--out', required=True)
    u.add_argument('--write')
    a = ap.parse_args()

    if a.cmd == 'find':
        tiles = []
        for p in a.images[:6]:
            im = Image.open(p).convert('RGB')
            boxes = find(im)
            print(p, '->', ', '.join(f'#{i + 1}: {b[0]},{b[1]},{b[2]},{b[3]}' for i, b in enumerate(boxes)) or 'no square mark found in the top-left (pick by eye)')
            x0, y0, x1, y1 = region(im)
            t = im.crop((x0, y0, x1, y1)).copy()
            d = ImageDraw.Draw(t)
            for i, (x, y, w, h) in enumerate(boxes):
                d.rectangle((x - x0 - 2, y - y0 - 2, x - x0 + w + 2, y - y0 + h + 2), outline=(255, 0, 90), width=2)
                d.text((x - x0, max(0, y - y0 - 14)), str(i + 1), fill=(255, 0, 90))
            tiles.append(t)
        W = max(t.width for t in tiles)
        sheet = Image.new('RGB', (W, sum(t.height + 6 for t in tiles)), (255, 255, 255))
        y = 0
        for t in tiles:
            sheet.paste(t, (0, y)); y += t.height + 6
        sheet.save(a.out)
        print('sheet', a.out, '(view it, pick the real logo, then run: logo.py crop <image> --box x,y,w,h --out img/logo.png --write project.json)')
        return

    if a.cmd == 'crop':
        x, y, w, h = [int(v) for v in a.box.split(',')]
        src = Image.open(a.image)
        if x < 0 or y < 0 or w < 4 or h < 4 or x + w > src.width or y + h > src.height:
            sys.exit(f'box {a.box} is outside the {src.width}x{src.height} image')
        pad = 2
        im = src.convert('RGBA').crop((max(0, x - pad), max(0, y - pad), min(src.width, x + w + pad), min(src.height, y + h + pad)))
    else:
        im = Image.open(a.file)
    # the vivid colour is read before enlarging so resampling never shifts it
    out_im, note = finish(im, a.out)
    color = dominant_vivid(out_im)
    print('saved', a.out, out_im.size, '| logo colour', color or 'none (grey/black/white mark)')
    if note:
        print('note:', note)
    if a.write:
        import os
        rel = os.path.relpath(a.out, os.path.dirname(os.path.abspath(a.write))).replace(os.sep, '/')
        write_brand(a.write, rel, color)


if __name__ == '__main__':
    main()

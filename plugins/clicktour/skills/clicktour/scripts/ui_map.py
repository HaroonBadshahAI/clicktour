#!/usr/bin/env python3
"""Element map of screenshots: every readable text on screen with an id and exact pixel box.

  ui_map.py a.png [b.png ...] --out screens.json [--overlay DIR]

Why: reading focus rectangles by eye from a grid is the main source of wrong highlight boxes. This reads the
text with Tesseract (OCR), snaps each text box outward to the button/chip/field that holds it when that control
has a solid fill, and writes ids like `board.e07`. Copy a box straight into a step's `focus`, and put the exact
text in the step's `target`. `--overlay` writes <name>.map.png with the ids drawn on, so you can look at it.

The agent fills in what OCR cannot know: `kind` (button | input | toggle | checkbox | tab | menu | link | icon |
text), `state` (on/off, selected, filled, disabled, empty) and which elements the screen is for. Controls with no
text (toggle switches, icon buttons) are not found by OCR: add them by hand with "manual": true and a box from the
grid sheet. Needs the `tesseract` command and Pillow + numpy. Every box is in the ORIGINAL image's pixels."""
import _common  # noqa: F401  (console encoding and wildcards)
import argparse
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageOps

CAP = 48          # how far a box may grow while looking for the edge of its control
TOL = 26          # colour distance that counts as "the fill changed"
MIN_CONF = 35


def _tsv(path):
    r = subprocess.run(['tesseract', path, 'stdout', '--psm', '11', 'tsv'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        sys.exit('tesseract failed: ' + r.stderr.strip()[:300])
    words = []
    for row in csv.DictReader(io.StringIO(r.stdout), delimiter='\t', quoting=csv.QUOTE_NONE):
        t = (row.get('text') or '').strip()
        try:
            conf = float(row['conf'])
        except (KeyError, ValueError):
            continue
        if t and conf >= MIN_CONF:
            words.append((int(row['left']), int(row['top']), int(row['width']), int(row['height']), t, conf))
    return words


def _add(words, extra):
    """Add words from another pass unless they overlap one already found (keep the more confident)."""
    for w in extra:
        x, y, ww, hh = w[:4]
        dup = False
        for k, o in enumerate(words):
            ix = min(x + ww, o[0] + o[2]) - max(x, o[0])
            iy = min(y + hh, o[1] + o[3]) - max(y, o[1])
            if ix > 0 and iy > 0 and ix * iy > 0.4 * min(ww * hh, o[2] * o[3]):
                dup = True
                if w[5] > o[5] + 10:
                    words[k] = w
                break
        if not dup:
            words.append(w)


def fill_words(path):
    """Text on solid coloured or dark fills (primary buttons, badges, dark bars): find each filled rectangle,
    keep only the pixels that differ from the fill, and read those. Needs OpenCV; silently skipped without it."""
    try:
        import cv2
    except ImportError:
        print('note: OpenCV not installed; text on coloured buttons may be missed (add such controls by hand)', file=sys.stderr)
        return []
    bgr = cv2.imread(path)
    if bgr is None:
        return []
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mask = (((hsv[..., 1] > 90) & (hsv[..., 2] > 60)) | (hsv[..., 2] < 70)).astype('uint8') * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    out = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if not (40 <= w <= 700 and 20 <= h <= 130 and w / h < 14 and area > 0.6 * w * h):
            continue
        crop = bgr[y + 2:y + h - 2, x + 2:x + w - 2]
        if crop.size == 0:
            continue
        fill = np.median(crop.reshape(-1, 3), axis=0)
        txt = (np.abs(crop.astype(int) - fill).max(axis=-1) > 90)
        if txt.sum() < 12:
            continue
        ys, xs = np.where(txt)
        bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        bw = np.where(txt, 0, 255).astype('uint8')
        bw = cv2.resize(bw, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        bw = cv2.copyMakeBorder(bw, 24, 24, 24, 24, cv2.BORDER_CONSTANT, value=255)
        tmp = os.path.join(tempfile.gettempdir(), '_ui_map_fill.png')
        cv2.imwrite(tmp, bw)
        r = subprocess.run(['tesseract', tmp, 'stdout', '--psm', '7', 'tsv'], capture_output=True, text=True, encoding='utf-8', errors='replace')
        ws = []
        for row in csv.DictReader(io.StringIO(r.stdout), delimiter='\t', quoting=csv.QUOTE_NONE):
            t = (row.get('text') or '').strip()
            try:
                c = float(row['conf'])
            except (KeyError, ValueError):
                continue
            if t and c >= 20:
                ws.append((t, c))
        if ws:
            text = ' '.join(t for t, _ in ws)
            out.append((int(x + 2 + bx0), int(y + 2 + by0), int(bx1 - bx0), int(by1 - by0), text, min(c for _, c in ws)))
    return out


def ocr_words(path):
    """Words with boxes. Three passes: as is, inverted (light text on dark), and text inside solid coloured fills."""
    words = _tsv(path)
    with Image.open(path) as raw:
        inv = ImageOps.invert(raw.convert('RGB'))
    tmp = os.path.join(tempfile.gettempdir(), '_ui_map_inv.png')
    inv.save(tmp)
    _add(words, _tsv(tmp))
    _add(words, fill_words(path))
    return words


def merge_lines(words):
    """Join neighbouring words of one line ("New" + "task") into one element; a word may join on either end."""
    words = sorted(words, key=lambda w: w[0])
    lines = []
    for x, y, w, h, t, c in words:
        cy = y + h / 2
        for ln in lines:
            lcy = ln['y'] + ln['h'] / 2
            m = max(h, ln['h'])
            gap = max(x - (ln['x'] + ln['w']), ln['x'] - (x + w))
            if abs(cy - lcy) < 0.6 * m and gap <= 1.0 * m and gap >= -6:
                nx0, ny0 = min(ln['x'], x), min(ln['y'], y)
                nx1, ny1 = max(ln['x'] + ln['w'], x + w), max(ln['y'] + ln['h'], y + h)
                left = x < ln['x']
                ln.update(x=nx0, y=ny0, w=nx1 - nx0, h=ny1 - ny0,
                          text=(t + ' ' + ln['text']) if left else (ln['text'] + ' ' + t), conf=min(ln['conf'], c))
                break
        else:
            lines.append({'x': x, 'y': y, 'w': w, 'h': h, 'text': t, 'conf': c})
    return sorted(lines, key=lambda l: (round(l['y'] / 12), l['x']))


def snap(arr, box):
    """Grow a text box outward while the pixels just outside are the same fill as right beside the text.
    Stops where the fill changes (the edge of a button, chip or field). Returns (box, found_edges)."""
    H, W = arr.shape[:2]
    x, y, w, h = box
    cy, cx = y + h // 2, x + w // 2
    bg = arr[cy, max(0, x - 3)].astype(int)
    l, t, r, b = x, y, x + w, y + h
    found = 0

    def same(line):
        return line.size and np.abs(line.astype(int) - bg).max(axis=-1).mean() < TOL and \
            (np.abs(line.astype(int) - bg).max(axis=-1) < TOL * 2).mean() > 0.9

    for _ in range(CAP):
        if l - 1 < 0 or not same(arr[t + (b - t) // 5: b - (b - t) // 5, l - 1]):
            found += 1 if l - 1 >= 0 else 0
            break
        l -= 1
    for _ in range(CAP):
        if r >= W or not same(arr[t + (b - t) // 5: b - (b - t) // 5, r]):
            found += 1 if r < W else 0
            break
        r += 1
    for _ in range(CAP):
        if t - 1 < 0 or not same(arr[t - 1, l + (r - l) // 8: r - (r - l) // 8]):
            found += 1 if t - 1 >= 0 else 0
            break
        t -= 1
    for _ in range(CAP):
        if b >= H or not same(arr[b, l + (r - l) // 8: r - (r - l) // 8]):
            found += 1 if b < H else 0
            break
        b += 1
    return (l, t, r - l, b - t), found


def build(path, name):
    with Image.open(path) as raw:
        im = raw.convert('RGB')
    arr = np.asarray(im)
    W, H = im.size
    els = []
    for i, ln in enumerate(merge_lines(ocr_words(path)), 1):
        box = [ln['x'], ln['y'], ln['w'], ln['h']]
        ctl, found = snap(arr, box)
        # a real control is bounded on all four sides and clearly bigger than its text
        is_ctl = found == 4 and ctl[2] * ctl[3] > 1.25 * box[2] * box[3] and ctl[2] < W * 0.9 and ctl[3] < H * 0.4
        pad = 6
        pb = [max(0, box[0] - pad), max(0, box[1] - pad), min(W, box[0] + box[2] + pad) - max(0, box[0] - pad),
              min(H, box[1] + box[3] + pad) - max(0, box[1] - pad)]
        els.append({'id': f'{name}.e{i:02d}', 'text': ln['text'], 'conf': round(ln['conf']),
                    'text_box': box, 'focus': [int(v) for v in (ctl if is_ctl else pb)],
                    'bounded_control': bool(is_ctl), 'kind': None, 'state': None})
    return {'image': os.path.basename(path), 'w': W, 'h': H, 'elements': els}, im


def overlay(im, scr, out):
    d = ImageDraw.Draw(im)
    for e in scr['elements']:
        x, y, w, h = e['focus']
        col = (48, 102, 237) if e['bounded_control'] else (240, 120, 0)
        d.rectangle([x, y, x + w, y + h], outline=col, width=2)
        tag = e['id'].split('.')[-1]
        d.rectangle([x, max(0, y - 13), x + 7 * len(tag) + 4, max(0, y - 13) + 13], fill=col)
        d.text((x + 2, max(0, y - 13) + 1), tag, fill='white')
    im.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('images', nargs='+')
    ap.add_argument('--out', default='screens.json')
    ap.add_argument('--overlay', help='folder for <name>.map.png images with the ids drawn on')
    a = ap.parse_args()
    if not shutil.which('tesseract'):
        print('note: Tesseract (optional) is not installed, so no screen map was written. Read the boxes from '
              '`sheet.py grid`, then check them with check_focus.py.')
        return
    screens = []
    for p in a.images:
        name = os.path.splitext(os.path.basename(p))[0]
        scr, im = build(p, name)
        screens.append(scr)
        if a.overlay:
            os.makedirs(a.overlay, exist_ok=True)
            overlay(im, scr, os.path.join(a.overlay, name + '.map.png'))
        print(f'{name}: {len(scr["elements"])} text elements, {sum(e["bounded_control"] for e in scr["elements"])} snapped to a control')
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump({'screens': screens, 'note': 'kind/state are for the agent to fill in; boxes are original-image pixels'}, f,
                  indent=1, ensure_ascii=False)
    print('wrote', a.out)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Check that every highlight box in project.json really sits on the element its label talks about.

  check_focus.py project.json [--out DIR] [--strict] [--view]

For each ui_walk step with a `focus` box this
  1. reads the text inside the box with Tesseract (OCR),
  2. compares it with the step's `target` (the EXACT text of the control, e.g. "New task"). Fuzzy match, case-blind,
  3. if there is no `target`, prints what the box contains so you can see whether it matches the label,
  4. draws all boxes of the clip on their screenshots into DIR/<clip>_<n>.check.png, numbered like the steps. LOOK at these.
Steps whose control has no text (toggle switch, checkbox, icon button) set `"kind": "toggle"` (or checkbox, icon, slider)
and are not text-checked: they need an `evidence` line (what in the shot shows it) and a look at the check image.

Results: OK, WARN (text differs or box empty), FAIL (target text not found in the box). Exit code 1 on FAIL with --strict.
`"kind": "region"` marks a step that highlights an area (a sidebar, a list), not one control: the box contents are printed, not matched.
Optional step fields used here (the template ignores them): target, kind, state, evidence.
`--view` only draws the check images (no text check), and is used automatically when Tesseract is not installed.
Needs Pillow; the text check also needs the `tesseract` command."""
import _common  # noqa: F401  (console encoding and wildcards)
import argparse
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

VISUAL = ('toggle', 'checkbox', 'radio', 'icon', 'slider', 'image')


def norm(s):
    return re.sub(r'[^a-z0-9 ]+', '', re.sub(r'\s+', ' ', str(s).lower())).strip()


def ocr(img):
    """Text inside a crop; upscale small crops, they read better."""
    if min(img.size) < 60:
        k = 3
        img = img.resize((img.width * k, img.height * k), Image.LANCZOS)
    tmp = os.path.join(tempfile.gettempdir(), '_cf_crop.png')
    img.save(tmp)
    best = ''
    for psm in ('7', '6', '11'):
        r = subprocess.run(['tesseract', tmp, 'stdout', '--psm', psm], capture_output=True, text=True, encoding='utf-8', errors='replace')
        t = ' '.join(r.stdout.split())
        if len(t) > len(best):
            best = t
    return best


def matches(target, text):
    t, x = norm(target), norm(text)
    if not t:
        return 1.0
    if t in x:
        return 1.0
    words = x.split()
    n = len(t.split())
    best = 0.0
    for i in range(max(1, len(words) - n + 1)):
        best = max(best, difflib.SequenceMatcher(None, t, ' '.join(words[i:i + n])).ratio())
    return max(best, difflib.SequenceMatcher(None, t, x).ratio() if len(x) < 3 * len(t) else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('project')
    ap.add_argument('--out', default='check')
    ap.add_argument('--strict', action='store_true')
    ap.add_argument('--view', action='store_true', help='only draw the check images; no Tesseract needed')
    a = ap.parse_args()
    if not a.view and not shutil.which('tesseract'):
        if a.strict:
            sys.exit('error: --strict needs the text check, which needs Tesseract. Install it or drop --strict.')
        print('note: Tesseract (optional) is not installed, so only the check images are drawn.')
        a.view = True
    base = os.path.dirname(os.path.abspath(a.project))
    with open(a.project, encoding='utf-8') as f:
        prj = json.load(f)
    os.makedirs(a.out, exist_ok=True)
    counts = {'OK': 0, 'WARN': 0, 'FAIL': 0}

    def say(level, who, msg):
        counts[level] += 1
        print(f'{level:5} {who}: {msg}')

    for c in prj.get('clips', []):
        if c.get('type') != 'ui_walk':
            continue
        steps = (c.get('props') or {}).get('steps', [])
        canvases = {}
        for i, s in enumerate(steps, 1):
            who = f'{c["id"]} step {i} "{s.get("label", "")}"'
            src = s.get('src', '')
            path = os.path.join(base, src)
            if not src or not os.path.isfile(path):
                say('FAIL', who, f'image not found: {src}')
                continue
            if path not in canvases:
                canvases[path] = Image.open(path).convert('RGB')
            im = canvases[path]
            f = s.get('focus')
            if not f or a.view:
                continue
            x, y, w, h = (int(f[k]) for k in ('x', 'y', 'w', 'h'))
            crop = im.crop((max(0, x - 2), max(0, y - 2), min(im.width, x + w + 2), min(im.height, y + h + 2)))
            kind = str(s.get('kind') or '').lower()
            if kind in VISUAL:
                if not s.get('evidence'):
                    say('WARN', who, f'{kind} has no text to read: add "evidence" (what in the shot shows it) and look at the check image')
                else:
                    say('OK', who, f'{kind}, not text-checked; evidence: {s["evidence"]}')
                continue
            text = ocr(crop)
            if kind == 'region':
                say('OK', who, f'region (not a single control); it contains: "{text or "(no readable text)"}"')
                continue
            tgt = s.get('target')
            if tgt:
                r = matches(tgt, text)
                if r >= 0.8:
                    say('OK', who, f'box reads "{text}" (target "{tgt}")')
                elif text:
                    say('FAIL', who, f'target "{tgt}" not in the box; the box reads "{text}"')
                else:
                    say('FAIL', who, f'target "{tgt}" but the box reads nothing (empty area or text too small)')
            else:
                say('WARN', who, f'no "target"; the box reads "{text or "(nothing)"}". Does that match the label?')
        # numbered check images, one per screenshot used in this clip
        done = {}
        for i, s in enumerate(steps, 1):
            path = os.path.join(base, s.get('src', ''))
            f = s.get('focus')
            if not f or path not in canvases:
                continue
            ov = done.setdefault(path, canvases[path].copy())
            d = ImageDraw.Draw(ov)
            x, y, w, h = (int(f[k]) for k in ('x', 'y', 'w', 'h'))
            d.rectangle([x, y, x + w, y + h], outline=(230, 40, 40), width=3)
            d.rectangle([x, max(0, y - 18), x + 22, max(0, y - 18) + 18], fill=(230, 40, 40))
            d.text((x + 7, max(0, y - 18) + 3), str(i), fill='white')
        for n, (path, ov) in enumerate(done.items(), 1):
            out = os.path.join(a.out, f'{c["id"]}_{n}.check.png')
            ov.save(out)
            print(f'      image: {out}')
    if a.view:
        print('\nText not checked: look at each image and confirm every number sits on its control.')
    print(f'\n{counts["OK"]} ok, {counts["WARN"]} warning(s), {counts["FAIL"]} fail(s)')
    sys.exit(1 if (counts['FAIL'] and a.strict) else 0)


if __name__ == '__main__':
    main()

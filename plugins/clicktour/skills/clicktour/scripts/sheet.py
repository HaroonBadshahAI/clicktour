#!/usr/bin/env python3
"""Two helpers for looking at images.
  sheet.py grid out.png a.png [b.png c.png d.png]   pixel grid (original coordinates) over up to 4 screenshots, 2x2 sheet,
                                                     used to read focus rectangles
  sheet.py contact out.png f1.png f2.png ...          contact sheet of rendered stills (2 columns, 16:9 cells)"""
import _common  # noqa: F401  (console encoding and wildcards)
import sys
from PIL import Image, ImageDraw


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    mode, out, fs = sys.argv[1], sys.argv[2], sys.argv[3:]
    if mode == 'grid':
        if len(fs) > 4:
            print(f'note: grid supports up to 4 images; ignoring {len(fs) - 4} extra file(s)', file=sys.stderr)
        sheet = Image.new('RGB', (1920, 1200), 'white')
        for i, p in enumerate(fs[:4]):
            with Image.open(p) as raw:
                im = raw.convert('RGB')
            W, H = im.size
            d = ImageDraw.Draw(im)
            step = 100 if W < 2000 else 200
            for x in range(0, W, step):
                d.line([(x, 0), (x, H)], fill=(255, 0, 255))
                d.text((x + 3, 3), str(x), fill=(255, 0, 255))
            for y in range(0, H, step):
                d.line([(0, y), (W, y)], fill=(0, 160, 255))
                d.text((3, y + 3), str(y), fill=(0, 160, 255))
            k = min(955 / W, 595 / H)
            im = im.resize((int(W * k), int(H * k)))
            sheet.paste(im, ((i % 2) * 960, (i // 2) * 600))
        sheet.save(out)
        print('wrote', out, '(labels are original-image pixels)')
    elif mode == 'contact':
        rows = max(1, (len(fs) + 1) // 2)
        c = Image.new('RGB', (1920, 540 * rows), 'white')
        for i, f in enumerate(fs):
            with Image.open(f) as raw:
                im = raw.convert('RGBA')
            bg = Image.new('RGBA', im.size, (120, 120, 120, 255))
            bg.alpha_composite(im)
            c.paste(bg.convert('RGB').resize((960, 540)), ((i % 2) * 960, (i // 2) * 540))
        c.save(out)
        print('wrote', out)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()

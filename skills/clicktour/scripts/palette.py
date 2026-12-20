#!/usr/bin/env python3
"""Pick brand colours from the screenshots, so the animated graphics match the UI they explain.

  python3 palette.py img1.png img2.png ... [--write project.json] [--swatch palette.png]

Reads all images, finds the app's own accent (the most common vivid colour, e.g. its primary button), a second colour for the gradient
(another vivid hue from the UI if there is one, otherwise a lighter neighbour of the first) and a light background tinted from the
UI's neutral. Accent colours are darkened if needed so white text on them is readable (contrast >= 3.5). Greyscale screenshots with no
vivid colour fall back to the default orange and say so. Screenshot pixels are never changed: brand colours apply to graphics only.
"""
import argparse
import colorsys
import json

from _common import save_project
from collections import defaultdict
from PIL import Image


def hexc(r, g, b):
    return '#%02X%02X%02X' % (round(r), round(g), round(b))


def lum(r, g, b):
    f = lambda c: (c / 255 / 12.92) if c / 255 <= 0.03928 else ((c / 255 + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast_white(rgb):
    return 1.05 / (lum(*rgb) + 0.05)


def analyse(paths):
    vivid = defaultdict(lambda: [0, 0.0, 0.0, 0.0])  # hue bucket (24 bins) -> [pixels, sum s, sum l, sum h]
    light = []                                       # near-white pixels (UI background) for the bg tint
    total = 0
    for p in paths:
        with Image.open(p) as raw:
            im = raw.convert('RGB')
            im.thumbnail((320, 320))
            for cnt, (r, g, b) in im.getcolors(maxcolors=1 << 20):
                h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
                total += cnt
                if l > 0.88 and s < 0.5:
                    light.append((cnt, h, s))
                    continue
                if s >= 0.4 and 0.2 <= l <= 0.75:
                    k = int(h * 24) % 24
                    v = vivid[k]
                    v[0] += cnt
                    v[1] += s * cnt
                    v[2] += l * cnt
                    v[3] += h * cnt
    # merge neighbouring bins so one hue is not split in two
    merged = defaultdict(lambda: [0, 0.0, 0.0, 0.0])
    for k, v in vivid.items():
        m = merged[k // 2]
        for i in range(4):
            m[i] += v[i]
    return merged, light, total


def tune(h, s, l):
    """Make an accent: keep hue, lift saturation, and darken until white text reads on it."""
    s = max(s, 0.65)
    l = min(max(l, 0.42), 0.56)
    while contrast_white([c * 255 for c in colorsys.hls_to_rgb(h, l, s)]) < 3.5 and l > 0.25:
        l -= 0.02
    return [c * 255 for c in colorsys.hls_to_rgb(h, l, s)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('images', nargs='+')
    ap.add_argument('--write')
    ap.add_argument('--swatch')
    a = ap.parse_args()
    vivid, light, total = analyse(a.images)
    ranked = sorted(vivid.values(), key=lambda v: -v[0])
    note = []
    if not ranked or ranked[0][0] < total * 0.001:
        acc, acc2 = (249, 107, 0), (255, 170, 0)
        note.append('no vivid colour found in the screenshots: default orange kept')
    else:
        top = ranked[0]
        h1 = top[3] / top[0]
        acc = tune(h1, top[1] / top[0], top[2] / top[0])
        second = next((v for v in ranked[1:] if v[0] >= top[0] * 0.12 and min(abs(v[3] / v[0] - h1), 1 - abs(v[3] / v[0] - h1)) > 0.06), None)
        if second:
            h2 = second[3] / second[0]
            acc2 = tune(h2, second[1] / second[0], second[2] / second[0])
            note.append('second accent taken from another vivid colour in the UI')
        else:
            ha, la, sa = colorsys.rgb_to_hls(*[c / 255 for c in acc])
            d = -0.06 if 0.55 <= ha <= 0.85 else 0.06  # steer away from purple/pink
            acc2 = tune((ha + d) % 1, sa, min(0.56, la + 0.06))
            note.append('no second vivid colour: gradient end is a neighbouring hue of the accent (blue-violets shift towards blue, others towards the next hue)')
    if light:
        w = sum(c for c, _, _ in light)
        h = sum(c * hh for c, hh, _ in light) / w
        s = min(0.3, sum(c * ss for c, _, ss in light) / w)
        bg = hexc(*[c * 255 for c in colorsys.hls_to_rgb(h, 0.965, s * 0.6)])
    else:
        bg = '#F7F7F6'
    if a.write:
        try:
            with open(a.write, 'r', encoding='utf-8-sig') as f:
                prior = (json.load(f).get('brand') or {})
        except (OSError, ValueError):
            prior = {}
        la = prior.get('accent') if prior.get('accentFrom') == 'logo' else None
        if la and len(la) == 7:
            # the logo's colour is the first choice: keep it as the accent, take the gradient partner from the UI
            acc = tuple(int(la[i:i + 2], 16) for i in (1, 3, 5))
            hl = colorsys.rgb_to_hls(*[c / 255 for c in acc])[0]
            far = lambda v: min(abs(v[3] / v[0] - hl), 1 - abs(v[3] / v[0] - hl)) > 0.06
            other = next((v for v in ranked if v[0] >= total * 0.001 and far(v)), None)
            if other:
                acc2 = tune(other[3] / other[0], other[1] / other[0], other[2] / other[0])
            else:
                _, la_, sa_ = colorsys.rgb_to_hls(*[c / 255 for c in acc])
                acc2 = tune((hl + (-0.06 if 0.55 <= hl <= 0.85 else 0.06)) % 1, sa_, min(0.56, la_ + 0.06))
            note.append('accent kept from the logo (first choice); gradient partner and background come from the UI')
    brand = {'accent': hexc(*acc), 'accent2': hexc(*acc2), 'bg': bg}
    print(json.dumps(brand))
    print(f'white text on accent: contrast {contrast_white(acc):.1f}:1')
    for n in note:
        print('note:', n)
    if a.write:
        with open(a.write, 'r', encoding='utf-8-sig') as f:
            P = json.load(f)
        P.setdefault('brand', {}).update(brand)
        save_project(a.write, P)
        print('updated brand in', a.write)
    if a.swatch:
        im = Image.new('RGB', (900, 200), brand['bg'])
        for i, c in enumerate((brand['accent'], brand['accent2'], '#1E1E22')):
            im.paste(Image.new('RGB', (240, 140), c), (40 + i * 290, 30))
        im.save(a.swatch)
        print('swatch', a.swatch)


if __name__ == '__main__':
    main()

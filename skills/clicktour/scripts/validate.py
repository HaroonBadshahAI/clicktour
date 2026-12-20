#!/usr/bin/env python3
"""Lint a project.json before rendering.

  python3 validate.py project.json [template.html]

Checks structure (ids, types, durations), the timing rules from SKILL.md "Gotchas", image files and sizes,
and, for ui_walk, uses the same camera maths as the template to predict what each step will show:
  - focus rectangle outside the image
  - focus not fully visible after the zoom
  - the cursor parked on a spot that is cropped (or off-screen) in a later step
Exit code 1 if there is at least one ERROR; warnings never fail the run.
"""
import os
import re
import sys

from _common import BG_STYLES, CAP_BARS, CAP_STYLES, COLOUR_WORDS, ENTERS, THEME_IDS, load_project, plain, template_info

HERE = os.path.dirname(os.path.abspath(__file__))
errors, warns, notes = [], [], []
RICH = (
    'device_showcase', 'feature_grid', 'stat_counter', 'timeline', 'terminal',
    'compare_slider', 'tip_card', 'checklist', 'title_card', 'section_card',
    'input_typing', 'toggle_switch', 'click_demo', 'logo_reveal', 'ui_elements',
)
CHK = {}


def E(cid, msg):
    errors.append(f'ERROR  {cid}: {msg}')


def W(cid, msg):
    warns.append(f'warn   {cid}: {msg}')


def N(cid, msg):
    notes.append(f'note   {cid}: {msg}')


def image_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def ui_walk(c, base):
    cid, p, D = c['id'], c.get('props') or {}, c['dur']
    st = p.get('steps') or []
    if not st:
        return E(cid, 'ui_walk has no steps')
    if not p.get('credit'):
        E(cid, 'missing "credit" chip (honesty rule: name whose UI this is)')
    if len(st) > 5:
        W(cid, f'{len(st)} steps; the list only fits 4-5')
    seg = (D - 2.6) / len(st)
    if seg < 2.5:
        W(cid, f'{seg:.1f}s per step is short; use dur >= {2.6 + 2.5 * len(st):.0f}s for {len(st)} steps')
    if p.get('motion') not in (None, 'smooth', 'hyper'):
        E(cid, 'motion must be "smooth" or "hyper"')
    if p.get('layout') not in (None, 'split', 'focus'):
        E(cid, 'layout must be "split" or "focus"')

    cam = CHK.get('camera') or template_info()['camera']
    lim = cam['focus' if p.get('layout') == 'focus' else 'split']
    maxw, maxh = lim['maxW'], lim['maxH']
    w0, h0 = st[0].get('w'), st[0].get('h')
    v0 = p.get('view') or ([w0, h0] if w0 and h0 else [1280, 800])
    VW = min(maxw, maxh * v0[0] / v0[1])
    VH = VW * v0[1] / v0[0]
    ZD = p.get('zoom') or lim['zoom']
    geo, tgt, pt = [], [], []

    for i, s in enumerate(st):
        lab = f'{cid} step {i+1}'
        src = s.get('src', '')
        sw, sh = s.get('w'), s.get('h')
        if not sw or not sh or sw <= 0 or sh <= 0:
            E(lab, 'step missing positive integer w and h')
            geo.append((1, 0, 0))
            tgt.append((1, 0, 0))
            pt.append(None)
            continue
        if src.startswith('data:'):
            pass
        elif not src or not os.path.isfile(os.path.join(base, src)):
            E(lab, f'image not found: {src}')
        else:
            sz = image_size(os.path.join(base, src))
            if sz:
                if sz != (sw, sh):
                    W(lab, f'w/h {sw}x{sh} differs from the real image {sz[0]}x{sz[1]}; focus coordinates will be off')
                if sz[0] > 1600:
                    W(lab, f'image is {sz[0]}px wide; downscale to <=1600 for faster capture')
        k = min(VW / sw, VH / sh)
        geo.append((k, (VW - sw * k) / 2, (VH - sh * k) / 2))
        f = s.get('focus')
        if not f:
            tgt.append((1, 0, 0))
            pt.append(None)
            continue
        if f.get('w', 0) <= 0 or f.get('h', 0) <= 0:
            E(lab, 'focus has zero size')
            tgt.append((1, 0, 0))
            pt.append(None)
            continue
        if f.get('x', -1) < 0 or f.get('y', -1) < 0 or f['x'] + f['w'] > sw or f['y'] + f['h'] > sh:
            E(lab, f'focus {f} extends outside the {sw}x{sh} image')
        if f['w'] * f['h'] > 0.6 * sw * sh:
            W(lab, 'focus covers most of the image; zoom will barely move')
        if (s.get('cursor') or s.get('click')) and not s.get('target') and not s.get('kind'):
            N(lab, 'clicked step has no "target" (exact on-screen text of the control) or "kind"; run check_focus.py to verify the box')
        if str(s.get('kind') or '').lower() in ('toggle', 'checkbox', 'radio', 'icon', 'slider') and not s.get('evidence'):
            W(lab, f'{s.get("kind")} step has no "evidence": say what in the screenshot shows it (and its state), so the label does not claim more than the shot shows')
        k, ox, oy = geo[-1]
        wx, wy, ww, wh = ox + f['x'] * k, oy + f['y'] * k, f['w'] * k, f['h'] * k
        z = max(1, min(s.get('zoom') or ZD, cam['fill'] * VW / ww, cam['fill'] * VH / wh))
        cx, cy = wx + ww / 2, wy + wh / 2
        cl = lambda v, a, b: max(a, min(b, v))
        tgt.append((z, cl(VW / 2 - cx * z, VW - VW * z, 0), cl(VH / 2 - cy * z, VH - VH * z, 0)))
        pt.append((cx, cy))
        zx, tx, ty = tgt[-1]
        l, t_, r, b = wx * zx + tx, wy * zx + ty, (wx + ww) * zx + tx, (wy + wh) * zx + ty
        if l < -1 or t_ < -1 or r > VW + 1 or b > VH + 1:
            W(lab, 'focus box is not fully visible after zoom (try a lower per-step zoom)')

    CHK['targets'] = [{'s': z, 'x': x, 'y': y} for z, x, y in tgt]
    ats = [x.get('at') for x in st if isinstance(x.get('at'), (int, float))]
    if ats:
        if len(ats) != len(st):
            W(cid, 'only some steps have "at"; the others keep even spacing and may collide')
        if any(b - a < 1.0 for a, b in zip(ats, ats[1:])):
            E(cid, '"at" times must increase by at least 1s per step')
        if ats[0] < 0.5 or ats[-1] > D - 1.3:
            W(cid, f'"at" values {ats} should sit between 0.5s and dur-1.3s ({D - 1.3:.1f}s)')

    first = next((i for i, s in enumerate(st) if s.get('cursor') and s.get('focus')), None)
    if first is not None:
        pos = None
        for i, s in enumerate(st):
            if s.get('cursor') and pt[i]:
                pos = (i, pt[i])
            if i < first or pos is None:
                continue
            z, tx, ty = tgt[i]
            vx, vy = pos[1][0] * z + tx - 4, pos[1][1] * z + ty - 2
            over = max(-vx, vx + 46 - VW, -vy, vy + 46 - VH)
            if over > 0 and pos[0] != i:
                what = 'off-screen' if over > 46 else 'cropped at the window edge'
                N(f'{cid} step {i+1}', f'cursor left at step {pos[0]+1} is {what}; the template fades it out. Add "cursor":true here only if the cursor should be visible')
            elif over > 0:
                W(f'{cid} step {i+1}', 'cursor target is partly outside the visible area; lower the zoom or focus a more central element')


def rich(c, t, p, D):
    cid = c.get('id', '?')
    base = CHK['base']

    def rng(key, lo, hi):
        n = len(p.get(key) or [])
        if not lo <= n <= hi:
            E(cid, f'{t} needs {lo}-{hi} "{key}", has {n}')

    def img(o, label):
        src = (o or {}).get('src', '')
        if not src:
            E(cid, f'{label}: no src')
        elif not src.startswith(('data:', 'http://', 'https://')) and not os.path.isfile(os.path.join(base, src)):
            E(cid, f'{label}: image not found: {src}')
        if o and not (o.get('w') and o.get('h')):
            W(cid, f'{label}: set w and h (pixel size)')

    if t == 'device_showcase':
        img(p, 'src')
        if p.get('mockup', 'laptop') not in ('laptop', 'browser', 'phone'):
            E(cid, 'mockup must be laptop, browser or phone')
        chips = p.get('chips') or []
        if len(chips) > 5:
            W(cid, f'{len(chips)} callouts; at most 5 are rendered')
        for ch in chips:
            if not ch.get('label'):
                E(cid, 'device_showcase chip missing "label"')
            y = ch.get('y', 0.5)
            if not isinstance(y, (int, float)) or not (0 <= y <= 1):
                E(cid, f'chip "{ch.get("label")}": y is a 0-1 fraction of the image height (callouts sit beside the device, never on the UI)')
    elif t == 'feature_grid':
        rng('tiles', 2, 6)
    elif t == 'stat_counter':
        rng('stats', 1, 4)
    elif t == 'timeline':
        rng('items', 2, 6)
    elif t == 'checklist':
        rng('items', 2, 7)
    elif t == 'terminal':
        rng('lines', 1, 8)
        need = sum(len(l.get('cmd', '')) / 26 + 0.45 + 0.22 * len(l.get('out', [])) + l.get('pause', 0.7) for l in p.get('lines', [])) + 2.3
        if D <= 2.4:
            W(cid, f'dur {D}s is too short for terminal animation (use >= 3s)')
        elif D < need * 0.7:
            W(cid, f'dur {D}s is very short for this terminal (about {need:.0f}s is comfortable); typing will be sped up')
    elif t == 'compare_slider':
        img(p.get('a'), 'a')
        img(p.get('b'), 'b')
    elif t == 'tip_card':
        if p.get('kind', 'tip') not in ('tip', 'pro', 'warning', 'note', 'danger'):
            E(cid, 'kind must be tip, pro, warning, note or danger')
        if len(p.get('body', '')) > 160:
            W(cid, 'body is long; keep a tip to one or two lines')
    elif t == 'title_card':
        if 'title' in p and not p.get('title'):
            W(cid, 'title_card has empty "title"')
        if len(p.get('chips') or []) > 5:
            W(cid, 'title_card fits up to 4-5 chips cleanly')
    elif t == 'section_card':
        if 'title' in p and not p.get('title'):
            W(cid, 'section_card has empty "title"')
        if D < 3:
            W(cid, f'dur {D}s is short for section_card (use >= 3s)')
    elif t == 'input_typing':
        if 'text' in p and not p.get('text'):
            W(cid, 'input_typing has empty "text"')
        if D < 6:
            W(cid, f'dur {D}s is short for input_typing (use >= 6s)')
    elif t == 'toggle_switch':
        if 'rows' in p:
            rng('rows', 1, 4)
    elif t == 'click_demo':
        v = p.get('variant', 'button')
        if v not in ('button', 'dropdown', 'checkbox'):
            E(cid, 'click_demo variant must be button, dropdown or checkbox')
        if v == 'dropdown' and 'options' in p:
            rng('options', 1, 5)
        if v == 'checkbox' and 'items' in p:
            rng('items', 1, 5)
    elif t == 'logo_reveal':
        if len(p.get('icons') or []) > 6:
            W(cid, 'logo_reveal renders up to 6 icons')
    elif t == 'ui_elements':
        if len(p.get('tabs') or []) > 4:
            W(cid, 'ui_elements renders up to 4 tabs')
        if len(p.get('bullets') or []) > 5:
            W(cid, 'ui_elements renders up to 5 bullets')


def look(c):
    cid = c.get('id', '?')
    p = c.get('props') or {}
    if p.get('bg') and p['bg'] not in BG_STYLES:
        E(cid, 'bg must be one of ' + ', '.join(BG_STYLES))
    if p.get('capStyle') and p['capStyle'] not in CAP_BARS:
        E(cid, 'capStyle must be one of ' + ', '.join(CAP_BARS))
    if p.get('enter') and p['enter'] not in ENTERS:
        E(cid, 'enter must be one of ' + ', '.join(ENTERS))


def colours_and_icons(cid, node):
    if isinstance(node, list):
        for item in node:
            colours_and_icons(cid, item)
    if not isinstance(node, dict):
        return
    for key, value in node.items():
        if key in ('color', 'iconColor') and value and value not in COLOUR_WORDS and not re.fullmatch(r'#(?:[0-9A-Fa-f]{3}){1,2}', str(value)):
            W(cid, f'{key} "{value}" is ignored; use {", ".join(COLOUR_WORDS)} or a #RRGGBB value')
        if key == 'icon' and value and value not in CHK['icons']:
            W(cid, f'unknown icon "{value}" (a star is drawn instead)')
        colours_and_icons(cid, value)


def check(c, types):
    cid = c.get('id', '?')
    t = c.get('type')
    p = c.get('props') or {}
    D = c.get('dur', 0)
    if t not in types:
        return E(cid, f'unknown type "{t}"')
    if not isinstance(D, (int, float)) or D <= 0:
        return E(cid, 'dur must be a positive number of seconds')
    if not re.fullmatch(r'[A-Za-z0-9_.\-]+', cid):
        E(cid, 'id may only use letters, digits and _ - .')
    if not c.get('note'):
        W(cid, 'no "note" (it feeds the placement README)')
    look(c)
    colours_and_icons(cid, p)

    if t == 'ui_walk':
        ui_walk(c, CHK['base'])
    elif t in RICH:
        rich(c, t, p, D)
    elif t == 'prompt_typing':
        need = len(plain(p.get('text'))) / 25 + 5
        if D < need - 0.5:
            W(cid, f'dur {D}s is short for {len(plain(p.get("text")))} chars; need ~{need:.0f}s (chars/25 + 5)')
        if len(plain(p.get('text'))) > 520:
            W(cid, 'prompt > 520 chars: font shrinks a lot; consider trimming')
    elif t == 'agents_flow':
        n = len(p.get('agents') or [])
        need = 2.2 + 1.9 * n + 2
        if n < 1:
            E(cid, 'agents_flow needs at least 1 agent')
        elif not 2 <= n <= 3:
            W(cid, f'{n} agents; 2-3 fit best')
        if D < need - 0.3:
            W(cid, f'dur {D}s is short for {n} agents; need ~{need:.1f}s')
    elif t == 'cards':
        cs = p.get('cards') or []
        if not 2 <= len(cs) <= 4:
            E(cid, f'cards needs 2-4 items, has {len(cs)}')
        for x in cs:
            if len(x.get('name', '')) > 15:
                W(cid, f'card name "{x["name"]}" is over 15 chars')
    elif t == 'hyper_caption':
        words = len(plain(p.get('text')).split())
        if not words:
            E(cid, 'hyper_caption needs "text"')
        if words > 8:
            W(cid, f'{words} words is long for a slam caption; 2-6 words hit hardest')
        if D < 0.3 * words + 1.3:
            W(cid, f'dur {D}s is short for {words} words; need ~{0.3 * words + 1.3:.1f}s')
        if p.get('style', 'slam') not in CAP_STYLES:
            E(cid, 'style must be one of ' + ', '.join(CAP_STYLES))
        if p.get('pos', 'bottom') not in ('bottom', 'center', 'top'):
            E(cid, 'pos must be bottom, center or top')
    elif t == 'recap':
        n = len(p.get('items') or [])
        if n > 10:
            E(cid, f'recap holds up to 10 items, has {n}')
        if D < 0.55 * n + 3:
            W(cid, f'dur {D}s is short for {n} recap items (0.55s stagger)')
    elif t == 'kinetic':
        if not 5 <= D <= 11:
            W(cid, f'kinetic hooks work best at 6-10s (dur {D})')
    elif t == 'bullets':
        if not 2 <= len(p.get('items') or []) <= 5:
            W(cid, 'bullets wants 2-5 items')
    elif t == 'tiers':
        if not 2 <= len(p.get('tiers') or []) <= 5:
            W(cid, 'tiers wants 2-5 tiers')
    elif t == 'menu_path':
        if not 2 <= len(p.get('segments') or []) <= 5:
            W(cid, 'menu_path wants 2-5 segments')
    elif t == 'prompt_anatomy':
        n = len(p.get('parts') or [])
        if not 2 <= n <= 6:
            W(cid, f'prompt_anatomy works best with 2-6 parts, has {n}')
    elif t == 'callout':
        if not p.get('text'):
            W(cid, 'callout has empty "text"')
    elif t == 'caption':
        if not (p.get('lead') or p.get('accent')):
            W(cid, 'caption has empty "lead" and "accent"')
    elif t == 'lower_third':
        if not p.get('title'):
            W(cid, 'lower_third has empty "title"')
    elif t == 'chapter':
        if not p.get('title'):
            W(cid, 'chapter has empty "title"')
    elif t == 'loop_tag':
        if 'text' in p and not p.get('text'):
            W(cid, 'loop_tag has empty "text"')
        if D != 3:
            W(cid, f'loop_tag only loops seamlessly at 3s (dur {D})')
    elif t == 'before_after' and D < 2.5:
        W(cid, f'dur {D}s is short for before_after (use >= 2.5s)')
    elif t == 'check_badge' and D < 2:
        W(cid, f'dur {D}s is short for check_badge (use >= 2s)')
    elif t == 'toast':
        if 'title' in p and not p.get('title'):
            W(cid, 'toast has empty "title"')
        if D < 2.5:
            W(cid, f'dur {D}s is short for toast (use >= 2.5s)')
    elif t == 'reveal' and D < 7:
        W(cid, f'reveal is a fixed 7s choreography (dur {D})')
    elif t == 'sync' and D < 5.5:
        W(cid, f'dur {D}s cuts off sync (use >= 7s)')
    elif t == 'end_card' and D < 20:
        W(cid, f'end_card is {D}s; a full YouTube end screen needs 20s (ignore if this is not an end screen)')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    pj = sys.argv[1]
    tpl = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, '..', 'assets', 'template.html')
    CHK['base'] = os.path.dirname(os.path.abspath(pj))
    p = load_project(pj)
    info = template_info(tpl)
    types = info['types']
    CHK.update(icons=info['icons'], camera=info['camera'])
    if not p.get('clips'):
        E('project', 'no clips')
    b = p.get('brand') or {}
    for k in ('accent', 'accent2', 'bg'):
        if not re.fullmatch(r'#[0-9A-Fa-f]{6}', str(b.get(k, ''))):
            E('brand', f'"{k}" must be a #RRGGBB colour')
    if b.get('bgStyle') and b['bgStyle'] not in BG_STYLES:
        E('brand', 'bgStyle must be one of ' + ', '.join(BG_STYLES))
    if b.get('theme') and b['theme'] not in THEME_IDS:
        E('brand', 'theme must be one of ' + ', '.join(THEME_IDS))

    logo = b.get('logo')
    if logo:
        if not isinstance(logo, str) or not logo.lower().endswith(('.png', '.webp', '.jpg', '.jpeg', '.svg')):
            E('brand', 'logo must be an image path (png, webp, jpg or svg) relative to the project file')
        elif not logo.startswith(('data:',)) and not os.path.exists(os.path.join(CHK['base'], logo)):
            E('brand', f'logo file "{logo}" not found next to the project (create it with: python3 scripts/logo.py crop <screenshot> --box x,y,w,h --out {logo})')
    else:
        W('brand', 'no brand.logo: the graphics show the letter "' + str(b.get('letter') or '?') + '" instead of the app\'s real logo. '
                   'Run scripts/logo.py find on the screenshots, or give the logo file with logo.py use')

    if re.fullmatch(r'#[0-9A-Fa-f]{6}', str(b.get('bg', ''))):
        r, g, bl = (int(b['bg'][i:i + 2], 16) for i in (1, 3, 5))
        if 0.299 * r + 0.587 * g + 0.114 * bl < 140 and not b.get('theme'):
            W('brand', f'bg {b["bg"]} is dark, but the templates are light-theme: text will be hard to read')

    seen = set()
    for c in p.get('clips', []):
        if c.get('id') in seen:
            E(c.get('id'), 'duplicate id')
        seen.add(c.get('id'))
        check(c, types)

    for c in p.get('clips', []):  # focus layout keeps its caption bar at the bottom
        if c.get('type') == 'ui_walk' and (c.get('props') or {}).get('layout') == 'focus' and 'start' in c:
            for o in p['clips']:
                ot = o.get('type')
                is_bottom_ov = ot in ('caption', 'lower_third', 'toast', 'bullets') or (
                    ot == 'hyper_caption' and (o.get('props') or {}).get('pos', 'bottom') == 'bottom'
                )
                if is_bottom_ov and 'start' in o and o['start'] < c['start'] + c['dur'] and c['start'] < o['start'] + o['dur']:
                    W(o['id'], f'{ot} overlaps the caption bar of focus-layout clip {c["id"]}; move it to the top in your editor or use layout "split" for that clip')

    ids = [c.get('id', '') for c in p.get('clips', [])]
    if ids != sorted(ids):
        W('project', 'clip ids are not in sorted order; exports follow project order, renders sort by name')
    for m in errors + warns + notes:
        print(m)
    print(f'\n{len(p.get("clips", []))} clips checked: {len(errors)} error(s), {len(warns)} warning(s)')
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()

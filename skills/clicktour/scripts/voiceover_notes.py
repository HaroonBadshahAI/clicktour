#!/usr/bin/env python3
"""Write optional voice-over lines for each scene, taken only from what the scene shows.

  python3 voiceover_notes.py project.json [voiceover_notes.md]

For each clip: its length, the on-screen text, and a suggested line the creator can read (or rewrite). Reads at ~2.5 words/s;
a line that is longer than its scene is flagged so you can shorten it or re-run auto_timing.py --pace slow.
The skill never needs this: scenes are self-explanatory, and the creator records the voice-over afterwards, scene by scene.
"""
import re
import sys

from _common import load_project, write_text
from _common import plain as unmarked

plain = lambda s: unmarked(s).replace('\n', ' ').strip()


def end(s):
    s = plain(s)
    return s if not s or s[-1] in '.!?' else s + '.'


def join_parts(*parts):
    return ' '.join(end(x) for x in parts if plain(x))


def line(c):
    p, t = c.get('props') or {}, c['type']
    if t == 'ui_walk':
        return ' '.join(join_parts(s.get('label'), s.get('sub')) for s in (p.get('steps') or []))
    if t == 'prompt_typing':
        return join_parts(p.get('title'), f"Type: {plain(p.get('text'))}" if p.get('text') else '')
    if t == 'kinetic':
        return join_parts(*(p.get('lines') or []), p.get('sub'))
    if t == 'agents_flow':
        ags = [f"{a.get('name')}: {end(a.get('role'))}" for a in (p.get('agents') or [])]
        return ' '.join(x for x in [end(p.get('title')), *ags, end(p.get('caption'))] if x)
    if t == 'recap':
        return join_parts(p.get('title'), *(i[1] for i in (p.get('items') or []) if len(i) > 1))
    if t == 'cards':
        cs = [f"{x.get('name')}: {end(x.get('desc'))}" for x in (p.get('cards') or [])]
        return ' '.join(x for x in [end(p.get('title')), *cs, end(p.get('cta'))] if x)
    if t == 'end_card':
        return join_parts(p.get('headline'), p.get('sub'))
    if t == 'hyper_caption':
        return end(p.get('text'))
    if t == 'caption':
        return join_parts(p.get('lead'), p.get('accent'))
    if t == 'title_card':
        return join_parts(p.get('title'), p.get('sub'))
    if t == 'section_card':
        return join_parts(p.get('title'), p.get('sub'))
    if t == 'device_showcase':
        chips = [ch.get('label') for ch in (p.get('chips') or [])]
        return join_parts(p.get('title'), p.get('sub'), *chips)
    if t == 'feature_grid':
        tiles = [f"{x.get('name')}: {end(x.get('desc'))}" for x in (p.get('tiles') or [])]
        return ' '.join(x for x in [end(p.get('title')), *tiles] if x)
    if t == 'stat_counter':
        stats = [f"{x.get('prefix', '')}{x.get('value', '')}{x.get('suffix', '')} {x.get('label', '')}".strip() for x in (p.get('stats') or [])]
        return join_parts(p.get('title'), *stats)
    if t == 'timeline':
        items = [f"{x.get('time', '')} {x.get('label', '')}: {x.get('sub', '')}".strip() for x in (p.get('items') or [])]
        return join_parts(p.get('title'), *items)
    if t == 'terminal':
        cmds = [f"Run {l.get('cmd', '')}" for l in (p.get('lines') or []) if l.get('cmd')]
        return join_parts(p.get('title'), *cmds, p.get('caption'))
    if t == 'compare_slider':
        return join_parts(p.get('title'), p.get('labelA'), p.get('labelB'))
    if t == 'tip_card':
        return join_parts(p.get('title'), p.get('body'))
    if t == 'checklist':
        items = [join_parts(x.get('text'), x.get('sub')) for x in (p.get('items') or [])]
        return join_parts(p.get('title'), *items)
    if t == 'tiers':
        ts = [join_parts(x.get('name'), x.get('desc'), x.get('ask')) for x in (p.get('tiers') or [])]
        return join_parts(p.get('title'), p.get('sub'), *ts)
    if t == 'bullets':
        return join_parts(p.get('heading'), *(i[1] for i in (p.get('items') or []) if len(i) > 1))
    if t == 'lower_third':
        path = ' -> '.join(p.get('path') or [])
        return join_parts(p.get('title'), p.get('sub'), path, p.get('note'))
    if t == 'menu_path':
        return join_parts(' -> '.join(p.get('segments') or []), p.get('warning'))
    if t == 'callout':
        return join_parts(p.get('label'), p.get('text'))
    if t == 'prompt_anatomy':
        pts = [f"{x[0]}: {x[1]}" if len(x) > 1 else x[0] for x in (p.get('parts') or [])]
        return join_parts(p.get('title'), *pts)
    if t == 'sync':
        return join_parts(p.get('request'), p.get('caption'))
    if t == 'reveal':
        return join_parts(p.get('title'), p.get('message'), p.get('tagline'))
    if t == 'toggle_switch':
        rows = [join_parts(x.get('label'), x.get('sub')) for x in (p.get('rows') or [])]
        return join_parts(p.get('title'), *rows)
    if t == 'input_typing':
        return join_parts(p.get('title'), p.get('label'), p.get('text'), p.get('added'))
    if t == 'click_demo':
        return join_parts(p.get('title'), p.get('button'), p.get('result'))
    if t == 'logo_reveal':
        return join_parts(p.get('name'), p.get('tagline'))
    if t == 'ui_elements':
        return join_parts(p.get('title'), p.get('heading'), *(p.get('bullets') or []))
    if t == 'toast':
        return join_parts(p.get('title'), p.get('body'))
    if t == 'chapter':
        return join_parts(p.get('kicker'), p.get('title'))
    if t == 'loop_tag':
        return end(p.get('text'))
    if t == 'check_badge':
        return join_parts(p.get('title'), p.get('sub'))
    if t == 'before_after':
        return join_parts(p.get('left'), p.get('right'))
    return join_parts(p.get('title'), p.get('heading'), p.get('text'), p.get('sub'))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    P = load_project(sys.argv[1])
    out = sys.argv[2] if len(sys.argv) > 2 else 'voiceover_notes.md'
    L = [
        f"# Voice-over notes: {(P.get('brand') or {}).get('project', 'Tutorial')}",
        '',
        'Suggested lines, written only from what each scene shows. Read them, rewrite them, or ignore them.',
        'Each scene is its own clip: record one take per scene and drop it under the matching clip.',
        '',
    ]
    for c in P['clips']:
        s = re.sub(r'\s+', ' ', line(c)).strip()
        words = len(s.split()) if s else 0
        need = words / 2.5
        flag = (
            f'  ⚠ ~{need:.0f}s of speech for a {c["dur"]}s scene (shorten, or use auto_timing.py --pace slow)'
            if need > c['dur'] - 1.5 and c['type'] not in ('caption', 'hyper_caption')
            else ''
        )
        L += [f"## {c['id']} · {c['dur']}s · {c['type']}", c.get('note', ''), '', f'> {s}' if s else '> (visual only)', flag, '']
    write_text(out, '\n'.join(L))
    print('wrote', out, f'({len(P["clips"])} scenes)')


if __name__ == '__main__':
    main()

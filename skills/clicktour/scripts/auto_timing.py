#!/usr/bin/env python3
"""Set every scene's length from what is on screen (no script, no narration needed).

  python3 auto_timing.py project.json [--pace normal|slow|fast] [--out project.json]

Each ui_walk step gets enough time to be read and followed (label + sub-line reading time, +0.8 s for a click),
and `at` / `dur` are written for you. Other clip types use their own rules (typing speed, cards, recap, ...).
Every clip type has its own rule. Add "lock": true to a clip to keep a duration you set by hand.
--pace slow (x1.3) leaves room for a slower voice-over; fast (x0.85) is for punchy social cuts. Re-run any time, then re-render.
"""
import argparse

from _common import load_project, plain, save_project

PACE = {'fast': 0.85, 'normal': 1.0, 'slow': 1.3}


def read_time(s, hyper=False):
    """Seconds to read a step (label + sub), ~13 chars/s plus orientation time."""
    n = len(plain(s.get('label'))) + len(plain(s.get('sub')))
    base = max(2.4, 1.0 + n / 16) if hyper else max(3.0, 1.4 + n / 13)
    return base + (0.5 if hyper and s.get('click') else 0.8 if s.get('click') else 0)


def estimate_duration(c, k):
    t, p, old = c['type'], c.get('props') or {}, c['dur']
    if t == 'ui_walk':
        hyper = p.get('motion') == 'hyper'
        st = p.get('steps') or []
        x = 1.3
        for s in st:
            s['at'] = round(x, 2)
            x += read_time(s, hyper) * k
        return round(x + 1.3 + 0.4, 1)
    if t == 'prompt_typing':
        return round((len(plain(p.get('text'))) / 25 + 5 + 0.5 * len(p.get('chips') or [])) * k, 1)
    if t == 'agents_flow':
        return round((2.2 + 1.9 * len(p.get('agents') or []) + 2.5) * k, 1)
    if t == 'recap':
        return round((0.55 * len(p.get('items') or []) + 4) * k, 1)
    if t == 'kinetic':
        return round(min(10, max(6, 3 + 1.3 * len(p.get('lines') or []))) * k, 1)
    if t == 'cards':
        return round((3 + 2.2 * len(p.get('cards') or [])) * k, 1)
    if t == 'tiers':
        return round((3 + 2.0 * len(p.get('tiers') or [])) * k, 1)
    if t == 'bullets':
        return round((3 + (p.get('gap') or 1.5) * len(p.get('items') or [])) * k, 1)
    if t == 'menu_path':
        return round((2 + 1.6 * len(p.get('segments') or [])) * k, 1)
    if t == 'hyper_caption':
        return round(min(5, max(2, 1.3 + 0.3 * len(plain(p.get('text')).split()))) * k, 1)
    if t == 'terminal':
        lines = p.get('lines') or []
        need = sum(len(l.get('cmd', '')) / 26 + 0.45 + 0.22 * len(l.get('out') or []) + l.get('pause', 0.7) for l in lines) + 2.5
        return round(max(4.0, need) * k, 1)
    if t == 'timeline':
        return round((2.6 + 1.8 * len(p.get('items') or [])) * k, 1)
    if t == 'checklist':
        return round((2.8 + 1.5 * len(p.get('items') or [])) * k, 1)
    if t == 'feature_grid':
        return round((2.5 + 1.1 * len(p.get('tiles') or [])) * k, 1)
    if t == 'stat_counter':
        return round((2.6 + 1.2 * len(p.get('stats') or [])) * k, 1)
    if t == 'device_showcase':
        return round(max(6.0, 3.4 + 1.6 * len(p.get('chips') or [])) * k, 1)
    if t == 'title_card':
        return round(max(5.5, 3.5 + 0.6 * len(p.get('chips') or [])) * k, 1)
    if t == 'tip_card':
        words = len((plain(p.get('title')) + ' ' + plain(p.get('body'))).split())
        return round(max(4.5, 2.2 + words / 2.8) * k, 1)
    if t == 'prompt_anatomy':
        return round((2.5 + 1.8 * len(p.get('parts') or [])) * k, 1)
    if t == 'toggle_switch':
        return round((2.5 + 2.0 * len(p.get('rows') or [])) * k, 1)
    if t == 'input_typing':
        return round(max(6.0, 4.5 + min(3.2, len(plain(p.get('text'))) / 22)) * k, 1)
    if t == 'ui_elements':
        return round(max(7.0, 4.5 + 0.8 * len(p.get('bullets') or [])) * k, 1)
    if t == 'section_card':
        words = len((plain(p.get('title')) + ' ' + plain(p.get('sub'))).split())
        return round(max(3.5, 2.0 + words / 2.8) * k, 1)
    if t == 'compare_slider':
        return round(9.0 * k, 1)
    if t == 'logo_reveal':
        return round(max(7.0, 5.0 + 0.3 * len(p.get('icons') or [])) * k, 1)
    if t == 'click_demo':
        return round(8.0 * max(1.0, k), 1)  # the clicks happen at fixed times, so never shorter
    def reading(*keys):
        return len(' '.join(plain(p.get(x)) for x in keys).split()) / 2.8

    if t == 'caption':
        return round(max(3.5, 1.8 + reading('lead', 'accent')) * k, 1)
    if t == 'lower_third':
        return round(max(4.0, 2.0 + reading('title', 'sub', 'note') + 0.6 * len(p.get('path') or [])) * k, 1)
    if t == 'callout':
        return round(max(5.0, 3.9 + 0.026 * len(p.get('text') or '')) * k, 1)
    if t == 'toast':
        return round(max(4.0, 2.2 + reading('title', 'body')) * k, 1)
    if t == 'chapter':
        return round(max(3.0, 2.0 + reading('kicker', 'title')) * k, 1)
    if t == 'check_badge':
        return round(max(3.0, 2.0 + reading('title', 'sub')) * k, 1)
    if t == 'before_after':
        return round(4.0 * k, 1)
    if t in ('sync', 'reveal'):
        return round(7.0 * max(1.0, k), 1)  # fixed choreography, so never shorter
    if t == 'loop_tag':
        return 3.0  # loops seamlessly at exactly 3 s
    if t == 'end_card':
        return max(old, 12)
    return old


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--pace', default='normal', choices=PACE)
    ap.add_argument('--out')
    a = ap.parse_args()
    k = PACE[a.pace]
    P = load_project(a.project)
    rows = []
    for c in P['clips']:
        if c.get('lock'):
            rows.append((c['id'], c['dur'], 'locked'))
            continue
        old = c['dur']
        c['dur'] = estimate_duration(c, k)
        rows.append((c['id'], c['dur'], f'was {old}'))
    out_path = a.out or a.project
    save_project(out_path, P)
    for i, d, n in rows:
        print(f'{i:<28}{d:>6.1f}s   {n}')
    print(f'total {sum(r[1] for r in rows):.0f}s  (pace {a.pace})')


if __name__ == '__main__':
    main()

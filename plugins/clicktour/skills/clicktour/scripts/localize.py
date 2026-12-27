#!/usr/bin/env python3
"""Turn a tutorial into Arabic (or another right-to-left language): captions, on-screen text and mirrored layout.

  python3 localize.py extract project.json [strings.json]        list every on-screen line, to translate
  python3 localize.py apply project.json strings.ar.json OUT.json   write the translated project (RTL theme on)
  python3 localize.py check OUT.json                              flag text that was left in English

Workflow: extract -> translate the values in strings.json (keep the keys, keep *stars* and {braces} markers) -> apply -> check
-> validate.py -> render as usual. `apply` sets brand.theme to "crescent-rtl" (Noto Naskh Arabic, right-to-left stage) and
brand.keepBrandColors, so the logo and colours taken from the screenshots stay. Screenshots are not translated: they show the app
as it is. Commands, file names and URLs stay left-to-right. There is no Arabic voice-over: record your own, or use captions only.
"""
import copy
import json
import re
import sys

from _common import load_project, write_text

# Properties that hold text people read. Everything else (ids, paths, colours, enum values, evidence notes) is left alone.
TEXT_KEYS = {'kicker', 'title', 'headline', 'sub', 'label', 'labelA', 'labelB', 'caption', 'credit', 'lead', 'lines',
             'items', 'chips', 'text', 'body', 'desc', 'slots', 'accent', 'name', 'time'}
RTL_THEME = 'crescent-rtl'
LETTER = re.compile(r'[A-Za-z]')
ARABIC = re.compile(r'[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]')


def translatable(key, value):
    if key not in TEXT_KEYS or not isinstance(value, str) or not LETTER.search(value):
        return False
    # lowercase single words are icon names or enum values ("bell", "split"), not sentences
    return not (re.fullmatch(r'[a-z0-9_\-]+', value.strip()))


def walk(node, path=()):
    """Yield (path, key, value) for every text string, including strings inside lists under a text key."""
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, str):
                if translatable(k, v):
                    yield path + (k,), k, v
            elif isinstance(v, list) and k in TEXT_KEYS:
                for i, x in enumerate(v):
                    if isinstance(x, str):
                        if translatable(k, x):
                            yield path + (k, i), k, x
                    elif isinstance(x, list):  # recap items are [icon, text] pairs
                        for j, y in enumerate(x):
                            if translatable(k, y):
                                yield path + (k, i, j), k, y
                    else:
                        yield from walk(x, path + (k, i))
            else:
                yield from walk(v, path + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, path + (i,))


def dotted(path):
    return '.'.join(str(p) for p in path)


def parse(dot):
    return [int(p) if p.isdigit() else p for p in dot.split('.')]


def get_ref(root, path):
    for p in path[:-1]:
        root = root[p]
    return root, path[-1]


def extract(project, out):
    strings = {}
    for ci, clip in enumerate(project['clips']):
        for path, _, value in walk(clip):
            strings[dotted(('clips', clip['id']) + path)] = value
    write_text(out, json.dumps(strings, ensure_ascii=False, indent=1))
    print(f'wrote {out}: {len(strings)} lines. Translate the values only; keep the keys, *stars* and {{braces}}.')


def apply(project, strings, out, theme=RTL_THEME):
    done = copy.deepcopy(project)
    byid = {c['id']: c for c in done['clips']}
    n, missing = 0, []
    for dot, text in strings.items():
        parts = parse(dot)
        if parts[0] != 'clips' or str(parts[1]) not in byid:
            missing.append(dot)
            continue
        clip = byid[str(parts[1])]
        try:
            holder, last = get_ref(clip, parts[2:])
            holder[last] = text
            n += 1
        except (KeyError, IndexError, TypeError):
            missing.append(dot)
    brand = done.setdefault('brand', {})
    brand['theme'] = theme
    brand['keepBrandColors'] = True
    write_text(out, json.dumps(done, ensure_ascii=False, indent=1))
    print(f'wrote {out}: {n} lines replaced, theme {theme}, brand colours kept.')
    if missing:
        print(f'  {len(missing)} key(s) did not match a clip and were skipped: {", ".join(missing[:5])}')


def check(project):
    left = []
    for clip in project['clips']:
        for path, _, value in walk(clip):
            if not ARABIC.search(value):
                left.append((clip['id'], dotted(path), value))
    if (project.get('brand') or {}).get('theme') != RTL_THEME:
        print(f'warning: brand.theme is not "{RTL_THEME}", so the layout is not mirrored.')
    for cid, path, value in left:
        print(f'  still English: {cid}.{path}: {value[:60]}')
    print(f'{len(left)} line(s) without Arabic text.' if left else 'All on-screen text contains Arabic.')
    return 1 if left else 0


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ('extract', 'apply', 'check') or len(a) < 2:
        sys.exit(__doc__)
    project = load_project(a[1])
    if a[0] == 'extract':
        extract(project, a[2] if len(a) > 2 else 'strings.json')
    elif a[0] == 'apply':
        if len(a) < 4:
            sys.exit('usage: localize.py apply project.json strings.ar.json OUT.json')
        apply(project, json.load(open(a[2], encoding='utf-8')), a[3])
    else:
        sys.exit(check(project))


if __name__ == '__main__':
    main()

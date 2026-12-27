#!/usr/bin/env python3
"""Render tutorial motion-graphics clips from a project JSON.

  python3 render.py TEMPLATE.html PROJECT.json OUTDIR [--only id,id] [--workers 4]
  python3 render.py TEMPLATE.html PROJECT.json OUTDIR --stills id@sec id@sec ...
  python3 render.py TEMPLATE.html PROJECT.json OUTDIR --zip 28   (split finished clips into zips under N MB)

Screenshot paths are read relative to PROJECT.json and fonts come from the skill's assets, so run it from the skill folder.

Full-screen clips -> OUTDIR/<id>.mp4 (H.264, yuv420p, CRF 18)
Overlay clips     -> OUTDIR/<id>.mov (PNG codec with alpha)
All 1920x1080 at 30 fps.
"""
import argparse
import html as html_mod
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import zipfile
from multiprocessing import Process

from _common import embed_images, font_css, load_project

FPS = 30


def _require_playwright():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit('error: rendering needs Playwright and its Chromium browser. See Requirements in the README.')
    return sync_playwright


def _require_ffmpeg():
    if not shutil.which('ffmpeg'):
        sys.exit('error: rendering needs ffmpeg on PATH')


def open_page(p, template, project):
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
    pg.route('**/fonts.gstatic.com/**', lambda r: r.abort())
    pg.add_init_script('window.__PROJECT=' + json.dumps(project, ensure_ascii=False) + ';')
    return b, pg


def setup(pg, template, cid):
    pg.goto(pathlib.Path(template).resolve().as_uri())
    pg.wait_for_timeout(150)
    theme = pg.evaluate("(()=>{try{return PRJ.brand.theme||null}catch(e){return null}})()")
    pg.add_style_tag(content=font_css(theme))  # Google Fonts is blocked during capture
    pg.evaluate('document.fonts.ready.then(()=>1)')
    info = pg.evaluate('id=>__setup(id)', cid)
    pg.wait_for_function('[...document.images].every(i=>i.complete)')
    pg.wait_for_timeout(120)
    return info


def render_ids(template, project, out, ids):
    _require_ffmpeg()
    sync_playwright = _require_playwright()
    failed = False
    with sync_playwright() as p:
        b, pg = open_page(p, template, project)
        try:
            for cid in ids:
                info = setup(pg, template, cid)
                n = round(info['dur'] * FPS)
                alpha = info['alpha']
                final = os.path.join(out, f"{cid}.{'mov' if alpha else 'mp4'}")
                tmp = final[:-4] + '.tmp' + final[-4:]
                enc = (
                    ['-c:v', 'png', '-pix_fmt', 'rgba']
                    if alpha
                    else ['-vf', 'scale=in_range=pc:out_range=tv,format=yuv420p', '-color_range', 'tv', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-movflags', '+faststart']
                )
                ff = subprocess.Popen(
                    ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'png' if alpha else 'mjpeg', '-i', '-', *enc, tmp],
                    stdin=subprocess.PIPE,
                )
                ok = False
                try:
                    for i in range(n):
                        pg.evaluate('t=>__frame(t)', i / FPS)
                        frame_bytes = pg.screenshot(type='png', omit_background=True) if alpha else pg.screenshot(type='jpeg', quality=92)
                        ff.stdin.write(frame_bytes)
                    ff.stdin.close()
                    ok = ff.wait() == 0
                except Exception as exc:
                    print('FAIL', cid, exc, flush=True)
                    try:
                        ff.terminate()
                        ff.wait(timeout=5)
                    except Exception:
                        ff.kill()
                finally:
                    if ff.stdin and not ff.stdin.closed:
                        ff.stdin.close()
                    if ok and os.path.exists(tmp):
                        os.replace(tmp, final)
                        print('ok', final, flush=True)
                    else:
                        failed = True
                        if os.path.exists(tmp):
                            os.remove(tmp)
                        print('FAIL', cid, flush=True)
        finally:
            b.close()
    if failed:
        sys.exit(1)


def stills(template, project, out, specs):
    sync_playwright = _require_playwright()
    os.makedirs(out, exist_ok=True)
    with sync_playwright() as p:
        b, pg = open_page(p, template, project)
        try:
            for s in specs:
                cid, t = s.rsplit('@', 1)
                info = setup(pg, template, cid)
                pg.evaluate('t=>__frame(t)', float(t))
                path = os.path.join(out, f'{cid}@{t}.png')
                pg.screenshot(path=path, omit_background=info['alpha'])
                print('still', path, flush=True)
        finally:
            b.close()


def split_zips(out, limit_mb, name):
    files = sorted(f for f in os.listdir(out) if f.endswith(('.mp4', '.mov', '.txt')) and '.tmp.' not in f)
    readme = [f for f in files if f.endswith('.txt')]
    clips = sorted((f for f in files if not f.endswith('.txt')), key=lambda f: -os.path.getsize(os.path.join(out, f)))
    if not clips:
        sys.exit('error: no .mp4 or .mov clips in ' + out + '. Render them first, then run --zip on the same folder.')
    bins = []
    for f in clips:  # first-fit decreasing
        sz = os.path.getsize(os.path.join(out, f))
        for bn in bins:
            if bn[0] + sz <= limit_mb * 1e6:
                bn[0] += sz
                bn[1].append(f)
                break
        else:
            bins.append([sz, [f]])
    paths = []
    for i, (_, fs) in enumerate(bins, 1):
        zp = os.path.join(os.path.dirname(os.path.abspath(out)), f'{name}_Part{i}_of_{len(bins)}.zip')
        with zipfile.ZipFile(zp, 'w', zipfile.ZIP_STORED) as z:
            for f in readme + sorted(fs):
                z.write(os.path.join(out, f), f)
        paths.append(zp)
        print('zip', zp, round(os.path.getsize(zp) / 1e6, 1), 'MB', flush=True)
    return paths


def write_readme(project, out):
    lines = [
        f"{(project.get('brand') or {}).get('project', 'Tutorial')} - motion graphics",
        'All clips 1920x1080, 30 fps.',
        '.mp4 = full-screen graphic.  .mov = overlay with transparent background (PNG codec + alpha);',
        'put overlays on a track above your footage (Premiere, Resolve, Final Cut, CapCut desktop).',
        '',
        'Where each clip goes:',
    ]
    tc = lambda t: f"{int(t // 60):02d}:{t % 60:05.2f}"
    for c in project['clips']:
        when = f"@ {tc(c['start'])} " if 'start' in c else ''
        lines.append(f"  {c['id']:<34} {when}{c.get('note', '')}")
    with open(os.path.join(out, 'README.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('template')
    ap.add_argument('project')
    ap.add_argument('out')
    ap.add_argument('--only')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--stills', nargs='+')
    ap.add_argument('--zip', type=float)
    ap.add_argument('--name', default='Motion_Graphics')
    ap.add_argument('--preview', help='write a preview/editor HTML with this project embedded, to this path')
    a = ap.parse_args()
    project = load_project(a.project)
    project_dir = os.path.dirname(os.path.abspath(a.project))
    os.makedirs(a.out, exist_ok=True)
    if not a.zip:
        embed_images(project, project_dir)
    if a.preview:
        with open(a.template, 'r', encoding='utf-8') as f:
            html_txt = f.read()
        blob = json.dumps(project, ensure_ascii=False).replace('</', '<\\/')
        html_txt = re.sub(
            r'(<script type="application/json" id="project">).*?(</script>)',
            lambda m: m.group(1) + '\n' + blob + '\n' + m.group(2),
            html_txt,
            count=1,
            flags=re.S,
        )
        title = html_mod.escape(project.get('brand', {}).get('project', 'Tutorial'))
        html_txt = re.sub(r'<title>.*?</title>', f'<title>{title} — Motion Graphics</title>', html_txt, count=1)
        with open(a.preview, 'w', encoding='utf-8') as f:
            f.write(html_txt)
        print('preview', a.preview)
        sys.exit(0)
    if a.stills:
        stills(a.template, project, a.out, a.stills)
        sys.exit(0)
    if a.zip:
        write_readme(project, a.out)
        split_zips(a.out, a.zip, a.name)
        sys.exit(0)
    _require_playwright()
    _require_ffmpeg()
    ids = a.only.split(',') if a.only else [c['id'] for c in project['clips']]
    unknown = [i for i in ids if i not in {c['id'] for c in project['clips']}]
    if unknown:
        sys.exit('error: no clip with id ' + ', '.join(unknown))
    dur = {c['id']: float(c.get('dur', 4)) for c in project['clips']}
    ids.sort(key=lambda i: -dur.get(i, 4))
    groups = [[] for _ in range(max(1, min(a.workers, len(ids))))]
    load = [0.0] * len(groups)
    for i in ids:  # balance by duration
        k = load.index(min(load))
        groups[k].append(i)
        load[k] += dur.get(i, 4)
    procs = [Process(target=render_ids, args=(a.template, project, a.out, g)) for g in groups if g]
    for proc in procs:
        proc.start()
    for proc in procs:
        proc.join()
    write_readme(project, a.out)
    if any(proc.exitcode for proc in procs):
        sys.exit(1)

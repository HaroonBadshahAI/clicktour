#!/usr/bin/env python3
"""Build the review + export page.

usage: build_preview.py project.json out.html [--fragment]
 - deduplicates and inlines every screenshot (src, steps[].src, a.src, b.src) into project["assets"] as resized JPEG data URIs
 - adds the in-browser "Export MP4 (HD)" dialog (WebCodecs H.264 + the bundled mp4-muxer, inlined) and embeds Inter/JetBrains Mono,
   so the page is ONE self-contained file that works offline, on a phone, and on any host
 - --fragment strips <!doctype>/<head> so the file can be published with the Artifact tool (declare capabilities {downloads:true})
"""
import argparse
import html
import json
import os
import re

from _common import ASSETS, embed_images, font_css, load_project, read_text, write_text


def embed_project(template_html, project):
    blob = json.dumps(project, ensure_ascii=False).replace('</', '<\\/')
    out_html = re.sub(
        r'(<script type="application/json" id="project">).*?(</script>)',
        lambda m: m.group(1) + '\n' + blob + '\n' + m.group(2),
        template_html,
        count=1,
        flags=re.S,
    )
    title = html.escape(project.get('brand', {}).get('project') or 'Tutorial')
    return re.sub(r'<title>.*?</title>', f'<title>{title} — Motion Graphics</title>', out_html, count=1)


def main():
    ap = argparse.ArgumentParser(description='Build a self-contained HTML review and MP4 export page.')
    ap.add_argument('project', help='Path to project.json')
    ap.add_argument('out', help='Output HTML path')
    ap.add_argument('--fragment', action='store_true', help='Strip <!doctype>/<head> for Artifact publishing')
    ap.add_argument('--all-fonts', action='store_true', help='Embed the fonts of every theme (used for the bundled generic player)')
    args = ap.parse_args()

    base = os.path.dirname(os.path.abspath(args.project))
    addon = read_text(os.path.join(ASSETS, 'export-addon.html'))
    muxer = read_text(os.path.join(ASSETS, 'mp4-muxer.js')).replace('</script', '<\\/script')
    cdn = '<script src="https://cdn.jsdelivr.net/npm/mp4-muxer@5.1.3/build/mp4-muxer.js"></script>'
    if cdn not in addon:
        raise SystemExit('error: export-addon.html no longer has the mp4-muxer tag this script replaces')
    addon = addon.replace(cdn, '<script>' + muxer + '</script>')

    tpl = read_text(os.path.join(ASSETS, 'template.html'))
    if '</head>' not in tpl or '</body>' not in tpl:
        raise SystemExit('error: template.html needs </head> and </body>: the fonts and the exporter are inserted there')
    tpl = tpl.replace('</body>', addon + '\n</body>', 1)
    tpl = re.sub(r'<link href="https://fonts\.googleapis\.com[^>]*>', '', tpl)
    project = embed_images(load_project(args.project), base)
    theme = '*' if args.all_fonts else (project.get('brand') or {}).get('theme')
    tpl = tpl.replace('</head>', '<style>' + font_css(theme) + '</style>\n</head>', 1)

    rendered = embed_project(tpl, project)

    if args.fragment:
        head_m = re.search(r'<head>(.*?)</head>', rendered, re.S)
        body_m = re.search(r'<body[^>]*>(.*)</body>', rendered, re.S)
        head = head_m.group(1) if head_m else ''
        body = body_m.group(1) if body_m else rendered
        head = re.sub(r'<meta charset[^>]*>|<meta name="viewport"[^>]*>|<title>.*?</title>', '', head, flags=re.S)
        name = html.escape((project.get('brand') or {}).get('project') or 'Clip Preview')
        rendered = (
            f'<title>{name[:40]}</title>\n'
            '<meta name="claude:search" content="Video-style player for an animated tutorial: play, pause, scrub with step markers, change speed, step frame by frame, autoplay the next clip, replay, go fullscreen, browse a clip playlist, edit text and brand colors, and export 1080p MP4.">\n'
            + head
            + '\n<style>:root{color-scheme:dark}</style>\n'
            + body
        )

    write_text(args.out, rendered)
    print('wrote', args.out, os.path.getsize(args.out) // 1024, 'KB')


if __name__ == '__main__':
    main()

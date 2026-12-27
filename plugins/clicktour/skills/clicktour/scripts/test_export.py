#!/usr/bin/env python3
"""Headless check of the Export MP4 dialog: python3 test_export.py preview.html [clip_id] -> writes test_out.mp4
(serves the bundled mp4-muxer instead of the CDN copy)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common  # noqa: F401  (console encoding and wildcards)
import asyncio
import base64
import os
import pathlib
import sys

if __name__ == '__main__' and (len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help')):
    print(__doc__)
    sys.exit(0 if len(sys.argv) > 1 else 2)

try:
    from playwright.async_api import async_playwright
except ImportError:
    sys.exit('error: this check needs Playwright and its Chromium browser (see Requirements in the README)')

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, '..', 'assets', 'mp4-muxer.js'), 'r', encoding='utf-8') as f:
    MUX = f.read()


async def main(path, cid):
    async with async_playwright() as p:
        try:
            b = await p.chromium.launch(channel='chrome')
        except Exception:
            b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1500, 'height': 900})

        async def route(r):
            u = r.request.url
            if 'mp4-muxer' in u:
                await r.fulfill(body=MUX, content_type='application/javascript')
            elif 'fonts.googleapis' in u:
                await r.fulfill(body='', content_type='text/css')
            else:
                await r.continue_()

        try:
            await pg.route('**/*', route)
            pg.on('pageerror', lambda e: print('pageerror', e))
            await pg.goto(pathlib.Path(path).resolve().as_uri())
            await pg.wait_for_timeout(1500)
            r = await pg.evaluate(
                """async(id)=>{if(id)load(PRJ.clips.find(c=>c.id===id));const t0=performance.now();const b=await window.__exportTest('cur');let s=null;if(b){const u=new Uint8Array(await b.arrayBuffer());let bin='';for(let i=0;i<u.length;i+=32768)bin+=String.fromCharCode.apply(null,u.subarray(i,i+32768));s=btoa(bin)}return {size:b?b.size:0,msg:document.querySelector('#xmsg').textContent,sec:(performance.now()-t0)/1000,b64:s}}""",
                cid,
            )
            if r['b64']:
                with open('test_out.mp4', 'wb') as out:
                    out.write(base64.b64decode(r['b64']))
            r.pop('b64')
            print(r)
            if r['size'] == 0:
                sys.exit(1)
        finally:
            await b.close()


if __name__ == '__main__':
    asyncio.run(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))

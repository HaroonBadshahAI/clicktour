"""Headless self-test of every clip in a review page: python3 test_clips.py preview.html [--defaults]
Steps each clip through its timeline and checks: no script errors, no NaN styles, visible content, nothing outside the frame.
--defaults replaces the project with one clip of every template type (default props) to test the template engine itself.
Needs Playwright + Pillow. Prints PASS/FAIL per clip; exit code 1 if any FAIL."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common  # noqa: F401  (console encoding and wildcards)
import asyncio
import io
import os
import pathlib
import sys
from PIL import Image, ImageChops, ImageStat


if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
    print(__doc__)
    sys.exit(0 if len(sys.argv) > 1 else 2)

try:
    from playwright.async_api import async_playwright
except ImportError:
    sys.exit('error: this check needs Playwright and its Chromium browser (see Requirements in the README)')

SRC = pathlib.Path(sys.argv[1]).resolve().as_uri()
DEFAULTS = '--defaults' in sys.argv
JS = """async (args)=>{const [id,ts]=args;const c=PRJ.clips.find(x=>x.id===id);const out={errs:[],over:[],nan:0,vis:[]};
 try{load(c)}catch(e){out.errs.push('load: '+e.message)}
 await Promise.all([...stage.querySelectorAll('img')].map(i=>i.decode().catch(()=>{})));
 playing=false;const sr=stage.getBoundingClientRect(),k=sr.width/1920;
 const lost=[...stage.querySelectorAll('img')].filter(i=>i.getAttribute('src')&&!(i.complete&&i.naturalWidth)).length;if(lost)out.errs.push(lost+' broken image(s)');
 const bad=[...stage.querySelectorAll('*')].find(e=>!e.children.length&&/^(Error:|Unknown type)/.test(e.textContent));if(bad)out.errs.push(bad.textContent);
 ts.forEach(t=>{try{draw(t)}catch(e){out.errs.push('draw@'+t.toFixed(2)+': '+e.message);return}
  let vis=0;[...stage.querySelectorAll('*')].forEach(e=>{const st=e.style;if((st.transform||'').includes('NaN')||(st.opacity||'').includes('NaN')||(st.left||'').includes('NaN')||(st.width||'').includes('NaN'))out.nan++;
   if((!e.children.length||[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))&&(e.textContent.trim()||e.tagName==='IMG')){let o=1,n=e;while(n&&n!==stage){const cs=getComputedStyle(n);o*=parseFloat(cs.opacity);n=n.parentElement}
    if(o>.6){vis++;const r=e.getBoundingClientRect();if(r.width>0&&(r.left<sr.left-12*k||r.right>sr.right+12*k||r.top<sr.top-12*k||r.bottom>sr.bottom+12*k)){
     // ignore elements clipped by an overflow:hidden ancestor
     let p=e.parentElement,clipped=false;while(p&&p!==stage){const cs=getComputedStyle(p);if(cs.overflow==='hidden'){const pr=p.getBoundingClientRect();if(pr.left>=sr.left-12*k&&pr.right<=sr.right+12*k&&pr.top>=sr.top-12*k&&pr.bottom<=sr.bottom+12*k){clipped=true;break}}p=p.parentElement}
     if(!clipped)out.over.push((e.textContent||e.tagName).trim().slice(0,28)+'@'+t.toFixed(1))}}}});
  out.vis.push(vis)});
 return out}"""
T_ALPHA = {}


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1600, 'height': 960})
        gerr = []
        pg.on('pageerror', lambda e: gerr.append(str(e)))
        try:
            await pg.goto(SRC)
            await pg.wait_for_timeout(1500)
            if DEFAULTS:
                await pg.evaluate("PRJ.clips=Object.entries(T).map(([k,v])=>({id:'def_'+k,type:k,dur:v.dur,note:'',props:structuredClone(v.props)}));renderList()")
            lst = await pg.evaluate("__list()")
            T_ALPHA.update({c['type']: c['alpha'] for c in lst})
            rows, bad = [], 0
            for c in lst:
                D = c['dur']
                fr = [0.08, 0.3, 0.5, 0.7, 0.92]
                ts = [D * f for f in fr]
                r = await pg.evaluate(JS, [c['id'], ts])
                shots = []
                for t in ts:
                    await pg.evaluate("t=>draw(t)", t)
                    await pg.wait_for_timeout(60)
                    shots.append(Image.open(io.BytesIO(await pg.locator('#stage').screenshot())).convert('RGB').resize((480, 270)))
                diffs = [round(sum(ImageStat.Stat(ImageChops.difference(shots[i], shots[i + 1])).mean) / 3, 2) for i in range(len(shots) - 1)]
                moving = sum(1 for d in diffs if d > 0.04)
                ok = not r['errs'] and not r['over'] and r['nan'] == 0 and moving >= 1  # many clips hold still once they have entered
                if c['type'] not in ('hyper_caption', 'caption') and r['vis'][2] == 0:
                    ok = False
                rows.append((c['id'], c['type'], 'PASS' if ok else 'FAIL', diffs, r['vis'][2], r['errs'][:2], r['nan'], sorted(set(r['over']))[:3]))
                bad += not ok
            for x in rows:
                print(f"{x[2]}  {x[0]:<22} {x[1]:<16} motion={x[3]} visible@mid={x[4]} nan={x[6]} errs={x[5]} overflow={x[7]}")
            print('page errors:', gerr)
            print('FAILED:', bad, 'of', len(rows))
        finally:
            await b.close()
        sys.exit(1 if bad or gerr else 0)


if __name__ == '__main__':
    asyncio.run(main())

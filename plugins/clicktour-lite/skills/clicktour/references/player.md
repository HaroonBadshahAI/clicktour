# The tutorial page

Save this as `tutorial.html` in the folder that holds the screenshots, then replace `STEPS`, the title and the accent colour.
Each step: `img` (relative path), `w`/`h` (image pixels), `box` (target in those pixels), `scene`, `label`, `sub`.

```html
<!doctype html>
<html lang="en" dir="ltr">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tutorial</title>
<style>
  :root { --accent: #2563eb }
  body { margin: 0; font: 16px/1.4 system-ui, sans-serif; background: #f4f4f5; color: #1e1e22; text-align: center }
  main { max-width: 1100px; margin: auto; padding: 16px }
  .view { overflow: hidden; border: 1px solid #d8d8d8; border-radius: 12px; background: #fff }
  .stage { position: relative; transition: transform .8s ease }
  .stage img { display: block; width: 100% }
  .ring, .num, .cur { position: absolute; transition: all .8s ease }
  .ring { border: 3px solid var(--accent); border-radius: 8px; box-sizing: border-box }
  .num { width: 26px; height: 26px; line-height: 26px; margin: -13px; border-radius: 50%; background: var(--accent); color: #fff }
  .cur { width: 0; height: 0; border-left: 14px solid #111; border-bottom: 10px solid transparent; border-top: 4px solid transparent }
  h1 { font-size: 22px; margin: 12px 0 0 }
  button { font: inherit; padding: 8px 16px; margin: 4px; min-width: 88px }
  @media (prefers-reduced-motion: reduce) { .stage, .ring, .num, .cur { transition: none } }
</style>
<main>
  <p id="scene"></p>
  <div class="view"><div class="stage" id="stage">
    <img id="shot" alt=""><div class="ring" id="ring"></div><div class="num" id="num"></div><div class="cur" id="cur"></div>
  </div></div>
  <div aria-live="polite"><h1 id="label"></h1><p id="sub"></p></div>
  <button id="prev">Back</button><button id="play">Play</button><button id="next">Next</button>
</main>
<script>
  const STEPS = [
    { img: 'img/first.png', w: 1440, h: 900, box: { x: 1290, y: 24, w: 120, h: 48 },
      scene: 'Scene 01', label: 'Click New task', sub: 'Top right of the board' }
  ];
  const el = id => document.getElementById(id);
  let i = 0, timer = null;
  function place(node, style) { Object.assign(node.style, style); }
  function show(n) {
    i = (n + STEPS.length) % STEPS.length;
    const s = STEPS[i], b = s.box;
    const pc = (v, total) => (100 * v / total) + '%';
    el('shot').src = s.img;
    el('shot').alt = s.label;
    el('scene').textContent = s.scene + ' (' + (i + 1) + ' of ' + STEPS.length + ')';
    el('label').textContent = s.label;
    el('sub').textContent = s.sub;
    el('num').textContent = i + 1;
    place(el('ring'), { left: pc(b.x, s.w), top: pc(b.y, s.h), width: pc(b.w, s.w), height: pc(b.h, s.h) });
    place(el('num'), { left: pc(b.x, s.w), top: pc(b.y, s.h) });
    place(el('cur'), { left: pc(b.x + b.w / 2, s.w), top: pc(b.y + b.h / 2, s.h) });
    place(el('stage'), { transformOrigin: pc(b.x + b.w / 2, s.w) + ' ' + pc(b.y + b.h / 2, s.h), transform: 'scale(1.35)' });
  }
  function stop() { clearInterval(timer); timer = null; el('play').textContent = 'Play'; }
  el('prev').onclick = () => { stop(); show(i - 1); };
  el('next').onclick = () => { stop(); show(i + 1); };
  el('play').onclick = () => {
    if (timer) return stop();
    el('play').textContent = 'Pause';
    timer = setInterval(() => show(i + 1), 3500);
  };
  addEventListener('keydown', e => {
    if (e.key === 'ArrowRight') el('next').click();
    if (e.key === 'ArrowLeft') el('prev').click();
  });
  show(0);
</script>
</html>
```

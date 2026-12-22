# Troubleshooting, gotchas and engine maintenance

## Gotchas
- `scripts/validate.py` automates most of the rules below; run it before rendering.
- A cursor stays where it last landed. The template fades it out while it is cropped by the window edge; set `"cursor":true` on a later step to move it.
- Crossfades between screenshots are mid-transition at some t: pick still times just after a step starts + 1 s.
- `cards` uses width 640 for 2 cards, 500 for 3; keep names ≤ 15 chars and descs ≤ 2 lines.
- agents_flow: ≥ 2.2 + 1.9×cards seconds. prompt_typing: dur ≈ chars/25 + 5.
- render.py waits for `document.images` to load; large PNGs (2560+ px) slow capture, downscale first.
- Fonts: Inter + JetBrains Mono (SIL OFL) are embedded for export; Google Fonts is blocked during capture, system
  fallback glyphs appear for arrows/↵.

## Changing the engine
After editing `assets/template.html` or `assets/export-addon.html`, run `python3 scripts/build_viewer.py` (builds `clicktour-viewer.html`),
then run `python3 scripts/test_clips.py clicktour-viewer.html --defaults` to self-test every clip type.

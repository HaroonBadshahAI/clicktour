# Review player and MP4 export

## Review player
The review page is a video-style player: play/pause, ±5 s skip, frame step, speed 0.5–2×, scrub bar with step markers and hover labels,
clip playlist with a whole-tutorial progress bar, a drag-to-set focus area for `ui_walk` steps in the Edit panel, "Play all", autoplay-next with a 4 s countdown end screen (replay / up next / export on the last clip),
loop, focus mode and fullscreen, keyboard shortcuts (press ?), and an Edit panel for text and brand colours. Preferences (speed, autoplay, loop) are remembered per browser.

## Export dialog notes
- In the page: bottom-right **⬇ Export MP4 (HD)** → scope (this clip / Part NN by id prefix / whole project), quality
  6/10/16 Mbps, include-overlays checkbox (overlays drawn on the light ground; use .mov for transparency), Start, then Save MP4
  (uses the `downloads` capability). ~20-30 frames/s; whole 500 s project ≈ 10-15 min and ~400 MB at 6 Mbps → advise per-Part exports if memory is short.
- How it works: each frame `upd(t)` → clone `#stage` → SVG `<foreignObject>` with page CSS + embedded fonts, loaded as a
  `data:` URL (a `blob:` URL taints the canvas) → canvas → `VideoFrame` → `VideoEncoder` (avc1.640028) → mp4-muxer.
- Exports estimated above 200 MB are written straight to a file in Chrome/Edge. Every screenshot must be embedded, so export from a
  page built by `build_preview.py` or after adding the screenshots in the Edit panel.
- Needs WebCodecs (desktop Chrome/Edge, Chrome on Android); the dialog says so on other browsers. Hard cuts between clips; clip order = project order, so keep it in scene order.

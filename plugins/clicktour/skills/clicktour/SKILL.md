---
name: "clicktour"
version: "1.3.2"
description: "This skill should be used when the user provides app or software screenshots (or a UI image pack) and asks to \"make a tutorial from these screenshots\", \"turn these screens into a how-to video\", \"create a click-by-click walkthrough\", \"animate this UI flow\", or \"build a software tutorial without recording\". Studies each screen, works out the steps from visible evidence, and builds an animated walkthrough (zoom, cursor, numbered highlights, captions, recap, end card) delivered as one offline HTML player with in-browser 1080p MP4 export. Not for editing existing videos or for designing new UI."
---

# Clicktour: screenshots to animated tutorial (+ MP4 export)
MIT licence. Bundled third-party files are listed in `THIRD-PARTY.md` next to this file.

One project JSON (brand + clips) drives `assets/template.html` (DOM engine, 50 deterministic clip types).
`scripts/render.py` films clips in Chromium (full-screen → .mp4, overlays → .mov alpha). `scripts/build_preview.py`
makes a single-file review page with an **Export MP4 (HD 1080p)** dialog (WebCodecs H.264 + mp4-muxer, nothing uploaded).
Read `references/clip-types.md` before writing the project. Besides `ui_walk` it has rich templates (title card, device showcase, feature grid, stats, timeline, terminal, compare slider, tip card, checklist), 10 caption styles, window entrances and animated backdrops (`brand.bgStyle`): mix them so a tutorial is not one repeated layout (suggested rhythm: title_card, ui_walk clips, a showcase or grid for the overview, tip_card for gotchas, recap, end_card). `examples/acme-tasks/` is a complete, licence-clean example: a fictional app ("Acme Tasks"),
its screenshots (`img/`) and a short `project.json`. Copy it as a starting point; image paths are relative `img/…`.

## Works on (any agent, any device)
The output is **one self-contained `.html` file** (fonts, video encoder and screenshots inlined; no network needed). It plays on desktop and phone browsers,
has touch controls (tap = play/pause, double-tap left/right = ∓5 s, centre = focus mode) and can be hosted anywhere or just opened from storage.
Pick the mode that matches the available tools:
| Mode | Available | Do this |
|---|---|---|
| **Full** | shell + Python 3 + Pillow | the whole workflow below |
| **Light** | shell + Python, no Chromium/ffmpeg | skip stills and `render.py` (steps 7-8, 10); check the page in the player instead |
| **No shell** (phone chat apps, agents without code tools) | file writing or just chat | write `project.json` by hand from `references/clip-types.md` and the example; give the user the generic player, https://github.com/HaroonBadshahAI/clicktour/releases/latest/download/clicktour-viewer.html (a release download, not part of the plugin; you cannot fetch or build it without a shell). They open it, press **E** → Project, paste the JSON, and add the screenshots there. The page lists any screenshot still missing |
MP4 export needs WebCodecs: desktop Chrome/Edge or Chrome on Android. Elsewhere (iPhone Safari, Firefox) the page still plays, scrubs and edits, and says so in the export dialog.
On Windows use `python` for `python3`; no step needs a Unix-only command except the optional `nohup`.

## Requirements
Required: Python 3 with Pillow (palette, validate, timing, review page). For reading screens: `numpy` plus the `tesseract` command (OCR), and OpenCV for text on coloured buttons; without them fall back to the grid sheet and the check images. Optional: Playwright with its Chromium browser, and ffmpeg/ffprobe, for `render.py` stills and MP4/MOV files. Run `python3 scripts/check_env.py` first to see which mode applies. Do not install anything yourself: if something is missing, tell the user which package it is (the plugin's README lists them) and carry on in the mode that works. `voiceover.py` downloads the voice model (about 350 MB, from GitHub) on its first real run: say so and get the user's agreement first. Run all `scripts/` and `assets/` paths from this skill's folder; if they are not found, look one level down (`skills/clicktour/`).

## Honesty rules (do not skip)
- Screenshots are not a recording of the creator's own run. Every `ui_walk` carries a `credit` chip naming the source
  ("Sample app · mock UI", or "Vendor demo · not our product"). Never fake results, reports, numbers or a completed action; never overlay
  invented UI text on a real screenshot. Describe only what the screenshot actually shows; if a step needs a screen that was not provided
  (a first run, a generated report), leave a placeholder note and tell the user which shots they still have to add.
- Check claims against the vendor's own docs/screens (a feature may behave differently from how marketing words it; a setting may
  apply only to some install types; label old UIs and which screen a shot is from). Say so in clip text
  and in the hand-over message.
- Every label is backed by what is visible. A step states the state the shot shows ("Weekly report is off"), never an outcome it does not
  show ("Turned it off"). Put the proof in the step's `evidence` field. A flow link between two shots needs evidence too (see `references/screen-analysis.md`);
  if it is not there, say the link is a guess or ask.
- Keep real UI colours (screenshots, third-party logos). Brand colours apply to graphics only. The logo is the one the screenshots show: never a logo of another company, never a redrawn or invented mark.

## Workflow (input = screenshots only; no script)
The scenes explain themselves from the screens, so no script is needed. A voice-over (English) and an Arabic or other right-to-left version are optional steps 9 and 10.
1. **Inventory.** Unzip every image pack (each in its own new folder; read any guide/shot-order file; filenames and numbering often give the order).
   Duplicate zips are common: compare before reading. Ask at most one question, and only if needed: what is the tutorial's goal / audience, if it is not obvious from the screens.
2. **Understand the screens (screen map, flow, targets). Read `references/screen-analysis.md` first.**
   a. *Screen map.* `python3 scripts/ui_map.py img/*.png --out screens.json --overlay maps/`, then VIEW every `maps/*.map.png`. For each screen write its name
      (from the visible title, tab or breadcrumb), the kind and state of every control that matters (button, input, toggle, checkbox, tab, menu; on/off, filled, selected, disabled),
      the one primary action, and whether a dialog is open. Add controls OCR cannot read (switches, icon buttons) by hand. Describe only what is visible.
   b. *Flow.* Order the screens with evidence (guide file, numbering, a typed value carried over, a dialog opening, the selected tab). For every consecutive pair run
      `python3 scripts/diff_shots.py a.png b.png --out d.png` and write one line: what changed, which visible control triggered it, how sure the call is.
      Identical shots are one state, not two steps. A screen with no visible way in, or a gap in the story, is not filled with text: ask ONE batched question
      about the uncertain pairs, or leave a placeholder and name the shot still needed.
   c. *Targets.* Per step pick the trigger control of that link (or the result / primary action on the last shot); forms go field by field in reading order, then submit;
      toggles name the state the shot shows; with many buttons highlight the one that moves the task forward. One action per step.
   Group the pairs into scenes in the natural order of the task (open → set up → do → result) and name each scene from what is visible.
3. **Brand logo and colours from the screenshots (always, before writing clips).** The graphics must carry the app's own mark and colours, never an invented letter or a default orange.
   a. *Logo.* Unless the user supplied a logo file (then `python3 scripts/logo.py use their-logo.png --out img/logo.png --write project.json`), run
      `python3 scripts/logo.py find img/*.png --out maps/logo_candidates.png`, VIEW the sheet, and take the real logo (usually top-left of the sidebar or header).
      Then `python3 scripts/logo.py crop img/<shot>.png --box x,y,w,h --out img/logo.png --write project.json`. It removes a flat background, enlarges small marks,
      sets `brand.logo`, and sets `brand.accent` from the logo's own colour. Set `brand.name` to the app's name. If no logo is visible on any screen, say so in the
      hand-over and ask for the logo file; only then fall back to `letter`. Use the logo only for the product the screenshots show (see the honesty rules).
   b. *Colours.* Then `python3 scripts/palette.py img/*.png --write project.json` (add `--swatch palette.png` to look at it). The logo colour stays the accent (first choice);
      the gradient partner is another vivid colour from the UI (else a neighbouring hue steered away from purple/pink) and the background is tinted from the UI's neutral.
      Without a logo colour it takes the app's most common vivid colour (e.g. its primary button) as the accent. White text on the accent is kept readable (>= 3.5:1).
      Greyscale screenshots with no logo colour fall back to the default orange.
   Light theme by default (graphite #1E1E22 text, grey #D8D8D8 borders); a `brand.theme` preset replaces the look but `keepBrandColors` keeps these colours. Premium minimal 2D: no neon glow, heavy shadows or 3D. Screenshot pixels are never recoloured.
4. **Focus coordinates.** Take each step's `focus` from the element's box in `screens.json` (exact pixels from `ui_map.py`), pad 4-8 px. For controls OCR cannot see, or to double-check,
   `python3 scripts/sheet.py grid out.png a.png b.png c.png d.png` draws a pixel grid labelled in original coordinates. Downscale giant images (<=1600 px wide)
   BEFORE running `ui_map.py` and scale nothing afterwards. Copy images to `<work>/img/`.
5. **Write `project.json`**, one scene (`ui_walk`) per task, 3-5 steps each, one action per step with a short label ("Click New task") and a sub-line saying where/what ("Top right of the board").
   Add a `kinetic` hook first, `prompt_typing` for any prompt that is visible in a screenshot (copy it exactly), `cards`/`agents_flow` where the screens show choices or agents,
   `recap` + `end_card` last, small overlays (`caption`, `lower_third`) for warnings. `note` = "Scene 02 · create a task". Short on-screen text (a caption reads in ~2 s).
   On every `ui_walk` step also write `target` (exact on-screen text of the clicked or filled control), `kind` (button, input, toggle, checkbox, tab, menu, region, ...), `state` where it matters and
   `evidence` (what in the shot proves the label). The template ignores these; `check_focus.py` and the hand-over use them.
   Use `"layout":"focus"` for click-by-click scenes (UI large, caption bar below, numbered badge on the target) and the default split layout for overviews.
   **Motion style.** Default is smooth. For short-form / social / punchy tutorials set `"motion":"hyper"` on `ui_walk` (fast whip-zoom with overshoot, motion blur while the camera moves, quick cuts between screens, quicker highlight and cursor)
   and use `hyper_caption` for words that slam in one by one (`style` slam | pop | slide, `pos` bottom | center | top, `*accent*` words get a highlight bar). 2-6 words per caption; one per key action, not per step.
   **Theme and caption looks.** Offer a look when the user names a mood or platform: `"theme"` in `brand` (`lime-studio`, `neon-vault`, `archival-print`, `grid-contrast`, `signal-emerald`, `crescent-rtl` for Arabic/Urdu) and `hyper_caption` styles `frost`, `pure`, `fade`. Without a request keep the default look. Details in `references/themes-and-captions.md`.
   Duration: do not guess. `python3 scripts/auto_timing.py project.json` sets each scene's length and step times from the text on screen (`--pace slow` leaves room for a slower voice).
6. **Check the boxes.** (Without `tesseract` it draws the check images only, to look at.) `python3 scripts/check_focus.py project.json --out check/` reads the text inside every highlight box and compares it with the step's `target`: FAIL means the box is on the wrong control.
   Fix and rerun until there are no FAILs, then open `check/*.check.png` (numbered boxes on the real screenshots) and confirm each number sits on the control its label names.
   Toggles, checkboxes and icons are not text-checked: they need `evidence` and a look at the image. Read every label against its `evidence` once.
6b. **Validate.** `python3 scripts/validate.py project.json` lints ids, types, durations, image paths/sizes, focus boxes, and predicts cursor/zoom cropping per `ui_walk` step. Fix every ERROR; read the warnings.
7. **Stills first.** `python3 scripts/render.py assets/template.html project.json stills --stills id@t …` (run from the skill
   folder; `project.json` may live anywhere, its image paths are read relative to it). Make a contact sheet
   (`scripts/sheet.py contact out.png f1.png f2.png …`) and look: text overflow, mis-placed focus boxes, crossfade moments.
   Fix, re-check only what changed. Choose t at 70-80 % of a step.
8. **Render all** in the background (it takes minutes): `nohup python3 scripts/render.py assets/template.html project.json out --workers 2 > log &`,
   poll `log`; then `ffprobe` every file (mp4: h264 1920×1080 yuv420p; mov: png rgba; right durations).
9. **Voice-over (optional, English).** Offer it when the user wants narration. `python3 scripts/voiceover_notes.py project.json` writes suggested lines per scene, taken only from what the scene shows. Edit them into each clip's `"narration"` (or a `lines.json`), then `python3 scripts/voiceover.py project.json --check`. If a line is longer than its scene, `--fit` lengthens that scene and the clips are re-rendered. Join the clips into one MP4 (or use the exported one) and run `python3 scripts/voiceover.py project.json --video tutorial.mp4 --voice am_michael`. It downloads the voice once (about 350 MB), runs offline, and writes `tutorial-voiceover.mp4`. Say plainly that the voice was not heard by Claude: the creator must listen once for names and numbers. Never read private text aloud that is not on screen.
10. **Arabic / right-to-left version (optional).** For "in Arabic", "RTL", "translate the captions": `python3 scripts/localize.py extract project.json strings.json`, translate every value into Arabic (keep keys, `*stars*`, `{braces}`; keep commands, file names, URLs and brand names in Latin), `python3 scripts/localize.py apply project.json strings.ar.json project.ar.json`, then `localize.py check`, `validate.py`, re-render and look at stills: the stage must read right to left with the logo and colours unchanged. Screenshots stay as they are. There is no Arabic voice-over; offer captions only or the creator's own recording.
11. **Package.** `python3 scripts/render.py assets/template.html project.json out --zip 28 --name <Tutorial>_Graphics` (README with
   placement per clip) and send the zips.
12. **Review + export page.** `python3 scripts/build_preview.py project.json preview.html` writes the single self-contained file. Deliver it
   in whatever way the host allows (attach the .html, host it, or publish it). Claude Artifacts: add `--fragment`, publish, then declare the
   `downloads` capability so Save MP4 works. Self-test: `python3 scripts/test_clips.py preview.html` steps every clip through its timeline (errors, NaN, motion, clipping); add `--defaults` to test every template type. Optional headless export check: `python3 scripts/test_export.py preview.html <clip_id>` → `test_out.mp4`; confirm
   with ffprobe (H.264 High, 1920×1080, 30 fps) and by viewing one frame.
13. Hand over: what was built, which flow links were evidence-based and which were guesses, which shots are still missing, the honesty caveats (placeholders, labelled demo UI, anything not visible in the screenshots), what
   still needs the creator's own footage, and whether a voice-over or an Arabic version was made (scenes are timed to their on-screen text; `voiceover.py --fit` adjusts lengths to the narration).

## Additional resources
- `references/clip-types.md` — every clip type and its props (read before writing `project.json`).
- `references/screen-analysis.md` — how to read screens, link them into a flow and pick targets (read at step 2).
- `references/player-and-export.md` — review player features and the MP4 export dialog (read when delivering).
- `references/themes-and-captions.md` — theme presets, the frost/pure/fade caption styles and the extra UI-flow and effect clips (read when the user asks for a look or mood).
- `references/troubleshooting.md` — gotchas, timing rules and engine maintenance (read when a render or check misbehaves).
- `examples/acme-tasks/` — complete sample project; `scripts/check_env.py` — tool availability check.

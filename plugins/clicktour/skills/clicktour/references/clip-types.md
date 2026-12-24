# Clip types for UI explainer videos

Every clip: `{"id","type","dur","note","props"}`. `id` numbered in scene order (`04a_routine_prompt`), `dur` seconds,
`note` = where it goes in the edit (scene number + what it shows). In text props `*words*` renders in the accent colour.
The classic overlay and full-screen types are listed at the end of this file.

## New in this skill (full-screen .mp4)

### `ui_walk` — animated walkthrough of real screenshots (the workhorse)
Left column: kicker, title, up to 4-5 numbered steps that light up in turn. Right: a window frame showing the
screenshot; per step the camera eases to a focus rectangle, a highlight box draws on it, images crossfade between steps,
an optional cursor glides to the focus and clicks (ripple).
```
{"kicker":"PART 03 · THE WORKSPACE","title":"Everything in one *sidebar*","winTitle":"Acme Tasks",
 "credit":"Sample app · mock UI","zoom":1.8,"view":[1280,880],
 "steps":[{"src":"img/a.png","w":1440,"h":900,"label":"One sidebar","sub":"Chats, Agents, Routines",
           "focus":{"x":10,"y":60,"w":190,"h":215},"cursor":true,"click":true,"zoom":2.2}]}
```
- `src`,`w`,`h`: the image and its pixel size. `focus`: rectangle in that image's pixels (null = whole image, no highlight).
- Window size comes from the first step's aspect (or `view:[w,h]`); other aspect ratios are letterboxed.
- `credit` is the source chip under the window: always say whose UI it is and when it is not the creator's own run.
- Optional audit fields per step, ignored by the template and used by `check_focus.py` / the hand-over: `target` (exact on-screen text of the control), `kind` (button, input, toggle, checkbox, tab, menu, region, icon, ...), `state` (on/off, filled, ...), `evidence` (what in the shot proves the label). See `references/screen-analysis.md`.
- Steps share the clip duration equally (1.3 s in, 1.3 s out). Keep clips 12-18 s for 3-4 steps.
- `"at": seconds` on a step sets exactly when it starts (inside the clip); Give every step an `at` or none.
- `"motion": "hyper"` = hyper-motion camera: whip-zoom with overshoot (0.42 s moves), motion blur while moving, near-instant crossfades, fast window slam-in, quicker highlight/cursor. Default `"smooth"`. Combine freely with `layout`.
- `"layout": "focus"` = big UI. The window uses almost the whole screen (up to ~1700 px wide) and the step label sits in a caption bar under it,
  with a numbered badge on the highlight and progress dots. Default `"split"` = small UI beside a numbered step list.
  Use focus for click-here / fill-this tutorials (1 action per step, 3-5 steps); use split for overviews where the list itself is the message.
  Keep a bottom overlay (`caption`, `lower_third`) out of focus clips: it would cover the bar.

### `hyper_caption` (overlay, .mov) — punchy word-by-word caption
`{"text":"Click *New task* now","style":"slam","pos":"bottom","size":104}`. Words land one at a time (`slam`: big → small with a tiny shake and tilt; `pop`: overshoot scale; `slide`: slide in),
`*accent*` words take the brand colour with a gradient underline that sweeps in, dark text with a white halo so it reads on any footage. 2-6 words; `dur` ≈ 1.3 + 0.3 × words (auto_timing does it).

### `prompt_typing` — a prompt typed into a chat box
`{"kicker","title","agent","text","chips":[..]}`. `text` types out (accent words with `*..*`), caret blinks, Send pulses,
then `chips` (the 3-4 requirements) pop in. Typing speed adapts to `dur` (types until dur-3.6 s): about 25 chars/s, so
`dur ≈ len(text)/25 + 5`. Font shrinks for long prompts (>340, >520 chars).

### `kinetic` — kinetic typography hook
`{"kicker","lines":["Researches.","*Manages a team.*"],"sub","size":118}`. Lines rise through masks one after another,
the accent line gets a gradient fill. Use for hooks and one-line theses (6-10 s).

### `agents_flow` — multi-agent collaboration graphic
`{"kicker","title","agents":[{"name","role","icon"}],"result":{"name","sub"},"caption"}`. Cards appear, then each lights up
in turn with an orange connector and travelling dot into the next; 2-3 agents + result; caption fades in near the end
(`dur` ≥ 2.2 + 1.9 × cards + 2).

### `recap` — numbered grid for the final overview
`{"kicker","title","items":[["monitor","A unified dashboard"], ...]}` up to 10 items, 2 columns, staggered 0.55 s.


## Brand
`{"project","name","logo":"img/logo.png","accent":"#F96B00","accent2":"#FFAA00","bg":"#F7F7F6"}`. Optional: `letter` (fallback glyph when there is no logo), `logoBg` (tile colour behind the logo, default white), `bgStyle`, `templateLabels`.
`logo` is a transparent PNG cropped from the screenshots with `scripts/logo.py`; every app-icon spot (title card, end card, logo reveal, toast, sync, reveal) shows it instead of the letter.
The templates are **light theme**: keep `bg` light (`validate.py` warns when it is dark). `letter` is only the fallback app-icon glyph (1-2 characters) when there is no `logo`;
`accent2` is the second colour of gradients. Derived tokens: `--a --a2 --aT (13% tint) --aT2 --aB --aG --a2G --aL --sbg`.

## Adding a type
`T.<name>={alpha,label,dur,props,build(root,props,brand,dur){...;return t=>{...}}}` in `assets/template.html`.
`build` creates DOM inside `root` (1920x1080). The returned function sets every animated style from `t` alone (no timers, no randomness)
so any frame can be drawn in any order; that is what keeps `render.py` and the in-browser exporter deterministic.
Helpers: `E()` element, `tr()` translate/scale/opacity, `S()`, `P(t,a,b)` 0-1 progress, `eo/eio/eb` easing, `L()` lerp, `cl()` clamp,
`io(t,dur)` enter/exit fade, `fmt()` text with `*accent*`, `esc()`, `icon(name,size,stroke)`, `imgSrc(path)` for screenshots, `CURSOR`.
Afterwards add rules to `validate.py`, a duration to `auto_timing.py`, a row here, and run `scripts/build_viewer.py` and attach the file to the next release.

## Classic overlay and full-screen types
Every clip in a project is `{"id", "type", "dur", "note", "props"}`.
- `id`: file name (letters, digits, `_ - .`); prefix with a number so clips sort in scene order (`03_install_path`).
- `dur`: seconds. `note`: where it goes in the edit ("Step 4, 6:30"), copied into README.txt.
- In any text prop, `*words*` renders in the accent colour and `\n` makes a line break.
- Colours (`color`, `iconColor`): `accent`, `ok` (green), `warn` (yellow), `bad` (red), `info` (blue), `muted`, or a hex.
- Icons: monitor, shield, warn, lock, wifi, nodoc, folder, timer, pen, check, bolt, image, download, gear, star, chat, code, globe, user, rocket, mail, bell.

## Overlays (transparent .mov, sit on top of footage)

`caption`, `lower_third`, `chapter` etc. Text is graphite with a white halo for light footage. In the MP4 export they are
drawn on the light background (MP4 has no alpha); the `.mov` files are for editors.

| type | use for | props |
|---|---|---|
| `caption` | hook / punchline caption, bottom centre | `lead`, `accent` |
| `lower_third` | named step, setting, warning; optional menu path that lights up | `icon`, `iconColor`, `title`, `sub`, `path` (list, may be empty), `note` |
| `chapter` | chapter tag, top left | `kicker` ("STEP 4 OF 7"), `title` |
| `loop_tag` | "Claude is building…" style tag over any time-lapse; seamless when `dur` is 3 | `text`, `chip` (or "") |
| `callout` | hand-drawn red circle + typed caption (a bug, a fix prompt, a hotspot) | `label`, `text`, `circle` `{x,y,rx,ry}` in 1920×1080 px |
| `before_after` | divider for split-screen comparisons | `left`, `right` |
| `menu_path` | cursor clicking through a menu; 2–5 segments; `"Name [TAG]"` adds a small tag | `segments`, `warning` (or "") |
| `check_badge` | success moment | `title`, `sub`, `color` |
| `toast` | desktop notification, bottom right (app name defaults to brand) | `app`, `title`, `body` |
| `bullets` | panel of 2–5 points appearing in sync with voice-over | `heading`, `gap` (s between bullets), `items` `[[icon, text, color?], …]` |

## Full-screen (.mp4 with brand background)

| type | use for | props |
|---|---|---|
| `reveal` | "chat → app window → icon drops into taskbar" product reveal (fixed 7 s choreography) | `title`, `chips` (list), `message`, `reply`, `tagline` |
| `prompt_anatomy` | a prompt or code block whose parts highlight in turn; 2–6 parts | `title`, `parts` `[[label, desc], …]`, `lines` `[[text, partIndex or -1], …]` |
| `sync` | two windows linked; a change on the left travels to the right | `status`, `left`, `right`, `request`, `block`, `caption` |
| `tiers` | stacked levels, bottom = first; 2–5 tiers (permissions, plans, steps) | `title`, `sub`, `tiers` `[{name, desc, ask, color}, …]` |
| `cards` | 2–4 cards (ideas, options, tools) + a CTA pill | `title`, `cta`, `cards` `[{icon, name, sub, desc, chip, color}, …]` |
| `end_card` | YouTube end screen (keep `dur` 20 for a full end screen) | `headline`, `sub`, `slots` (0–2 labels), `subscribe` (bool) |

## Rich templates (full-screen, v2)
All take `kicker`/`title` (with `*accent*`) and fade out on their own. Durations are guides; `validate.py` warns when a clip is too short.

| type | use for | props |
|---|---|---|
| `title_card` | opening title: logo, per-word title, subtitle, chips | `kicker`, `title`, `sub`, `chips` [text] |
| `section_card` | chapter divider with a huge outlined number | `num`, `kicker`, `title`, `sub` |
| `device_showcase` | one screenshot in a floating laptop / browser / phone with numbered callouts beside it | `src`,`w`,`h`, `mockup` laptop\|browser\|phone, `title`, `sub`, `chips` [{label, y (0-1 of image height)}], up to 5 |
| `feature_grid` | 2-6 tiles (icon, name, description), a highlight walks across them | `tiles` [{icon,name,desc,color}] |
| `stat_counter` | 1-4 big numbers that count up | `stats` [{value,prefix,suffix,decimals,label}] |
| `timeline` | 2-6 milestones on a line that draws itself | `items` [{time,label,sub}] |
| `terminal` | typed commands with coloured output (CLI tutorials) | `shell`, `lines` [{cmd,out:[...],pause}], `caption`. Output starting `✓` is green, `✗`/`error` red, `#` grey, `!` amber |
| `compare_slider` | before/after wipe between two screenshots | `a`,`b` {src,w,h}, `labelA`, `labelB` |
| `tip_card` | tip / warning / note callout | `kind` tip\|pro\|warning\|note\|danger, `title`, `body` |
| `checklist` | rows that tick off one by one | `items` [{text,sub}] |

## Caption styles
- `hyper_caption` `style`: `slam` (default), `slide`, `pop`, `blur`, `typewriter`, `karaoke` (all words visible, highlight sweeps), `wave`, `box` (words on chips), `outline`, `gradient`, and (v1.1) `frost`, `pure`, `fade`.
- `ui_walk` (focus layout) `capStyle`: `bar` (default), `dark`, `pill`, `clean`.

## Animation
- `ui_walk` `enter` (how the window arrives): `slide` (default), `rise`, `zoom`, `flip`, `drop`. `motion:"hyper"` still switches the camera to whip-zooms.
- Animated backdrops for every full-screen clip: set once in `brand.bgStyle`, or per clip in `props.bg`. Values: `plain` (default), `aurora`, `grid`, `dots`, `spotlight`, `waves`. Pick one per tutorial for consistency; `plain` or `grid` for dense UI clips.
- Screenshots inside the new templates need `w` and `h` (pixel size) like `ui_walk` steps. Honesty rules apply: a showcase is still a screenshot, not a recording, so label whose UI it is.

## UI-behaviour explainers (own generic visuals, v3)
These draw their own sample UI (never the customer's screenshot), so use them to explain *how a control behaves*. Props have defaults, so `{}` works.
- `input_typing`: input field, caret, typed text, cursor click, submit. Props `title,label,text,button,added`.
- `toggle_switch`: up to 4 switches flipping with cursor clicks. `rows[{label,sub,on}]`.
- `click_demo`: `variant` = `button` (press + ripple + result), `dropdown` (`options`, `pick`) or `checkbox` (`items`, `tickIndex`).
- `logo_reveal`: mark draws in, name animates, UI icons orbit. `name,tagline,icons[]` (icon names from the built-in set).
- `ui_elements`: browser window with typed address, tabs, loading bar, bullets and capsules. `url,tabs,activeTab,heading,bullets,chips`.

## UI flows and effects (v1.1)
Own generic visuals. Props have defaults, so `{}` works. All take `kicker` and `title` unless noted.
- `form_autofill`: fields type in one by one with a focus ring, then a button press. `fields[{label,value,secret}]` (max 4), `button`, `result`.
- `press_action`: button press, ripple, spinner, green check. `button`, `result`.
- `load_meter`: progress bar 0 to 100% with step labels. `steps[]` (max 5), `done`.
- `modal_sheet`: dialog opens over a dimmed screen, cursor picks the primary action. `dialogTitle`, `body`, `primary`, `secondary`.
- `otp_unlock`: 2 to 6 passcode boxes fill and turn green. `code` (digits), `done`.
- `search_filter`: query types while rows filter live, matches highlighted. `query`, `items[]` (max 7).
- `save_confirm`: unsaved dot becomes a Saved check after a click on Save. `doc`, `button`, `saved`, `unsaved`.
- `glass_pulse_chart`: frosted card, curve draws itself, number rolls up. `label`, `prefix`, `value`, `suffix`, `delta`, `points[]` (2 to 12 numbers).
- `neon_marquee`: room dims, a glowing monospace sign types the line. `text` (`*accent*` word), `kicker`.
- `marker_slash`: giant serif word struck through by a red marker line. `word`, `caption`, `kicker`.
- `node_bridge`: two badges linked by an animated dashed line. `left{label,icon}`, `right{label,icon}`, `label`.
- `proof_drop`: a real screenshot in a frame drops in with a bounce. `src`, `w`, `h`, `caption`.
- `kinetic_hit`: one heavy word per beat. `words[]` (max 6, `*accent*`), `beat` (seconds).
Looks: see `themes-and-captions.md`.

## Real screenshots are never covered
`device_showcase` puts numbered callouts in the margin beside the device with a leader line that stops at the device edge (`chips[{label,y}]`, y = 0-1 of image height). `compare_slider` keeps BEFORE/AFTER labels above and the knob below the window. `ui_walk` draws only the highlight outline and the click cursor on the screenshot.

## Template labels
Set `brand.templateLabels: true` to show a small "TEMPLATE name" chip top-left on every scene (used by the lab, off by default).

## Player
A paused clip at 0:00 shows a representative frame, not an empty page. The clip list has a close (X) button, a tap-outside backdrop, swipe-left and Esc on phones; it is closed by default on phones.

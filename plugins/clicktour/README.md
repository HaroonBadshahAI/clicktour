![clicktour icon](https://raw.githubusercontent.com/HaroonBadshahAI/clicktour/main/docs/icon.svg)

# Clicktour

[![GitHub stars](https://img.shields.io/github/stars/HaroonBadshahAI/clicktour?style=flat&logo=github&label=Stars)](https://github.com/HaroonBadshahAI/clicktour/stargazers) [![Latest release](https://img.shields.io/github/v/release/HaroonBadshahAI/clicktour?label=Release)](https://github.com/HaroonBadshahAI/clicktour/releases/latest) [![CI](https://img.shields.io/github/actions/workflow/status/HaroonBadshahAI/clicktour/ci.yml?branch=main&label=CI)](https://github.com/HaroonBadshahAI/clicktour/actions/workflows/ci.yml) [![Licence: MIT](https://img.shields.io/badge/Licence-MIT-blue)](https://github.com/HaroonBadshahAI/clicktour/blob/main/LICENSE)

Turn app screenshots into an animated, click-by-click tutorial. No script and no screen recording needed. Claude studies each screen, works out the steps from what is visible, and builds scenes with zoom, a cursor, numbered highlights and captions.

**You get:** one self-contained HTML player that works offline on desktop and phone, with in-browser 1080p MP4 export. Optional extras: rendered MP4/MOV clips for your video editor, an **English voice-over** (male or female, added offline with `voiceover.py`), and an **Arabic / right-to-left version** (captions and layout converted with `localize.py`).

## Real output

Everything below was rendered by this plugin from three screenshots of a fictional app ("Acme Tasks", included as a sample). Nothing is mocked up.

![Animated walkthrough: clicking New task, naming it, assigning and setting a date](https://raw.githubusercontent.com/HaroonBadshahAI/clicktour/main/docs/demo-walkthrough.gif)

![Animated hook scene](https://raw.githubusercontent.com/HaroonBadshahAI/clicktour/main/docs/demo-hook.gif)

Selected scenes from the same sample tutorial: board tour, click highlight, form fields, settings toggle and recap.

![Contact sheet of five scenes from the sample tutorial](https://raw.githubusercontent.com/HaroonBadshahAI/clicktour/main/docs/demo-scenes.jpg)

## Your app's own logo and colours
The skill finds the logo in the screenshots, crops it with a transparent background and uses it on every title, end card and logo reveal. Its colour becomes the accent; other colours come from the UI. A logo file you provide takes priority. It never invents or redraws a mark.

![Screenshot, cropped logo with colour swatches, and the resulting title card](https://raw.githubusercontent.com/HaroonBadshahAI/clicktour/main/docs/brand-from-screenshot.jpg)

More pictures and the install commands are on the [showcase page](https://github.com/HaroonBadshahAI/clicktour/blob/main/SHOWCASE.md).

## Looks: themes, caption styles and extra clips
Pick a mood with one setting (`"theme"` in the project's `brand`). Six presets, light and dark, including a right-to-left theme for Arabic and Urdu. Rendered by this plugin with its default sample text:

![Six theme presets: lime-studio, neon-vault, archival-print, grid-contrast, signal-emerald and crescent-rtl](https://raw.githubusercontent.com/HaroonBadshahAI/clicktour/main/docs/themes.jpg)

13 caption styles (including `frost`, `pure` and `fade`) and 50 clip types, among them these for UI flows and effects:

![Thirteen new clips: form fill, press, load meter, dialog, passcode, search filter, save, chart, marquee, marker slash, node bridge, proof drop and kinetic word](https://raw.githubusercontent.com/HaroonBadshahAI/clicktour/main/docs/new-clips.jpg)

Details: `skills/clicktour/references/themes-and-captions.md`.

## Install

```
/plugin marketplace add HaroonBadshahAI/clicktour
/plugin install clicktour@clicktour-marketplace
```

Then run `/clicktour:make-tutorial ./screenshots`, or just ask for a tutorial from your screenshots.

To try it from a local copy first: `git clone https://github.com/HaroonBadshahAI/clicktour`, then `claude --plugin-dir ./clicktour/plugins/clicktour`.

## Example prompts
1. "Here are 6 screenshots of our app's signup flow. Make a click-by-click tutorial from these screenshots."
2. "Turn these settings screens into a short how-to, fast and punchy, for Shorts." (uses the `hyper` motion style)
3. `/make-tutorial ./screens "Show a new user how to invite a teammate"`
4. "Make a tutorial from these 2 screenshots and show the final report." (The plugin will not invent the report. It leaves a marked placeholder and tells you which screenshot is still missing.)
5. "Make this tutorial in the neon-vault theme with frosted captions." (applies a theme preset and the `frost` caption style)

## How it works
1. Reads every screenshot and maps its controls (OCR plus visual checks).
2. Orders the screens using evidence: file order, typed values carried over, dialogs opening, differences between shots.
3. Builds a project file, checks that every highlight box sits on the control its label names, and validates the result.
4. Delivers the HTML player. It reports which flow links were evidence-based, which were guesses, and which screenshots are missing.

It is a deterministic renderer, not a generative model: it never creates images or video with AI. Every pixel of UI shown comes from your screenshots.

## What it will not do
- Invent results, numbers, reports or UI that the screenshots do not show.
- Edit existing videos or design new interfaces.
- Upload your screenshots anywhere.

## Voice-over and Arabic
- **English voice-over:** put a line in each clip's `narration` (or ask Claude to write them from the screens), then `python3 scripts/voiceover.py project.json --video tutorial.mp4` (packages and the one-time download are listed above). Voices: `am_michael`, `am_adam`, `bm_george` (male), `af_heart`, `bf_emma` (female). The voice (about 350 MB) downloads once and runs on your machine. Listen once for names and numbers.
- **Arabic captions and layout:** `localize.py extract` lists every on-screen line, Claude translates them, `localize.py apply` writes the project with the right-to-left `crescent-rtl` theme. Your logo and colours stay. There is no Arabic voice-over.

Run `scripts/...` commands from the `skills/clicktour` folder.

## Requirements
You install these yourself; the plugin never installs anything.

**On Windows:** install `tesseract` with `winget install --id tesseract-ocr.tesseract` (then add its folder to `PATH` if it is not found), type `python` instead of `python3`, and `python -m playwright install chromium` if `playwright` is not found.

| Needed for | Packages |
|---|---|
| Everything | Python 3 and Pillow: `pip install pillow` |
| Better screen reading (optional) | `pip install numpy opencv-python`, and the `tesseract` program |
| Rendered MP4/MOV clips and stills (optional) | `pip install playwright`, then `playwright install chromium`, and the `ffmpeg` program |
| Voice-over (optional) | `pip install kokoro-onnx soundfile`, and `ffmpeg` |

- Check your setup: `python3 skills/clicktour/scripts/check_env.py`
- MP4 export inside the player needs desktop Chrome or Edge (or Chrome on Android). Other browsers can still play, scrub and edit.

## Without a shell
On a phone chat app or any agent that cannot run code, download the generic player `clicktour-viewer.html` from the [latest release](https://github.com/HaroonBadshahAI/clicktour/releases/latest), paste the project JSON into it and add your screenshots there.

## What the plugin runs, reads and sends
- Runs local Python scripts on the images you provide. They start `ffmpeg`, `tesseract` and Chromium (through Playwright) on your machine when those features are used.
- Reads only the screenshots and project files you point it at, plus its own bundled fonts and templates.
- Writes the files it creates where you ask, and temporary files in your system temp folder.
- **One download:** the first voice-over run fetches two voice files (about 350 MB) from `https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/` into `~/.cache/clicktour/voices`. They are model data, checked against fixed SHA-256 hashes. Nothing of yours is uploaded.
- No other network use: the generated player is fully offline (fonts, video encoder and screenshots are embedded).
- No hooks, no MCP servers, no background processes, no telemetry.

See [PRIVACY.md](https://github.com/HaroonBadshahAI/clicktour/blob/main/PRIVACY.md) for details.

## Troubleshooting
| Problem | Fix |
|---|---|
| A highlight box is on the wrong control | Run the focus check from the skill, fix the reported box, re-run until no FAIL remains. |
| OCR misses text on coloured buttons | Install OpenCV, or add the control by hand from the grid sheet. |
| MP4 export button says unsupported | Open the player in desktop Chrome or Edge. |
| Export runs out of memory | Export per part instead of the whole project, or lower the quality setting. |
| Missing tools | Run `check_env.py` and install what it lists. |

More in the skill's troubleshooting reference. Open an issue for anything else: https://github.com/HaroonBadshahAI/clicktour/issues

## Support and security
Support: GitHub Issues. Security reports: see [SECURITY.md](https://github.com/HaroonBadshahAI/clicktour/blob/main/SECURITY.md). Maintenance and policy notes: see [COMPLIANCE.md](https://github.com/HaroonBadshahAI/clicktour/blob/main/COMPLIANCE.md).

## Development
`python3 -m unittest discover -s tests` checks the manifests, skill structure, sample project, the directory rules and the rendering (the rendering tests need Playwright). CI runs the same on every push. Behaviour cases are in `evals/evals.json`.

## Support the project
Clicktour is free and open source. If it saves you time, please [star the repository](https://github.com/HaroonBadshahAI/clicktour). Stars help other people find the project and show which work is worth continuing.

You can also help by [reporting a bug or suggesting a feature](https://github.com/HaroonBadshahAI/clicktour/issues), sharing a tutorial you made with it, or [contributing](https://github.com/HaroonBadshahAI/clicktour/blob/main/CONTRIBUTING.md).

## Licence
MIT. Bundled fonts and the MP4 muxer are listed in THIRD-PARTY.md inside the skill folder, with their licence texts in its `licenses` folder. The sample app and its screenshots are fictional and made for this plugin.

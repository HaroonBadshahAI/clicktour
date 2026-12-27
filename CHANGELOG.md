# Changelog
## Unreleased
- Fixed: with Tesseract installed, non-Latin text could crash the screen reading on Windows.
- Fixed: the opening lines were cut off and not mirrored in the Arabic version.
- Fixed: scripts crashed on Windows when a folder name or message had non-Latin text.
- Fixed: `*.png` arguments failed in PowerShell and cmd.
- Fixed: in right-to-left walkthroughs the source tag overlapped the step number.
- Added: code of conduct, pull request template, and a test of the Tesseract text check (runs only where Tesseract is installed).
- Changed: COMPLIANCE.md records that the text-to-speech voice-over conflicts with directory policy 4B.
- Fixed: the Arabic version left recap items, feature tile names and timeline times in English while `localize.py check` passed.
- Fixed: in right-to-left walkthroughs the section label and title ran together.
- Fixed: `render.py --zip` on a folder with no clips did nothing without saying so.
- Docs: Tesseract install command for Windows; voice-over components listed in THIRD-PARTY.md.
- Changed: without Tesseract, `ui_map.py` and `check_focus.py` print a note and carry on instead of stopping with an error.
- Added: `check_focus.py --view` draws the check images without `tesseract` (a script message pointed to it, but it did not exist).
- Fixed: the text check wrote to `/tmp`, which may not exist on Windows.
- Docs: Windows forms of the `python3` and `playwright install` commands, and where to run the voice-over scripts from.
- Repository: the plugin now lives in `plugins/clicktour/` with its own README and LICENSE; the marketplace at the repository root points to it. Install commands are unchanged. Docs, tests and demo images stay at the root, outside the plugin.
- Changed: the player's page helpers are named `qs` and `qsa`; publishing notes describe steps in words.
## 1.3.1
- Fixed: the `make-tutorial` command's `argument-hint` is quoted, so its frontmatter loads and `claude plugin validate` passes.
- Added: licence texts for the bundled fonts and mp4-muxer in `skills/clicktour/licenses/`; generated pages carry the notices.
- Changed: the generic `viewer.html` (over 256 KiB) is no longer in the plugin. It is built with `build_viewer.py` and attached to each GitHub release.
- Fixed: font ligatures changed how code and commands looked; a differently shaped earlier screenshot (and the cursor) showed through the next one; a two-line warning title overlapped its text; number badges were cut off at window edges; dark themes drew captions with a white halo and letterboxed screenshots in light grey.
- Added: directory listing fields in `plugin.json` (display name, icon, documentation, support and privacy links).
- Security: voice model files are verified against fixed SHA-256 hashes.
- Changed: the skill and scripts no longer print install commands or ask Claude to install anything; the README lists the requirements and discloses the one download.
## 1.3.0
- New `scripts/voiceover.py`: adds an English voice-over (Kokoro, male or female, offline after a one-time download) to the finished video. Lines come from `narration` fields, a `lines.json` or the suggested notes; `--check` and `--fit` make the lines fit their scenes.
- New `scripts/localize.py` (`extract`, `apply`, `check`): converts a tutorial to Arabic or another right-to-left language. It lists every on-screen line for translation, writes them back, switches to the `crescent-rtl` theme and keeps the logo and colours taken from the screenshots.
- SKILL workflow steps 9 and 10 cover both. There is no Arabic voice-over by design.
- `build_viewer.py --out FILE` (leaves the bundled `assets/viewer.html` alone) and `--help`; `test_clips.py --help` prints its usage; the test suite closes every file it opens.
- Docs: the showcase now says 13 caption styles (the validator accepts 13; frost, pure and fade are the three added in 1.1).
## 1.2.0
- The animated graphics now use the app's real logo from the screenshots instead of a letter: new `scripts/logo.py` (`find`, `crop`, `use`) saves a transparent `img/logo.png` and sets `brand.logo`. Title card, end card, logo reveal, toast, sync and reveal clips show it.
- The logo's own colour is the first choice for `brand.accent`; `palette.py` keeps it and takes the gradient partner and background from the UI.
- `validate.py` checks the logo file and warns when a project has no logo.
- New plugin icon (`.claude-plugin/icon.png`, source `docs/icon.svg`), showcase page (`docs/index.html`, `SHOWCASE.md`) and social preview image.
## 1.1.0
- Six look presets (`brand.theme`): lime-studio, neon-vault, archival-print, grid-contrast, signal-emerald, crescent-rtl (Arabic/Urdu, right to left). Fonts are embedded per theme.
- Three new `hyper_caption` styles: frost, pure, fade.
- Thirteen new clips: form_autofill, press_action, load_meter, modal_sheet, otp_unlock, search_filter, save_confirm, glass_pulse_chart, neon_marquee, marker_slash, node_bridge, proof_drop, kinetic_hit (50 clip types in total).
- `validate.py` checks `brand.theme`; `build_preview.py --all-fonts`; new reference `themes-and-captions.md`.
## 1.0.0
- Real output demos in README, privacy policy, support and compliance docs, plugin icon.
- First marketplace release: screenshot analysis, 37 clip types, review player, in-browser MP4 export, focus-box checker, validator, voice-over notes, environment checker.

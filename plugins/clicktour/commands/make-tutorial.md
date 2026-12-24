---
description: Build an animated click-by-click tutorial from screenshots
argument-hint: '[folder-or-zip-of-screenshots] [optional goal, "arabic", "voiceover"]'
---

Use the `clicktour` skill to turn the screenshots at "$ARGUMENTS" (or those attached to this conversation) into an animated tutorial.

Follow the skill workflow in full: inventory the images, map each screen, take the app's real logo and colours from the screenshots (`logo.py`, then `palette.py`), order the flow with evidence, run the focus-box checks and the validator, then deliver the single-file HTML player. Report which flow links were evidence-based, which were guesses and which screenshots are still missing.

If the user asks for an Arabic or right-to-left version, follow step 10 of the skill (`localize.py`: captions and layout only, no Arabic voice). If they ask for narration, follow step 9 (`voiceover.py`, English voice).

---
name: "clicktour"
version: "1.3.1"
description: "This skill should be used when the user provides app or software screenshots and asks to \"make a tutorial from these screenshots\", \"turn these screens into a how-to\", \"create a click-by-click walkthrough\" or \"animate this UI flow\". Reads each screen, works out the steps from visible evidence, and writes one offline HTML page that plays them with zoom, cursor, numbered highlights and captions. Not for editing videos or designing new UI."
---

# Clicktour: screenshots to animated tutorial

The result is one HTML page that plays the steps over the user's own screenshots. It needs no packages and no network.

## Honesty rules
- Never invent results, numbers, reports or UI that the screenshots do not show. Never draw over a screenshot with made-up text.
- A label states what the shot shows ("Weekly report is off"), never an outcome it does not show ("Turned it off").
- If a step needs a screen that was not provided, say which shot is missing instead of filling the gap.
- Use only the logo and colours visible in the screenshots, or a logo file the user supplies.

## Workflow
1. **Inventory.** Look at every screenshot. Filenames and numbering often give the order. Ask at most one question, and only if the goal of the tutorial is not obvious.
2. **Understand the screens.** Read `references/screen-analysis.md`: map each screen, order the flow with evidence, pick one target control per step.
3. **Measure.** Record each image's pixel size and, per step, the target's box `{x, y, w, h}` in those pixels, padded 4-8 px.
4. **Write the page.** Follow `references/player.md`: copy its page, fill in the steps, and save it next to the screenshots. Take the accent colour from the app's primary button or logo.
5. **Check.** If a browser is available, open the page and step through it: every ring must sit on the control its label names. Otherwise re-read each box against its image.
6. **Hand over.** Say which flow links were evidence-based, which were guesses and which shots are still missing. The page loads the screenshots by relative path, so keep them together when sharing it.

## Other languages
Translate the labels on request and set `dir` to `rtl` for Arabic or Urdu. Keep product names, commands and file names as they are.

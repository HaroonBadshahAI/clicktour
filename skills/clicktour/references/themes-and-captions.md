# Themes, caption styles and extra clips (v1.1)

## Themes (`brand.theme`)
A theme is a look preset: colours, background style, text colours and fonts. Set `"theme": "<id>"` in `project.json` `brand`. A theme overrides the screenshot palette; add `"keepBrandColors": true` to keep `accent`, `accent2` and `bg` from `palette.py` and take only fonts, text colours and the backdrop from the theme.

| id | Look | Best for | Fonts |
|---|---|---|---|
| `lime-studio` | light grid, lime accent, italic serif headlines | creator tutorials, agency demos | Playfair Display italic + Inter |
| `neon-vault` | dark, cyan and violet glow, aurora backdrop | AI tools, SaaS launches | Space Grotesk + Inter |
| `archival-print` | warm paper, burnt orange | essays, finance, calm explainers | Fraunces + DM Sans |
| `grid-contrast` | white, hairline grid, cobalt and red | rankings, comparisons, Shorts | Inter Black + Plus Jakarta Sans |
| `signal-emerald` | dark forest, emerald dots | analytics, growth, revenue | Playfair Display italic + Inter |
| `crescent-rtl` | cream paper, teal, right to left | Arabic and Urdu text | Noto Naskh Arabic + Noto Sans Arabic |

Rules
- Pick one theme per tutorial. Mixing themes between clips is not supported.
- Dark themes (`neon-vault`, `signal-emerald`) turn white cards into the theme card colour and dark text into light text. Screenshots are never recoloured.
- Fonts are embedded only for the theme in use, so previews stay small. The bundled generic player (`clicktour-viewer.html`) embeds only Inter and JetBrains Mono; a themed project built with `build_preview.py` carries its theme fonts.
- `crescent-rtl` switches text direction to right to left and uses Arabic-script fonts. Write the on-screen text in Arabic or Urdu; layout boxes stay where they are, so check the result visually. Urdu uses the Naskh face (Nastaliq is not bundled because of its size).
- Run `validate.py`: an unknown theme id is an error.

## Caption styles (`hyper_caption` `style`)
New in 1.1, next to `slam`, `slide`, `pop`, `blur`, `typewriter`, `karaoke`, `wave`, `box`, `outline`, `gradient`:
- `frost`: dark frosted capsule, every word visible, the word being spoken lights up in the accent colour. Creator tutorials, reels.
- `pure`: crisp white words with a soft shadow, no box. Cinematic or editorial, over footage.
- `fade`: muted words light up one by one as they are spoken. Calm explainers.
Use `*word*` for an accent word. Two to six words per caption.

## Extra clips (full-screen, own generic UI, props have defaults)
UI flows: `form_autofill`, `press_action`, `load_meter`, `modal_sheet`, `otp_unlock`, `search_filter`, `save_confirm`.
Effects: `glass_pulse_chart`, `neon_marquee`, `marker_slash`, `node_bridge`, `proof_drop`, `kinetic_hit`.
Full props are in `clip-types.md`. All of these draw their own sample UI and never cover a customer's screenshot; `proof_drop` frames a real screenshot without drawing on it.

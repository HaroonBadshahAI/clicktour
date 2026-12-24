# Reading screenshots correctly (screen map → flow → targets → check)

Wrong tutorials come from three mistakes: describing a control the shot does not show, putting the highlight on the wrong
control, and ordering screens by guess. This method makes each of those checkable. Do it BEFORE writing the page,
keep the result in a short table per screen plus a flow table, and never skip the check at the end.

## 1. Screen map: what is on each screen

Look at every screenshot at full size. Then, for every screen, fill in a short table in your notes:

| field | what to write |
|---|---|
| `screen` | name from what is visible: title, breadcrumb, selected tab or sidebar item ("Settings", "New task dialog") |
| `kind` | `button` `input` `toggle` `checkbox` `radio` `dropdown` `tab` `menu` `link` `icon` `text` |
| `state` | `on/off`, `selected`, `filled` (with the value), `empty`, `disabled`, `error`, `loading` |
| `primary` | the ONE action this screen is for (usually the filled primary button, or the empty required field) |
| `modal` | true when a dialog/overlay sits over the page (the page behind is not clickable) |

Rules:
- Only list what you can read or see. If an icon has no label or tooltip in the shot, call it "the gear icon at the top right", never invent its name.
- Copy text exactly as shown (capitals, punctuation). The label on screen is the name of the control.
- State comes from pixels, not from words: a switch is ON when it is filled with the accent colour and the knob is on the right
  (check the app's own convention against another switch on the same screen); a checkbox is ticked only if a tick is drawn.
- Several similar controls (three "Edit" buttons, a row of toggles): name each by its row or section ("Edit, Billing section").

## 2. Flow: what connects one screen to the next

Order screens with evidence, strongest first:
1. A guide or shot-order file, or numbering in the filenames (`01-`, `step2`). Say so if you rely on it.
2. State carried over: a value typed in shot N is shown in shot N+1; a dialog open in N is closed (or a new item appears) in N+1; the same page
   with one control changed.
3. Navigation: the selected tab/sidebar item or page title of N+1 is a control that is visible in N.
4. Only then guess, and mark the guess.

Compare every consecutive pair and write one line per pair:

`board → newtask | same page + new dialog | trigger: "+ New task" (board.e02) | evidence: dialog is the only big new region | confidence: high`

- `identical` → same state: no action between them. Merge them into one step or do not use both.
- `same screen, partial change` → the changed regions are the result of the action; the control the user used is usually the first/smallest region
  (or the control that is no longer in its old state). One changed field = a typing step. A switch = a toggle step.
- `new screen` → navigation. The trigger must be a visible control on the earlier screen; if you cannot find one, say so, do not make one up.
- If the order is ambiguous, or a screen seems to be missing (a result page, a first-run state), do not fill the gap with text. Ask ONE batched
  question listing the pairs you are unsure of, or leave a placeholder note and say which shot is still needed.

Group the pairs into scenes: one task, 3-5 steps (open → set up → do → result).

## 3. Targets: which element each step highlights

Pick the element by this order:
1. The control the flow table says is the trigger (the link between this shot and the next).
2. On a shot with no next shot (the last screen of a scene): the result that appeared, or the primary action.
3. Forms: one step per field, in reading order (top to bottom, left to right), required fields first, then the submit button.
   A step per field only if the field matters; otherwise one `region` step over the group ("Owner and due date").
4. Toggles, checkboxes, radios: highlight the switch itself, not the whole row, unless the row is the point. State what the shot shows
   ("Weekly report is off"), not an outcome it does not show ("Turned off"). A before/after needs both shots.
5. Many buttons: highlight the one that moves the task forward (primary, filled). Mention others only in a sub-line, never as extra steps.
   Never highlight Cancel/Close unless the scene is about backing out.
6. Menus and dropdowns: the trigger in one shot, the option in the next. If only the open menu is shown, highlight the option and say "choose".
7. One action per step. "Open Settings and turn on alerts" is two steps.

Then write the step in the format given in `player.md`.

## 4. Check before you deliver

1. Every ring sits on the control its label names.
2. Every label is backed by what is visible: it claims no result, state or number the screenshot does not show.

## Typical traps

| trap | what to do |
|---|---|
| Box is a few pixels off and cuts the button | re-measure it on the full-size image, pad 4-8 px |
| Label says "turn off X" but X is already off in the shot | say "X is off" and what to do next in the sub-line |
| Two screens are the same state | merge them; do not invent a click |
| Screens are from different themes, sizes or app versions | say so in the step text and the hand-over; do not mix them as one flow silently |
| Modal open | the page behind is not a target |
| Placeholder text in an empty field | an `empty` input; the placeholder is not typed text |
| A tooltip, hover state or cursor drawn in the shot | it shows what the user pointed at: good evidence for the trigger |
| Truncated text ("Send launch annou…") | use the visible text for `target`, or the first words |

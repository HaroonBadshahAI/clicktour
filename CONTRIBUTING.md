# Contributing
Issues and pull requests are welcome.
- Run `python3 -m unittest discover -s tests` before every pull request.
- Run the next two commands from `plugins/clicktour/skills/clicktour`.
- After editing `assets/template.html` or `assets/export-addon.html`, run `python3 scripts/build_viewer.py`, then `python3 scripts/test_clips.py clicktour-viewer.html --defaults`. Attach that file to the release.
- Validate the sample: `python3 scripts/validate.py examples/acme-tasks/project.json` (run from the skill folder).
- Examples must use fictional apps and screenshots you have the right to share.
- Do not add network calls that send user screenshots anywhere.

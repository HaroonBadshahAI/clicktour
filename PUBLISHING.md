# Publishing checklist
1. Create the public repo github.com/HaroonBadshahAI/clicktour and push this folder as the repo root.
2. `claude plugin validate .` must print "Validation passed".
3. Test a clean install: `/plugin marketplace add HaroonBadshahAI/clicktour`, then `/plugin install clicktour@clicktour-marketplace`.
4. Run the sample end to end: validate, stills, preview page, one MP4 export in desktop Chrome.
5. Optional: `claude plugin eval` and the cases in evals/evals.json.
6. To list in Anthropic's directory: open https://claude.ai/directory/manage, choose Submit new, Plugin bundle, enter the repo, press Validate, fix every Blocks finding, then submit. The icon is taken from the first save or submission, so settle it first.
7. With each release, run `python3 skills/clicktour/scripts/build_viewer.py` and attach `clicktour-viewer.html` to the GitHub release (the skill links to the latest one).
8. Bump the version in plugin.json and marketplace.json together on every release and add a CHANGELOG entry. Tell Anthropic about material changes to functionality, descriptions, data practices or endpoints.

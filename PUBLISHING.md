# Publishing checklist
1. `claude plugin validate .` must print "Validation passed".
2. Test a clean install using the commands in the README. Keep `plugins/clicktour/README.md` in step with `README.md`: it is the directory listing's description.
3. Run the sample end to end: validate, stills, preview page, one MP4 export in desktop Chrome.
4. Optional: `claude plugin eval` and the cases in evals/evals.json.
5. To list in Anthropic's directory: open https://claude.ai/directory/manage, choose Submit new, Plugin bundle, enter the repo and `plugins/clicktour-lite` (the instructions-only edition; `plugins/clicktour` holds programs, which need a Verified organization) as the plugin path, press Validate, fix every Blocks finding, then submit. The icon is taken from the first save or submission, so settle it first.
6. With each release, build the generic viewer with build_viewer.py and attach clicktour-viewer.html to the GitHub release (the skill links to the latest one).
7. Bump the version in both plugin.json files, both SKILL.md files and marketplace.json together on every release and add a CHANGELOG entry. Tell Anthropic about material changes to functionality, descriptions, data practices or endpoints.

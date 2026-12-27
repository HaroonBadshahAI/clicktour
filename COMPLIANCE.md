# Directory policy and submission compliance
Maps this plugin to Anthropic's Software Directory Policy and the plugin pre-submission checklist.

| Requirement | Status |
|---|---|
| README of 40+ words and a LICENSE | README.md, MIT LICENSE |
| Manifest: name, description, author, version, license, icon | `plugins/clicktour/.claude-plugin/plugin.json`, icon in the same folder |
| Valid layout, no symlinks, no system files, folder under size limits | Checked with `claude plugin validate` |
| Only text, fonts and PNG/JPEG/GIF/WebP files | Yes |
| No package launchers, hooks, MCP servers or credentials | None used |
| Privacy policy for data handling (3A) | PRIVACY.md |
| Collect only needed data, no memory or history access (1E, 1G) | Collects nothing |
| Descriptions match behaviour, narrow and unambiguous (2A, 2B) | Skill description lists triggers and non-triggers |
| Accurate docs, purpose, troubleshooting (3C) | README, skill references |
| Three or more working example prompts (3E) | README "Example prompts" |
| Sample data for testing (3D) | Acme Tasks sample in the skill's examples folder |
| Contact and support channel (3B) | GitHub Issues, SECURITY.md |
| No AI-generated image, video or audio (4B) | **Open issue.** Images and video are rendered deterministically from the user's screenshots, but the optional voice-over uses a text-to-speech model (Kokoro). Policy 4B lists text-to-speech as not allowed without Anthropic's written permission. |
| No ads, no adult content, no financial actions (4A, 4C, 4D) | None |
| IP: no third-party material (1F) | Fictional sample app, OFL fonts and MIT muxer credited, texts in `licenses/` |
| Proportionate token use (5B) | Detail lives in reference files loaded on demand |
| Notify Anthropic of material changes (3H) | See PUBLISHING.md |

## Known review notes
- No text file is over 256 KiB (`tests/test_release.py`). The generic player is a release download, not a plugin file.
- The name is made of generic words, which the directory may hold for a look-alike check. A more distinctive name can be set in the manifest before submitting.

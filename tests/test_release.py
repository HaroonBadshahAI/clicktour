"""Publishing requirements and rendering regressions."""
import base64
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, 'plugins', 'clicktour')
SKILL = os.path.join(PLUGIN, 'skills', 'clicktour')
sys.path.insert(0, os.path.join(SKILL, 'scripts'))


def read(*p):
    with open(os.path.join(ROOT, *p), encoding='utf-8') as f:
        return f.read()


class Publishing(unittest.TestCase):
    def test_command_argument_hint_is_quoted(self):
        hint = next(l for l in read('plugins', 'clicktour', 'commands', 'make-tutorial.md').splitlines() if l.startswith('argument-hint:'))
        self.assertIn(hint.split(':', 1)[1].strip()[0], '\'"')

    def test_every_bundled_font_has_its_licence(self):
        fonts = os.listdir(os.path.join(SKILL, 'assets', 'fonts'))
        families = {re.sub(r'-(latin|arabic)-\d+-\w+\.woff2$', '', f) for f in fonts if f.endswith('.woff2')}
        for fam in sorted(families):
            text = read('plugins', 'clicktour', 'skills', 'clicktour', 'licenses', f'{fam}-OFL.txt')
            self.assertIn('Copyright', text, fam)
            self.assertIn('SIL OPEN FONT LICENSE', text, fam)

    def test_muxer_carries_its_notice(self):
        self.assertIn('Copyright (c)', read('plugins', 'clicktour', 'skills', 'clicktour', 'licenses', 'mp4-muxer-MIT.txt'))
        head = read('plugins', 'clicktour', 'skills', 'clicktour', 'assets', 'mp4-muxer.js')[:1500]
        self.assertIn('Copyright (c)', head)
        self.assertIn('Permission is hereby granted', head)

    def test_no_text_file_over_256_kib(self):
        files = subprocess.check_output(['git', 'ls-files', '-co', '--exclude-standard'], cwd=ROOT, text=True).split('\n')
        media = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.woff2')
        big = [f for f in files if f and not f.lower().endswith(media) and os.path.isfile(os.path.join(ROOT, f))
               and os.path.getsize(os.path.join(ROOT, f)) > 256 * 1024]
        self.assertEqual(big, [])

    def test_versions_match(self):
        a = json.loads(read('plugins', 'clicktour', '.claude-plugin', 'plugin.json'))['version']
        b = json.loads(read('.claude-plugin', 'marketplace.json'))['plugins'][0]['version']
        self.assertEqual(a, b)
        self.assertIn('## ' + a, read('CHANGELOG.md'))


class Directory(unittest.TestCase):
    """Rules from Anthropic's plugin pre-submission checklist that the local validator does not check."""

    def test_skill_and_scripts_never_tell_claude_to_install_packages(self):
        import glob
        found = []
        for f in glob.glob(os.path.join(PLUGIN, 'skills', '**', '*'), recursive=True) + glob.glob(os.path.join(PLUGIN, 'commands', '*.md')):
            if f.endswith(('.md', '.py')):
                with open(f, encoding='utf-8') as h:
                    text = h.read()
                found += [f'{os.path.relpath(f, ROOT)}: {w}' for w in ('pip install', 'playwright install', 'npm install') if w in text]
        self.assertEqual(found, [])

    def test_readme_discloses_the_download_and_uses_markdown_images(self):
        readme = read('README.md')
        self.assertNotIn('<img', readme)
        self.assertNotIn('<img', read('SHOWCASE.md'))
        self.assertIn('kokoro-onnx/releases', readme)
        self.assertNotIn('Network: none by the plugin itself', readme)

    def test_listing_fields(self):
        m = json.loads(read('plugins', 'clicktour', '.claude-plugin', 'plugin.json'))
        self.assertTrue(os.path.isfile(os.path.join(PLUGIN, m['icon'])))
        for k in ('documentationUrl', 'supportUrl', 'privacyPolicyUrl'):
            self.assertTrue(m[k].startswith('https://'), k)

    def test_downloads_are_checksum_verified(self):
        import hashlib
        import tempfile
        import voiceover
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp, 'src.bin')
            src.write_bytes(b'model')
            good = hashlib.sha256(b'model').hexdigest()
            self.assertEqual(voiceover.fetch(src.as_uri(), pathlib.Path(tmp, 'ok.bin'), good).read_bytes(), b'model')
            bad = pathlib.Path(tmp, 'bad.bin')
            with self.assertRaises(SystemExit):
                voiceover.fetch(src.as_uri(), bad, '0' * 64)
            self.assertFalse(bad.exists())
            tampered = pathlib.Path(tmp, 'cached.bin')
            tampered.write_bytes(b'something else')
            with self.assertRaises(SystemExit):
                voiceover.fetch(src.as_uri(), tampered, good)


class LiteEdition(unittest.TestCase):
    """The directory edition may hold only text and images while the organization is not Verified."""

    def test_only_allowed_files_and_same_version(self):
        lite = pathlib.Path(ROOT, 'plugins', 'clicktour-lite')
        total = 0
        for f in (p for p in lite.rglob('*') if p.is_file()):
            if f.suffix == '.png':
                continue
            self.assertTrue(f.suffix in ('.md', '.json') or f.name == 'LICENSE', f)
            total += len(f.read_text(encoding='utf-8').encode())
        self.assertLess(total, 500 * 1024)
        v = json.loads(read('plugins', 'clicktour', '.claude-plugin', 'plugin.json'))['version']
        self.assertEqual(json.loads(read('plugins', 'clicktour-lite', '.claude-plugin', 'plugin.json'))['version'], v)
        self.assertIn('version: "%s"' % v, read('plugins', 'clicktour-lite', 'skills', 'clicktour', 'SKILL.md'))


def png(w, h):
    from PIL import Image
    b = io.BytesIO()
    Image.new('RGB', (w, h), '#444').save(b, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


class Rendering(unittest.TestCase):
    """Loads the real template in Chromium. Skipped when Playwright is not installed."""

    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest('playwright not installed')
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def show(self, clip, t, theme='neon-vault'):
        from _common import font_css
        clip = json.loads(json.dumps(clip))
        for s in clip['props'].get('steps', []):
            s['src'] = png(s['w'], s['h'])
        project = {'brand': {'theme': theme}, 'clips': [clip]}
        page = self.browser.new_page(viewport={'width': 1920, 'height': 1080})
        self.addCleanup(page.close)
        page.route('**/fonts.g*/**', lambda r: r.abort())
        page.add_init_script('window.__PROJECT=' + json.dumps(project) + ';')
        page.goto(pathlib.Path(SKILL, 'assets', 'template.html').as_uri())
        page.add_style_tag(content=font_css(theme))
        page.evaluate('document.fonts.ready.then(()=>1)')
        page.evaluate('id=>__setup(id)', clip['id'])
        page.wait_for_function('[...document.images].every(i=>i.complete)')
        page.evaluate('t=>__frame(t)', t)
        return page

    def walk(self, *steps):
        return {'id': 'w', 'type': 'ui_walk', 'dur': 12, 'props': {
            'layout': 'focus', 'view': [1600, 800], 'kicker': 'K', 'title': 'T',
            'steps': [dict({'label': 'Step', 'src': '', 'zoom': 1}, **s) for s in steps]}}

    def test_no_ligatures_in_code(self):
        clip = {'id': 't', 'type': 'terminal', 'dur': 8, 'props': {'lines': [{'cmd': 'a => b === c'}]}}
        page = self.show(clip, 6)
        bad = page.evaluate("[...document.querySelectorAll('#stage *')].filter(e=>getComputedStyle(e).fontVariantLigatures!=='none').length")
        self.assertEqual(bad, 0)

    def test_earlier_screenshot_is_hidden_behind_a_different_shape(self):
        page = self.show(self.walk({'w': 1600, 'h': 800}, {'w': 1600, 'h': 400}), 9)
        opacity = page.evaluate("[...document.querySelectorAll('.win img')].map(i=>+i.style.opacity)")
        self.assertLess(opacity[0], 0.05)
        self.assertGreater(opacity[1], 0.95)

    def test_long_warning_title_does_not_overlap_body(self):
        clip = {'id': 'tc', 'type': 'tip_card', 'dur': 7, 'props': {
            'kind': 'warning', 'title': 'If your CPU is old, check this first.',
            'body': 'There is no build for these processors. The install script and the npm package stop with an error on them.'}}
        page = self.show(clip, 5)
        r = page.evaluate("""(()=>{const all=[...document.querySelectorAll('#stage>.ab')];
          const box=x=>all.find(e=>e.textContent.startsWith(x)).getBoundingClientRect();
          const card=all.find(e=>e.style.borderRadius==='36px').getBoundingClientRect();
          return {title:box('If your').bottom,body:box('There is').top,bodyEnd:box('There is').bottom,card:card.bottom}})()""")
        self.assertLessEqual(r['title'], r['body'])
        self.assertLessEqual(r['bodyEnd'], r['card'])

    def test_number_badge_stays_inside_the_window(self):
        page = self.show(self.walk({'w': 1600, 'h': 800, 'focus': {'x': 0, 'y': 0, 'w': 500, 'h': 100}}), 8)
        r = page.evaluate("""(()=>{const win=document.querySelector('.win').getBoundingClientRect();
          const b=[...document.querySelectorAll('.win .ab .ab')].find(e=>e.textContent==='1'&&e.style.borderRadius==='50%').getBoundingClientRect();
          return [b.left-win.left,b.top-win.top-46]})()""")
        self.assertGreaterEqual(r[0], 0)
        self.assertGreaterEqual(r[1], 0)

    def test_dark_theme_captions_have_no_white_halo(self):
        clip = {'id': 'h', 'type': 'hyper_caption', 'dur': 4, 'props': {'text': 'Click *here*', 'style': 'slam'}}
        page = self.show(clip, 2)
        shadows = page.evaluate("[...document.querySelectorAll('#stage span')].map(e=>getComputedStyle(e).textShadow)")
        self.assertTrue(shadows)
        self.assertNotIn('rgb(255, 255, 255)', ' '.join(shadows))

    def test_dark_theme_letterbox_is_dark(self):
        page = self.show(self.walk({'w': 1600, 'h': 400}), 6)
        colour = page.evaluate("getComputedStyle(document.querySelector('.win img').parentElement.parentElement).backgroundColor")
        self.assertNotEqual(colour, 'rgb(237, 237, 237)')


if __name__ == '__main__':
    unittest.main()

"""Structure and sample checks for the plugin. Run: python3 -m unittest discover -s tests"""
import json, os, re, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PLUGIN = os.path.join(ROOT, 'plugins', 'clicktour')
SKILL = os.path.join(PLUGIN, 'skills', 'clicktour')


def rd(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def jl(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def load(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f:
        return f.read()


class Manifest(unittest.TestCase):
    def test_versions_match(self):
        p = json.loads(load('plugins/clicktour/.claude-plugin/plugin.json'))
        m = json.loads(load('.claude-plugin/marketplace.json'))
        self.assertEqual(p['name'], 'clicktour')
        self.assertEqual(p['version'], m['plugins'][0]['version'])
        self.assertRegex(p['version'], r'^\d+\.\d+\.\d+$')
        self.assertEqual(p['name'], m['plugins'][0]['name'])
        skill = load('plugins/clicktour/skills/clicktour/SKILL.md')
        self.assertIn('version: "%s"' % p['version'], skill.split('---')[1])

    def test_changelog_has_version(self):
        v = json.loads(load('plugins/clicktour/.claude-plugin/plugin.json'))['version']
        self.assertIn('## ' + v, load('CHANGELOG.md'))

    def test_required_files(self):
        for f in ('LICENSE', 'README.md', 'CHANGELOG.md', 'SECURITY.md', 'CONTRIBUTING.md', 'PRIVACY.md', 'COMPLIANCE.md', 'SUPPORT.md', 'plugins/clicktour/.claude-plugin/icon.png', 'plugins/clicktour/README.md', 'plugins/clicktour/LICENSE', 'docs/demo-walkthrough.gif'):
            self.assertTrue(os.path.exists(os.path.join(ROOT, f)), f)


class Readme(unittest.TestCase):
    def test_demo_and_prompts(self):
        r = load('README.md')
        self.assertGreater(len(r.split()), 40)
        self.assertGreaterEqual(r.count('![') , 3)
        for m in re.findall(r'!\[[^\]]*\]\(([^)]+)\)', r):
            if not m.startswith('https://'):  # status badges are web images
                self.assertTrue(os.path.exists(os.path.join(ROOT, m)), m)
        self.assertIn('Example prompts', r)

    def test_plugin_readme_matches_repo_readme(self):
        heads = lambda t: [l for l in t.splitlines() if l.startswith('## ')]
        self.assertEqual(heads(load('README.md')), heads(load('plugins/clicktour/README.md')))

    def test_binary_files_allowed_types(self):
        ok = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.woff2')
        for dp, _, files in os.walk(ROOT):
            if '.git' in dp.split(os.sep) or '__pycache__' in dp: continue
            for fn in files:
                p = os.path.join(dp, fn)
                try:
                    rd(p)
                except UnicodeDecodeError:
                    self.assertTrue(fn.lower().endswith(ok), p)


class Skill(unittest.TestCase):
    def setUp(self):
        self.text = rd(os.path.join(SKILL, 'SKILL.md'))

    def test_frontmatter(self):
        fm = self.text.split('---')[1]
        self.assertRegex(fm, r'name: "clicktour"')
        d = re.search(r'description: "(.*)"', fm).group(1)
        self.assertLess(len(d), 1024)
        self.assertIn('This skill should be used when', d)

    def test_body_size(self):
        self.assertLess(len(self.text.split()), 3000)

    def test_referenced_files_exist(self):
        for ref in set(re.findall(r'`((?:references|examples|scripts|assets)/[\w./-]+)`', self.text)):
            if '*' in ref or ref.endswith('/'):
                ref = ref.rstrip('/')
            self.assertTrue(os.path.exists(os.path.join(SKILL, ref)), ref)

    def test_no_machine_paths_or_branding(self):
        for dp, _, files in os.walk(SKILL):
            for fn in files:
                if fn.endswith(('.py', '.md', '.json')):
                    t = rd(os.path.join(dp, fn))
                    self.assertNotRegex(t, r'/home/claude|/mnt/user-data|/Users/\w+', os.path.join(dp, fn))


class Sample(unittest.TestCase):
    def run_script(self, *a):
        return subprocess.run([sys.executable, *a], cwd=SKILL, capture_output=True, text=True, encoding='utf-8', errors='replace')

    def test_validate_sample(self):
        r = self.run_script('scripts/validate.py', 'examples/acme-tasks/project.json')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('0 error(s)', r.stdout)

    def test_check_focus_view_draws_images_without_tesseract(self):
        with tempfile.TemporaryDirectory() as out:
            r = subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', 'check_focus.py'),
                                os.path.join(SKILL, 'examples', 'acme-tasks', 'project.json'), '--view', '--out', out],
                               capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PATH': ''})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue([f for f in os.listdir(out) if f.endswith('.check.png')])

    def test_missing_tesseract_is_not_an_error(self):
        sample = os.path.join(SKILL, 'examples', 'acme-tasks')
        with tempfile.TemporaryDirectory() as out:
            for cmd in (['ui_map.py', os.path.join(sample, 'img', 'board.png'), '--out', os.path.join(out, 's.json')],
                        ['check_focus.py', os.path.join(sample, 'project.json'), '--out', out]):
                r = subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', cmd[0]), *cmd[1:]],
                                   capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PATH': ''})
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn('not installed', r.stdout)

    @unittest.skipUnless(shutil.which('tesseract'), 'tesseract not installed')
    def test_text_check_with_tesseract(self):
        sample = os.path.join(SKILL, 'examples', 'acme-tasks')
        with tempfile.TemporaryDirectory() as out:
            for cmd in (['ui_map.py', os.path.join(sample, 'img', 'board.png'), '--out', os.path.join(out, 's.json')],
                        ['check_focus.py', os.path.join(sample, 'project.json'), '--out', out, '--strict']):
                r = subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', cmd[0]), *cmd[1:]],
                                   capture_output=True, text=True, encoding='utf-8', errors='replace')
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(os.path.join(out, 's.json'), encoding='utf-8') as f:
                self.assertIn('New task', f.read())

    def test_non_latin_paths_and_wildcards_work_on_a_windows_console(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, 'my app مشروع')
            shutil.copytree(os.path.join(SKILL, 'examples', 'acme-tasks', 'img'), d)
            r = subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', 'sheet.py'), 'contact',
                                os.path.join(d, 'sheet.out.png'), os.path.join(d, '*.png')],
                               capture_output=True, env={**os.environ, 'PYTHONIOENCODING': 'cp1252'})
            self.assertEqual(r.returncode, 0, r.stderr.decode('utf-8', 'replace'))

    def test_scripts_compile(self):
        for fn in os.listdir(os.path.join(SKILL, 'scripts')):
            if fn.endswith('.py'):
                r = self.run_script('-m', 'py_compile', os.path.join('scripts', fn))
                self.assertEqual(r.returncode, 0, fn + r.stderr)

    def test_viewer_builds_on_demand(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, 'v.html')
            r = self.run_script('scripts/build_viewer.py', '--out', out)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertGreater(os.path.getsize(out), 100_000)



class Themes(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, os.path.join(SKILL, 'scripts'))
        import _common
        self.c = _common
        with open(os.path.join(SKILL, 'assets', 'template.html'), encoding='utf-8') as f:
            self.tpl = f.read()

    def test_theme_ids_match_template(self):
        block = self.tpl[self.tpl.index('const THEMES={'):self.tpl.index('function themePass')]
        ids = set(re.findall(r"^ '([a-z-]+)':\{label:", block, re.M))
        self.assertEqual(ids, set(self.c.THEME_IDS))

    def test_theme_fonts_exist_and_embed(self):
        for theme, faces in self.c.THEME_FACES.items():
            for _fam, stem, subset, weight, style in faces:
                path = os.path.join(SKILL, 'assets', 'fonts', f'{stem}-{subset}-{weight}-{style}.woff2')
                self.assertTrue(os.path.exists(path), path)
            self.assertIn('@font-face', self.c.font_css(theme))
        self.assertNotIn('Fraunces', self.c.font_css('neon-vault'))
        self.assertIn('Noto Naskh Arabic', self.c.font_css('*'))

    def test_caption_styles_match_template(self):
        for style in self.c.CAP_STYLES:
            self.assertIn(style, self.tpl)
        for style in ('frost', 'pure', 'fade'):
            self.assertIn(style, self.c.CAP_STYLES)

    def test_clip_types_documented(self):
        types = self.c.template_info()['types']
        docs = load('plugins/clicktour/skills/clicktour/references/clip-types.md')
        for t in ('form_autofill', 'press_action', 'load_meter', 'modal_sheet', 'otp_unlock', 'search_filter', 'save_confirm',
                  'glass_pulse_chart', 'neon_marquee', 'marker_slash', 'node_bridge', 'proof_drop', 'kinetic_hit'):
            self.assertIn(t, types)
            self.assertIn('`' + t + '`', docs)
        self.assertEqual(len(types), 50)

if __name__ == '__main__':
    unittest.main()


class Logo(unittest.TestCase):
    """The animated graphics use the logo cropped from the screenshots."""

    def test_find_and_crop_on_sample(self):
        import subprocess, sys, tempfile, shutil, json as _j
        src = os.path.join(SKILL, 'examples', 'acme-tasks')
        scripts = os.path.join(SKILL, 'scripts')
        with tempfile.TemporaryDirectory() as tmp:
            work = os.path.join(tmp, 'w')
            shutil.copytree(src, work)
            shot = os.path.join(work, 'img', 'board.png')
            out = subprocess.run([sys.executable, os.path.join(scripts, 'logo.py'), 'find', shot, '--out', os.path.join(tmp, 'c.png')],
                                 capture_output=True, text=True, encoding='utf-8', errors='replace', check=True).stdout
            self.assertIn('16,22,30,30', out)
            proj = os.path.join(work, 'project.json')
            subprocess.run([sys.executable, os.path.join(scripts, 'logo.py'), 'crop', shot, '--box', '16,22,30,30',
                            '--out', os.path.join(work, 'img', 'logo2.png'), '--write', proj], capture_output=True, text=True, encoding='utf-8', errors='replace', check=True)
            brand = jl(proj)['brand']
            self.assertEqual(brand['logo'], 'img/logo2.png')
            self.assertEqual(brand['accentFrom'], 'logo')
            r = subprocess.run([sys.executable, os.path.join(scripts, 'validate.py'), proj], capture_output=True, text=True, encoding='utf-8', errors='replace')
            self.assertNotIn('error', r.stdout.split('clips checked:')[-1].replace('0 error(s)', ''))

    def test_template_uses_logo_everywhere(self):
        t = rd(os.path.join(SKILL, 'assets', 'template.html'))
        self.assertNotIn('${esc(B.letter)}', t)
        self.assertGreaterEqual(t.count('brandMark(B)'), 6)

    def test_icon(self):
        from PIL import Image
        with Image.open(os.path.join(PLUGIN, '.claude-plugin', 'icon.png')) as im:
            self.assertEqual(im.size, (512, 512))
        self.assertTrue(os.path.exists(os.path.join(ROOT, 'docs', 'index.html')))


class VoiceAndLocalize(unittest.TestCase):
    def run_script(self, *args):
        return subprocess.run([sys.executable, os.path.join(SKILL, 'scripts', *args[:1])] + list(args[1:]), capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=SKILL)

    def test_voiceover_check_runs_without_models(self):
        r = self.run_script('voiceover.py', 'examples/acme-tasks/project.json', '--check')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('lines', r.stdout)

    def test_localize_finds_text_in_nested_lists(self):
        sys.path.insert(0, os.path.join(SKILL, 'scripts'))
        from localize import walk
        clip = {'props': {'items': [['monitor', 'One board']], 'tiles': [{'icon': 'bolt', 'name': 'Fast'}]}}
        self.assertEqual(sorted(v for _, _, v in walk(clip)), ['Fast', 'One board'])

    def test_localize_roundtrip(self):
        import tempfile
        d = tempfile.mkdtemp()
        s, a, o = os.path.join(d, 's.json'), os.path.join(d, 'a.json'), os.path.join(d, 'out.json')
        r = self.run_script('localize.py', 'extract', 'examples/acme-tasks/project.json', s)
        self.assertEqual(r.returncode, 0, r.stderr)
        strings = jl(s)
        self.assertGreater(len(strings), 20)
        with open(a, 'w', encoding='utf-8') as f:
            json.dump({k: '\u0639 ' + v for k, v in strings.items()}, f, ensure_ascii=False)
        r = self.run_script('localize.py', 'apply', 'examples/acme-tasks/project.json', a, o)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = jl(o)
        self.assertEqual(out['brand']['theme'], 'crescent-rtl')
        self.assertTrue(out['brand']['keepBrandColors'])
        self.assertEqual(self.run_script('localize.py', 'check', o).returncode, 0)


class BrowserChecksHelp(unittest.TestCase):
    def test_help_works_without_playwright(self):
        for name in ('test_clips.py', 'test_export.py'):
            f = os.path.join(SKILL, 'scripts', name)
            code = ("import sys, runpy; sys.modules['playwright'] = None; "
                    "sys.argv = [sys.argv[1], '--help']; runpy.run_path(sys.argv[0], run_name='__main__')")
            r = subprocess.run([sys.executable, '-c', code, f], capture_output=True, text=True, encoding='utf-8', errors='replace')
            self.assertEqual(r.returncode, 0, name + r.stderr)
            self.assertIn('Headless', r.stdout, name)

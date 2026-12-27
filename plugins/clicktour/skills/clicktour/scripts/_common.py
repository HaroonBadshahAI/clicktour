"""Helpers shared by the scripts: UTF-8 project files, atomic saves, screenshot and font embedding."""
import base64
import glob
import io
import json
import os
import re
import sys
import tempfile


def _windows_console():
    """Every script imports this module: never crash on printing a non-Latin path, and expand *.png where the shell does not."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8', errors='replace')
    args = []
    for a in sys.argv[1:]:
        found = sorted(glob.glob(a)) if glob.has_magic(a) and not os.path.exists(a) else []
        args += found or [a]
    sys.argv[1:] = args


_windows_console()

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')


BG_STYLES = ('plain', 'aurora', 'grid', 'dots', 'spotlight', 'waves')
CAP_STYLES = ('slam', 'pop', 'slide', 'blur', 'typewriter', 'karaoke', 'wave', 'box', 'outline', 'gradient', 'frost', 'pure', 'fade')
CAP_BARS = ('bar', 'dark', 'pill', 'clean')
ENTERS = ('slide', 'rise', 'zoom', 'flip', 'drop')
COLOUR_WORDS = ('accent', 'ok', 'warn', 'bad', 'info', 'muted')


def template_info(path=None):
    """Clip types, icon names and camera limits, read from the template so no script keeps its own copy."""
    source = read_text(path or os.path.join(ASSETS, 'template.html'))
    icons = source[source.index('const IC={'):source.index('const icon=')]
    camera = re.search(r'^const CAM=(\{.*\});', source, re.M)
    return {
        'types': set(re.findall(r'^T\.([a-z_]+)=', source, re.M)),
        'icons': set(re.findall(r"(?:\{|',)([a-z]+):'", icons)),
        'camera': json.loads(camera.group(1)),
    }


def plain(s):
    """On-screen text without the *accent* markers."""
    return re.sub(r'\*', '', str(s or ''))


def read_text(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def write_text(path, text):
    """Write through a temporary file so a crash never leaves a half-written project or page."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.tmp-', dir=folder)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def load_project(path):
    try:
        with open(path, 'r', encoding='utf-8-sig') as f:
            project = json.load(f)
    except FileNotFoundError:
        raise SystemExit(f'error: project file not found: {path}')
    except json.JSONDecodeError as exc:
        raise SystemExit(f'error: {path} is not valid JSON (line {exc.lineno}, column {exc.colno}): {exc.msg}')
    if not isinstance(project, dict) or not isinstance(project.get('clips'), list):
        raise SystemExit(f'error: {path} needs a "clips" list')
    return project


def save_project(path, project):
    write_text(path, json.dumps(project, indent=1, ensure_ascii=False) + '\n')


def image_objects(project):
    """Every object in the project that may carry a screenshot "src"."""
    for clip in project.get('clips', []):
        props = clip.get('props') or {}
        for obj in [props, *(props.get('steps') or []), props.get('a'), props.get('b')]:
            if isinstance(obj, dict) and isinstance(obj.get('src'), str) and obj['src']:
                yield obj


def data_uri(path, max_width=1500):
    from PIL import Image, features

    with Image.open(path) as raw:
        im = raw.convert('RGB')
    if im.width > max_width:
        im = im.resize((max_width, round(im.height * max_width / im.width)))
    buf = io.BytesIO()
    if features.check('webp'):
        kind = 'webp'
        im.save(buf, 'WEBP', quality=85, method=6)
    else:
        kind = 'jpeg'
        im.save(buf, 'JPEG', quality=82)
    return f'data:image/{kind};base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def logo_uri(path, max_side=320):
    """The brand logo keeps its transparency, so it is stored as PNG rather than as a flattened screenshot."""
    from PIL import Image

    with Image.open(path) as raw:
        im = raw.convert('RGBA')
    if max(im.size) > max_side:
        k = max_side / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)))
    buf = io.BytesIO()
    im.save(buf, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def embed_images(project, base):
    """Store each screenshot once in project["assets"], keyed by the path the clips already use."""
    assets = project.setdefault('assets', {})
    logo = (project.get('brand') or {}).get('logo')
    if isinstance(logo, str) and logo and not logo.startswith(('data:', 'blob:')) and logo not in assets:
        try:
            assets[logo] = logo_uri(os.path.join(base, logo))
        except (OSError, ValueError) as exc:
            raise SystemExit(f'error: cannot read brand logo "{logo}" (path relative to the project file): {exc}')
    for obj in image_objects(project):
        src = obj['src']
        if src.startswith(('data:', 'blob:')) or src in assets:
            continue
        if src.startswith(('http://', 'https://')):
            raise SystemExit(f'error: screenshot "{src}" is a web address. Download it next to the project and use the file path: '
                             'the page works offline and MP4 export cannot read remote images.')
        try:
            assets[src] = data_uri(os.path.join(base, src))
        except (OSError, ValueError) as exc:
            raise SystemExit(f'error: cannot read screenshot "{src}" (paths are relative to the project file): {exc}')
    return project


ARABIC_RANGE = 'U+0600-06FF,U+0750-077F,U+0870-088E,U+0890-0891,U+0897-08E1,U+08E3-08FF,U+200C-200E,U+2010-2011,U+204F,U+2E41,U+FB50-FDFF,U+FE70-FE74,U+FE76-FEFC'
THEME_IDS = ('lime-studio', 'neon-vault', 'archival-print', 'grid-contrast', 'signal-emerald', 'crescent-rtl')
# (css family, file stem, subset, weight, style)
THEME_FACES = {
    'lime-studio': [('Playfair Display', 'playfair-display', 'latin', 700, 'italic'), ('Playfair Display', 'playfair-display', 'latin', 800, 'normal')],
    'neon-vault': [('Space Grotesk', 'space-grotesk', 'latin', w, 'normal') for w in (500, 700)],
    'archival-print': [('Fraunces', 'fraunces', 'latin', 700, 'normal'), ('Fraunces', 'fraunces', 'latin', 700, 'italic')]
                      + [('DM Sans', 'dm-sans', 'latin', w, 'normal') for w in (500, 700)],
    'grid-contrast': [('Plus Jakarta Sans', 'plus-jakarta-sans', 'latin', w, 'normal') for w in (600, 800)],
    'signal-emerald': [('Playfair Display', 'playfair-display', 'latin', 700, 'italic'), ('Playfair Display', 'playfair-display', 'latin', 800, 'normal')],
    'crescent-rtl': [('Noto Naskh Arabic', 'noto-naskh-arabic', sub, w, 'normal') for w in (500, 700) for sub in ('arabic', 'latin')]
                    + [('Noto Sans Arabic', 'noto-sans-arabic', 'arabic', w, 'normal') for w in (700, 800)],
}


def _face(family, stem, subset, weight, style):
    with open(os.path.join(ASSETS, 'fonts', f'{stem}-{subset}-{weight}-{style}.woff2'), 'rb') as f:
        data = base64.b64encode(f.read()).decode('ascii')
    rng = f'unicode-range:{ARABIC_RANGE};' if subset == 'arabic' else ''
    return (f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:{style};{rng}"
            f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")


def font_css(theme=None):
    """Inter and JetBrains Mono always; a theme's own fonts only when the project uses it ('*' = every theme)."""
    faces = [('Inter', 'inter', 'latin', w, 'normal') for w in (400, 500, 600, 700, 800, 900)]
    faces += [('JetBrains Mono', 'jetbrains-mono', 'latin', w, 'normal') for w in (500, 700)]
    names = THEME_IDS if theme == '*' else ([theme] if theme in THEME_FACES else [])
    seen = set(faces)
    for name in names:
        for face in THEME_FACES[name]:
            if face not in seen:
                seen.add(face)
                faces.append(face)
    notes = []
    for stem in dict.fromkeys(f[1] for f in faces):
        with open(os.path.join(ASSETS, '..', 'licenses', f'{stem}-OFL.txt'), encoding='utf-8') as lic:
            notes.append(lic.readline().strip())
    head = '/*! Fonts under the SIL Open Font License 1.1 (https://openfontlicense.org)\n' + '\n'.join(notes) + '\n*/\n'
    return head + '\n'.join(_face(*f) for f in faces) + '\n'


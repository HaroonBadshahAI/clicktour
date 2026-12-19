"""Helpers shared by the scripts: UTF-8 project files, atomic saves, screenshot and font embedding."""
import base64
import io
import json
import os
import re
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')


BG_STYLES = ('plain', 'aurora', 'grid', 'dots', 'spotlight', 'waves')
CAP_STYLES = ('slam', 'pop', 'slide', 'blur', 'typewriter', 'karaoke', 'wave', 'box', 'outline', 'gradient')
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


def embed_images(project, base):
    """Store each screenshot once in project["assets"], keyed by the path the clips already use."""
    assets = project.setdefault('assets', {})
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


def font_css():
    faces = [('Inter', 'inter', w) for w in (400, 500, 600, 700, 800, 900)]
    faces += [('JetBrains Mono', 'jetbrains-mono', w) for w in (500, 700)]
    chunks = []
    for family, stem, weight in faces:
        with open(os.path.join(ASSETS, 'fonts', f'{stem}-latin-{weight}-normal.woff2'), 'rb') as f:
            data = base64.b64encode(f.read()).decode('ascii')
        chunks.append(f"@font-face{{font-family:'{family}';font-weight:{weight};font-style:normal;"
                      f"src:url(data:font/woff2;base64,{data}) format('woff2')}}")
    return '\n'.join(chunks) + '\n'

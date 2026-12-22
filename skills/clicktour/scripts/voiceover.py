"""Add an English voice-over to a finished tutorial video. Runs on this machine after a one-time voice download.

  python3 voiceover.py project.json --video tutorial.mp4 [--voice am_michael] [--out final.mp4]
  python3 voiceover.py project.json --check                 (lengths only: no download, no audio)
  python3 voiceover.py project.json --lines lines.json ...  (your own lines: {"clip_id": "text"})
  python3 voiceover.py project.json --fit                   (lengthen scenes whose line does not fit, then re-render)

Lines come from, in order: --lines file, a clip's "narration" field, or the suggested line from voiceover_notes.py.
Each line starts 0.4 s into its scene. A line longer than its scene is reported; --fit sets that scene's "dur" to fit it and
tells you to re-render (the audio and the picture must share one timeline).

Voice: Kokoro, downloaded once (~350 MB) to ~/.cache/clicktour/voices, or $CLICKTOUR_VOICES.
  male: am_michael am_adam am_eric am_liam am_onyx bm_george bm_daniel    female: af_heart af_bella af_nicole bf_emma
English only. For an Arabic tutorial, localize.py converts the captions and the layout; record an Arabic voice yourself.
Nothing is sent anywhere. Listen once afterwards: check names and numbers.
"""
import argparse
import hashlib
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import urllib.request

from _common import load_project, write_text
from voiceover_notes import line as suggested_line
from voiceover_notes import plain

LEAD, TAIL = 0.4, 0.5
WPS = 2.5
KOKORO = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
# SHA-256 of the two files in the release above; a download or cached copy that differs is refused
MODEL_SHA256 = '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'
VOICES_SHA256 = 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'
DEFAULT_VOICE = 'am_michael'
SPOKEN = {'clicktour': 'Click tour', 'haroonbuilds': 'Haroon builds'}  # how English TTS should say brand names


def cache_dir():
    d = pathlib.Path(os.environ.get('CLICKTOUR_VOICES') or pathlib.Path.home() / '.cache' / 'clicktour' / 'voices')
    d.mkdir(parents=True, exist_ok=True)
    return d


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def fetch(url, dest, digest):
    if dest.exists():
        if sha256(dest) != digest:
            sys.exit(f'error: {dest} does not match the expected SHA-256. Delete it and run again.')
        return dest
    print(f'downloading {url.rsplit("/", 1)[-1]} (one time) from {url} ...', flush=True)
    tmp = dest.with_suffix(dest.suffix + '.part')
    try:
        urllib.request.urlretrieve(url, tmp)
    except Exception as e:
        tmp.unlink(missing_ok=True)
        sys.exit(f'error: could not download {url}\n  {e}\n  Download it by hand and put it at {dest}')
    if sha256(tmp) != digest:
        tmp.unlink()
        sys.exit(f'error: {url} does not match the expected SHA-256, so it was deleted')
    tmp.rename(dest)
    return dest


def need(mod, pip):
    try:
        return __import__(mod)
    except ImportError:
        sys.exit(f'error: this voice needs the Python package {pip}. See Requirements in the README.')


def spoken(text):
    text = plain(text)
    for k, v in SPOKEN.items():
        text = text.replace(k, v).replace(k.capitalize(), v).replace(k.upper(), v)
    return text


def synth_en(lines, voice, outdir):
    sf = need('soundfile', 'soundfile')
    kokoro = need('kokoro_onnx', 'kokoro-onnx')
    d = cache_dir()
    model = fetch(KOKORO + 'kokoro-v1.0.onnx', d / 'kokoro.onnx', MODEL_SHA256)
    voices = fetch(KOKORO + 'voices-v1.0.bin', d / 'voices.bin', VOICES_SHA256)
    k = kokoro.Kokoro(str(model), str(voices))
    out = {}
    for cid, text in lines.items():
        samples, rate = k.create(spoken(text), voice=voice, speed=1.0, lang='en-gb' if voice.startswith('b') else 'en-us')
        p = outdir / f'{cid}.wav'
        sf.write(str(p), samples, rate)
        out[cid] = (p, len(samples) / rate)
    return out


def collect_lines(project, lines_file):
    given = json.load(open(lines_file, encoding='utf-8')) if lines_file else {}
    lines = {}
    for c in project['clips']:
        text = given.get(c['id']) or c.get('narration') or suggested_line(c)
        if plain(text or ''):
            lines[c['id']] = text
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('project')
    ap.add_argument('--video', help='the finished tutorial MP4 (the exported or concatenated clips)')
    ap.add_argument('--out', help='output MP4 (default: <video>-voiceover.mp4)')
    ap.add_argument('--voice')
    ap.add_argument('--lines', help='JSON file {clip id: line}')
    ap.add_argument('--check', action='store_true', help='estimate lengths only')
    ap.add_argument('--fit', action='store_true', help='lengthen scenes that are too short for their line (writes the project)')
    a = ap.parse_args()

    project = load_project(a.project)
    clips = project['clips']
    lines = collect_lines(project, a.lines)
    voice = a.voice or DEFAULT_VOICE
    if not lines:
        sys.exit('error: no narration lines found. Add "narration" to clips or pass --lines.')

    if a.check:
        durs = {cid: (len(plain(t).split()) / WPS, t) for cid, t in lines.items()}
        measured = None
    else:
        work = pathlib.Path(tempfile.mkdtemp(prefix='clicktour-vo-'))
        measured = synth_en(lines, voice, work)
        durs = {cid: (m[1], lines[cid]) for cid, m in measured.items()}

    short, starts, t0 = [], {}, 0.0
    for c in clips:
        starts[c['id']] = t0
        if c['id'] in durs and durs[c['id']][0] + LEAD + TAIL > c['dur']:
            short.append((c, durs[c['id']][0]))
        t0 += c['dur']
    for c, need_s in short:
        print(f'  too long: {c["id"]}  line {need_s:.1f}s needs a scene of {need_s + LEAD + TAIL:.1f}s (now {c["dur"]}s)')
    if short and a.fit:
        for c, need_s in short:
            c['dur'] = math.ceil((need_s + LEAD + TAIL) * 10) / 10
        write_text(a.project, json.dumps(project, ensure_ascii=False, indent=1))
        print(f'updated {len(short)} scene length(s) in {a.project}. Re-render, then run this again with --video.')
        return
    if a.check or not a.video:
        print(f'{len(lines)} lines, {len(short)} too long. ' + ('Use --fit, shorten the line, or run auto_timing.py --pace slow.' if short else 'All lines fit.'))
        if not a.check:
            print('Add --video tutorial.mp4 to make the voiced video.')
        return
    if short:
        sys.exit('error: some lines are longer than their scene, so the voice would run into the next scene. Run with --fit, re-render, then try again.')
    if not shutil.which('ffmpeg'):
        sys.exit('error: ffmpeg is required')

    inputs, filt, labels = [], [], ''
    for i, (cid, (path, _)) in enumerate(measured.items()):
        ms = int((starts[cid] + LEAD) * 1000)
        inputs += ['-i', str(path)]
        filt.append(f'[{i}]adelay={ms}|{ms}[a{i}]')
        labels += f'[a{i}]'
    graph = ';'.join(filt) + f';{labels}amix=inputs={len(measured)}:normalize=0,loudnorm=I=-16:TP=-1.5,aresample=44100,aformat=channel_layouts=stereo[o]'
    audio = work / 'voice.m4a'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', graph, '-map', '[o]', '-c:a', 'aac', '-b:a', '160k', str(audio)], check=True)
    out = a.out or str(pathlib.Path(a.video).with_suffix('')) + '-voiceover.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.video, '-i', str(audio), '-map', '0:v', '-map', '1:a', '-af', 'apad', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', out], check=True)
    print(f'wrote {out}  ({len(measured)} lines, voice {voice}). Listen once: check names and numbers.')


if __name__ == '__main__':
    main()

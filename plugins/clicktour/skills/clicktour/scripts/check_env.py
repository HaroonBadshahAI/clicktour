#!/usr/bin/env python3
"""Report which optional tools are available and which modes (Full / Light) you can use."""
import _common  # noqa: F401  (console encoding and wildcards)
import importlib, shutil, sys

def mod(n):
    try: importlib.import_module(n); return True
    except Exception: return False

checks = [
    ("Pillow", mod("PIL"), True, "Python package pillow"),
    ("numpy", mod("numpy"), False, "Python package numpy"),
    ("OpenCV", mod("cv2"), False, "Python package opencv-python"),
    ("tesseract", bool(shutil.which("tesseract")), False, "install tesseract-ocr"),
    ("Playwright", mod("playwright"), False, "Python package playwright, plus its Chromium browser"),
    ("ffmpeg", bool(shutil.which("ffmpeg")), False, "install ffmpeg"),
]
bad = False
for name, ok, required, hint in checks:
    print(f"{'OK     ' if ok else ('MISSING' if required else 'optional')}  {name}" + ("" if ok else f"   -> {hint}"))
    bad |= required and not ok
full = all(ok for _, ok, _, _ in checks)
print("\nMode:", "BLOCKED (install required tools)" if bad else "Full" if full else "Light (screen reading or MP4 rendering limited)")
sys.exit(1 if bad else 0)

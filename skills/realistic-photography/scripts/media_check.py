"""Check declared evidence files, not realism, provenance, or identity."""
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')
import hashlib
from pathlib import Path


def inspect_image(root, item):
    from PIL import Image, ImageOps
    root = Path(root).resolve(strict=True)
    rel = Path(item['path'])
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('evidence path escapes root')
    p = (root / rel).resolve(strict=True)
    if root not in p.parents or not p.is_file():
        raise ValueError('invalid evidence path')
    digest = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != item['sha256']:
        raise ValueError('evidence hash mismatch')
    with Image.open(p) as im:
        if im.width * im.height > 40_000_000 or getattr(im, 'n_frames', 1) != 1:
            raise ValueError('unsupported still evidence size or frame count')
        im.verify()
    with Image.open(p) as im:
        im.load()
        rgb = ImageOps.exif_transpose(im).convert('RGBA')
        px = hashlib.sha256(str(rgb.size).encode() + rgb.tobytes()).hexdigest()
        return {'size': rgb.size, 'pixel_sha256': px}

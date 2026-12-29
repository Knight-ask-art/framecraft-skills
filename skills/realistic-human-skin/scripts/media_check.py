"""Check declared evidence files, not realism, provenance, or identity."""
import hashlib
import re
from pathlib import Path


def inspect_image(root, item, *, ignore_hidden_rgb=False):
    from PIL import Image, ImageOps
    root = Path(root).resolve(strict=True)
    rel = Path(item['path'])
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('evidence path escapes root')
    p = (root / rel).resolve(strict=True)
    if root not in p.parents or not p.is_file():
        raise ValueError('invalid evidence path')
    expected = item['sha256']
    if not isinstance(expected, str) or re.fullmatch(r'[0-9a-fA-F]{64}', expected) is None:
        raise ValueError('invalid evidence hash')
    digest = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != expected.lower():
        raise ValueError('evidence hash mismatch')
    with Image.open(p) as im:
        if im.width * im.height > 40_000_000 or getattr(im, 'n_frames', 1) != 1:
            raise ValueError('unsupported still evidence size or frame count')
        im.verify()
    with Image.open(p) as im:
        im.load()
        rgb = ImageOps.exif_transpose(im).convert('RGBA')
        if ignore_hidden_rgb:
            # In a transparent overlay, padding may change while the title and
            # every visible pixel stay identical. Avoid premultiplication: even
            # alpha=1 retains the full original RGB for this exact comparison.
            alpha = rgb.getchannel('A')
            if alpha.getextrema()[0] == 0:
                rgb.paste((0, 0, 0, 0), mask=alpha.point([255] + [0] * 255))
        px = hashlib.sha256(str(rgb.size).encode() + rgb.tobytes()).hexdigest()
        return {'size': rgb.size, 'pixel_sha256': px}

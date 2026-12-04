"""Turn a personal photo (your mug, dog, bike, guitar) into a card-back sticker.

Usage:
  python3 scripts/photo_cutout.py <photo> --name my-dog [--set me] [--tilt 6]

LinkedIn cuts photos out by itself, so the user can upload the original photo straight to the
app. This script makes the same cut-out locally so the card preview can show it, and exports
every finish in case they want a bubble, patch or holo version instead.

Needs:  pip install "rembg[cpu]"   (the model, about 180 MB, downloads on first run)
"""
import argparse, json, os, re, sys
import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('photo'); ap.add_argument('--name'); ap.add_argument('--set', default='mine')
    ap.add_argument('--tilt', type=float, default=6); ap.add_argument('--color', default='#1a2e4d')
    o = ap.parse_args()
    try:
        from rembg import remove, new_session
    except ImportError:
        raise SystemExit('Install background removal first: pip install "rembg[cpu]"')

    name = re.sub(r'[^a-z0-9-]+', '-', (o.name or os.path.splitext(os.path.basename(o.photo))[0]).lower()).strip('-')
    im = ImageOps.exif_transpose(Image.open(o.photo)).convert('RGB')
    if max(im.size) > 2000:
        im.thumbnail((2000, 2000), Image.LANCZOS)
    cut = remove(im, session=new_session('isnet-general-use'))
    a = np.array(cut)
    a[..., 3] = np.where(a[..., 3] > 25, a[..., 3], 0)          # drop faint halo pixels
    cut = Image.fromarray(a, 'RGBA')
    warnings = []
    if cut.getbbox() is None:
        raise SystemExit('Could not find a subject in that photo. Try one with a plain background.')
    share = float((a[..., 3] > 128).mean())
    if share < 0.005:
        raise SystemExit('Could not find a clear subject in that photo. Try a shot of one object on a plain, contrasting background.')
    if share > 0.85: warnings.append('The subject fills almost the whole photo, so the background may not have been removed. Try a shot with more space around it.')
    if share < 0.03: warnings.append('The subject is tiny in the frame. Crop closer for a sharper sticker.')
    art = build.art_of(cut)
    if max(art.size) < 500: warnings.append(f'Subject is only {art.width}x{art.height}px and will look soft.')
    s = 1300 / max(art.size); art = art.resize((int(art.width * s), int(art.height * s)), Image.LANCZOS)
    os.makedirs(build.RAW, exist_ok=True); build.place(art, o.tilt, name)

    folder = f'{build.OUT}/{o.set}'
    for sub in build.FINISHES: os.makedirs(f'{folder}/{sub}', exist_ok=True)
    col = tuple(int(o.color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
    build.export(name, folder, col)
    print(json.dumps({'name': name, 'subject_share': round(share, 2), 'warnings': warnings,
                      'upload_tip': 'For the plain cut-out, upload the original photo to LinkedIn; it cuts it out itself.',
                      'files': {f: f'{folder}/{f}/{name}.png' for f in build.FINISHES}}, indent=2))


if __name__ == '__main__':
    main()

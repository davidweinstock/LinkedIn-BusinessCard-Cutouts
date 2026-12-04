"""Build every sticker set.

1. Logo-based stickers are composed here from brand-assets/ into build/raw/.
2. SVG stickers are rendered beforehand by scripts/render.js into build/raw/.
3. Each raw sticker is exported three ways into sets/<set>/:
     cutout/   object on plain white, no border (LinkedIn adds its own)
     bubble/   art inside a speech bubble in the set colour
     patch/    embroidered-patch look with a stitched edge
     holo/     holographic foil sheen over the art
   Every finish is exported on plain white, ready to upload. (A dotted-outline finish was
   tested and dropped: LinkedIn strips the dots and doubles the border.)
"""
import os, subprocess, sys, numpy as np, cv2
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A, RAW, OUT = f'{ROOT}/brand-assets', f'{ROOT}/build/raw', f'{ROOT}/sets'
NAVY, ATA = (22, 27, 46, 255), (21, 46, 72, 255)  # ATA navy #152e48

SETS = {
    'ata':         ['ata-monogram', 'ata-logo', 'ata-free-audit'],
    'promptmates': ['pm-tile', 'pm-wordmark', 'pm-ai-builders'],
    'recfest-usa': ['recfest-usa-badge', 'recfest-usa-tent'],
    'recfest-uk':  ['recfest-uk-badge', 'recfest-uk-tent'],
    'recops-con':  ['recops-con-badge'],
    'fraud-squad': ['fraud-squad-badge', 'fraud-squad-mark'],
    'hr':          ['hr-handbook', 'hr-open-enrollment', 'hr-org-chart', 'hr-per-my-last-email'],
    'sales':       ['sales-gong', 'sales-quota', 'sales-end-of-quarter', 'sales-cold-call'],
    'generic':     ['phone-screen', 'req-mug', 'candidate-ghosted', 'hired-stamp', 'leaky-pipeline'],
}

# ---------- logo-based stickers ----------
def place(card, tilt, name, maxw=1450):
    card = card.rotate(tilt, resample=Image.BICUBIC, expand=True)
    s = min(maxw / card.width, maxw / card.height, 1)
    card = card.resize((int(card.width * s), int(card.height * s)), Image.LANCZOS)
    c = Image.new('RGBA', (1800, 1800), (0, 0, 0, 0))
    c.alpha_composite(card, ((1800 - card.width) // 2, (1800 - card.height) // 2))
    c.save(f'{RAW}/{name}.png')

def load(f, box=None, width=None):
    im = Image.open(f'{A}/{f}').convert('RGBA')
    if box: im = im.crop(box)
    if width: im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    return im

def badge(img, pad, radius, tilt, name, color=NAVY, circle=False):
    W, H = img.width + 2 * pad[0], img.height + 2 * pad[1]
    if circle: W = H = max(W, H)
    card = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    (d.ellipse if circle else lambda b, fill: d.rounded_rectangle(b, radius, fill=fill))((0, 0, W - 1, H - 1), fill=color)
    card.alpha_composite(img, ((W - img.width) // 2, (H - img.height) // 2)); place(card, tilt, name)

def white_from_ink(gray, lo=200, span=170):
    a = np.clip((lo - gray) / span, 0, 1); h, w = a.shape
    im = np.zeros((h, w, 4), np.uint8); im[..., :3] = 255; im[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(im, 'RGBA')

def tent(f, rgb, box, width):
    """Crop the tent symbol and drop any stray wordmark pixels outside its coloured outline."""
    im = load(f, box); a = np.array(im).astype(int)
    col = ((np.abs(a[..., :3] - rgb).sum(2) < 60) & (a[..., 3] > 200)).astype(np.uint8) * 255
    col = cv2.morphologyEx(col, cv2.MORPH_CLOSE, disk(3))
    cs, _ = cv2.findContours(col, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    keep = np.zeros_like(col); cv2.drawContours(keep, [max(cs, key=cv2.contourArea)], -1, 255, -1)
    a[..., 3] = np.where(keep > 0, a[..., 3], 0); im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    return im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)

def logo_stickers():
    badge(load('recfest-usa-2027.png', width=1000), (110, 110), 90, 6, 'recfest-usa-badge')
    place(tent('recfest-usa-2027.png', (126, 69, 216), (0, 0, 606, 200), 1300), -5, 'recfest-usa-tent')
    badge(load('recfest-uk-2027.png', width=1000), (110, 110), 90, -6, 'recfest-uk-badge', color=(47, 51, 64, 255))
    place(tent('recfest-uk-2027.png', (80, 202, 192), (0, 0, 1998, 640), 1300), 5, 'recfest-uk-tent')
    badge(load('recops-con.webp', width=1200), (110, 120), 90, -5, 'recops-con-badge')
    badge(load('fraud-squad.png', width=1200), (110, 110), 200, 4, 'fraud-squad-badge')
    badge(load('fraud-squad.png', (2, 7, 77, 82), 700), (150, 150), 0, 0, 'fraud-squad-mark', circle=True)
    # ATA: letters lifted straight from the logo file so the brand font is exact
    g = np.array(Image.open(f'{A}/ata-logo.jpg').convert('L')).astype(float)
    Ag, Tg = (np.clip((200 - g[896:1006, x0:x1]) / 170, 0, 1) for x0, x1 in [(195, 294), (1699, 1803)])
    gap = -6; mono = np.zeros((Ag.shape[0], Ag.shape[1] * 2 + Tg.shape[1] + 2 * gap))
    mono[:, :Ag.shape[1]] = Ag; x = Ag.shape[1] + gap
    mono[:, x:x + Tg.shape[1]] = np.maximum(mono[:, x:x + Tg.shape[1]], Tg); x += Tg.shape[1] + gap
    mono[:, x:x + Ag.shape[1]] = np.maximum(mono[:, x:x + Ag.shape[1]], Ag)
    m = white_from_ink(200 - mono * 170); m = m.resize((int(m.width * 3.7), int(m.height * 3.7)), Image.LANCZOS)
    D = 1250; card = Image.new('RGBA', (D, D), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    d.ellipse((0, 0, D - 1, D - 1), fill=ATA); d.ellipse((55, 55, D - 56, D - 56), outline=(255, 255, 255, 255), width=8)
    card.alpha_composite(m, ((D - m.width) // 2, (D - m.height) // 2)); place(card, -6, 'ata-monogram')
    # ATA wordmark comes from logo_intake.py (reversed to white on navy), same as any user's logo
    subprocess.run([sys.executable, f'{ROOT}/scripts/logo_intake.py', f'{A}/ata-logo.jpg', '--name', 'ata', '--set', 'ata'],
                   check=True, capture_output=True)

# ---------- export ----------
def sqcrop(img, mask, pad):
    ys, xs = np.where(mask); cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
    half = max(xs.max() - xs.min(), ys.max() - ys.min()) // 2 + pad
    big = Image.new('RGBA', (img.width + 4 * half, img.height + 4 * half), (0, 0, 0, 0)); big.paste(img, (2 * half, 2 * half))
    return big.crop((cx + half, cy + half, cx + 3 * half, cy + 3 * half))

SET_COLOR = {'ata': (21, 46, 72), 'promptmates': (20, 20, 20), 'recfest-usa': (126, 69, 216), 'recfest-uk': (47, 51, 64),
             'recops-con': (22, 27, 46), 'fraud-squad': (22, 27, 46), 'hr': (15, 92, 90), 'sales': (26, 46, 77), 'generic': (26, 46, 77)}
FINISHES = ['cutout', 'bubble', 'patch', 'holo']
EXPORT_PX = 1200

def art_of(im):
    a = np.array(im)[:, :, 3] > 20; ys, xs = np.where(a)
    return im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))

def on_white(img, path, pad=140):
    c = sqcrop(img, np.array(img)[:, :, 3] > 20, pad); w = Image.new('RGBA', c.size, 'white'); w.alpha_composite(c)
    w = w.convert('RGB')
    if max(w.size) > EXPORT_PX:  # LinkedIn shows stickers at ~150px; 1200px is plenty and downloads fast
        w = w.resize((EXPORT_PX, EXPORT_PX), Image.LANCZOS)
    w.save(path, optimize=True)

def fit(art, w, h):
    s = min(w / art.width, h / art.height); return art.resize((int(art.width * s), int(art.height * s)), Image.LANCZOS)

def bubble(art, color, tilt):
    art = fit(art, 1150, 900); W, H = art.width + 260, art.height + 240
    c = Image.new('RGBA', (W + 40, H + 260), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((20, 20, W + 20, H + 20), 120, fill=color + (255,))
    d.polygon([(W * 0.28, H), (W * 0.48, H), (W * 0.22, H + 230)], fill=color + (255,))
    c.alpha_composite(art, (20 + (W - art.width) // 2, 20 + (H - art.height) // 2)); return c.rotate(tilt, Image.BICUBIC, expand=True)

def patch(art, color, tilt):
    sq = 0.8 < art.width / art.height < 1.25; art = fit(art, 1000, 1000 if sq else 620)
    W, H = (max(art.width, art.height) + 330,) * 2 if sq else (art.width + 300, art.height + 300)
    c = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(c); dark = tuple(int(v * 0.55) for v in color) + (255,)
    shape = (lambda b, r, **k: d.ellipse(b, **k)) if sq else (lambda b, r, **k: d.rounded_rectangle(b, r, **k))
    shape((0, 0, W - 1, H - 1), 150, fill=dark); shape((34, 34, W - 35, H - 35), 120, fill=color + (255,))
    m = np.zeros((H, W), np.uint8); cv2_shape = Image.new('L', (W, H), 0); ImageDraw.Draw(cv2_shape)
    ring = Image.new('L', (W, H), 0); rd = ImageDraw.Draw(ring)
    (rd.ellipse if sq else (lambda b, **k: rd.rounded_rectangle(b, 105, **k)))((60, 60, W - 61, H - 61), outline=255, width=1)
    cs, _ = cv2.findContours(np.array(ring), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); pts = cs[0][:, 0, :]
    for i in range(0, len(pts) - 24, 48):
        d.line([tuple(map(int, pts[i])), tuple(map(int, pts[i + 24]))], fill=(245, 240, 225, 255), width=12)
    c.alpha_composite(art, ((W - art.width) // 2, (H - art.height) // 2)); return c.rotate(tilt, Image.BICUBIC, expand=True)

def holo(art):
    a = np.array(art).astype(float); h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]
    hue = ((xx + yy) / (w + h) * 2.2) % 1.0
    rgb = np.stack([0.5 + 0.5 * np.cos(2 * np.pi * (hue + o)) for o in (0, 1 / 3, 2 / 3)], -1) * 255
    rgb = 0.55 * rgb + 0.45 * 235
    screen = 255 - (255 - a[..., :3]) * (255 - rgb) / 255
    shine = np.clip(1 - np.abs(((xx - yy * 0.6) % 520) - 260) / 60, 0, 1)[..., None]
    out = a.copy(); out[..., :3] = a[..., :3] * 0.5 + screen * 0.5; out[..., :3] = out[..., :3] * (1 - 0.35 * shine) + 255 * 0.35 * shine
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')

def disk(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))

def export(name, folder, color):
    im = Image.open(f'{RAW}/{name}.png').convert('RGBA')
    art = art_of(im)
    on_white(im, f'{folder}/cutout/{name}.png')
    on_white(bubble(art, color, -4), f'{folder}/bubble/{name}.png', 100)
    on_white(patch(art, color, 5), f'{folder}/patch/{name}.png', 100)
    on_white(holo(im), f'{folder}/holo/{name}.png')

def contact_sheet(folder, names, path, cell=300):
    sheet = Image.new('RGB', (cell * len(FINISHES), cell * len(names)), (17, 17, 17))
    for r, n in enumerate(names):
        for c, f in enumerate(FINISHES):
            t = Image.open(f'{folder}/{f}/{n}.png').convert('RGBA').resize((cell, cell))
            bg = Image.new('RGBA', t.size, 'white'); bg.alpha_composite(t)
            sheet.paste(bg.convert('RGB'), (c * cell, r * cell))
    sheet.save(path)

if __name__ == '__main__':
    os.makedirs(RAW, exist_ok=True); logo_stickers()
    for s, names in SETS.items():
        f = f'{OUT}/{s}'
        for sub in FINISHES: os.makedirs(f'{f}/{sub}', exist_ok=True)
        for n in names: export(n, f, SET_COLOR[s])
        contact_sheet(f, names, f'{f}/preview.png'); print('built', s, len(names))

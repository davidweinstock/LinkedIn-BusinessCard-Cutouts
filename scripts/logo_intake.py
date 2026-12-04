"""Company logo -> card-back sticker.

Usage:
  python3 scripts/logo_intake.py <website-url | logo-file> [--name acme] [--style auto|plain|badge|reverse]
                                 [--badge-color #1a2e4d] [--tilt -6] [--set mine]

What it does:
  1. Finds the logo. For a website it tries Brandfetch first when BRANDFETCH_CLIENT_ID is set,
     then inline SVGs, <img> tags marked "logo" (brand-name match and header first),
     apple-touch-icon / icons, then og:image. Always show the result to the user to confirm.
  2. Checks it: size, transparency, light vs dark ink, white background.
  3. Decides the treatment. Compact dark logos become a plain cut-out. White or light logos
     go on a solid badge (white on white won't separate in LinkedIn's cut-out). Thin wide
     one-colour wordmarks are reversed to white on their own brand colour, because LinkedIn's
     border would otherwise wrap every letter separately.
  4. Writes build/raw/<name>.png and exports every finish into sets/<set>/.
  5. Prints a JSON report the skill reads back to the user (warnings included).
"""
import argparse, io, json, os, re, subprocess, sys, tempfile, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (reuses place(), export(), contact_sheet())

UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15'}
MIN_PX = 600


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return r.read(), r.headers.get('Content-Type', ''), r.geturl()


def svg_to_png(svg_bytes, width=1600):
    """Rasterise an SVG with the pre-installed Playwright Chromium."""
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, 'logo.svg'), os.path.join(d, 'logo.png')
        open(src, 'wb').write(svg_bytes)
        js = f"""
const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();
await p.setContent(`<html><body style="margin:0;background:transparent"><img id=i src="file://{src}" style="width:{width}px"></body></html>`);
await p.goto('file://{src}');await p.setContent(`<body style="margin:0;background:transparent"><img id=i src="file://{src}" style="width:{width}px;display:block"></body>`);
await p.waitForTimeout(300);await p.locator('#i').screenshot({{path:'{out}',omitBackground:true}});await b.close()}})();"""
        subprocess.run(['node', '-e', js], check=True, capture_output=True)
        return Image.open(out).convert('RGBA')


def to_image(data, ctype, url=''):
    if b'<svg' in data[:2000].lower() or 'svg' in ctype or url.lower().split('?')[0].endswith('.svg'):
        return svg_to_png(data), 'svg'
    return Image.open(io.BytesIO(data)).convert('RGBA'), 'raster'


def candidates(page_url):
    """Logo candidates in priority order: Brandfetch (if a client ID is set), inline SVG,
    <img> tags marked logo (brand-name match and header position first), icons, og:image."""
    found = []
    domain = urllib.parse.urlparse(page_url).netloc.replace('www.', '')
    if os.environ.get('BRANDFETCH_CLIENT_ID'):
        found.append(('brandfetch', f"https://cdn.brandfetch.io/{domain}?c={os.environ['BRANDFETCH_CLIENT_ID']}"))
    html, _, final = fetch(page_url)
    html = html.decode('utf8', 'ignore')
    brand = domain.split('.')[0].lower()
    head_end = html.lower().find('</header>')
    imgs = []
    # 1. inline <svg> inside something called logo
    for m in re.finditer(r'<(a|div|span|header)[^>]*(class|id|aria-label)="[^"]*logo[^"]*"[^>]*>\s*(<svg.*?</svg>)', html, re.S | re.I):
        found.append(('inline-svg', m.group(3).encode()))
    # 2. <img> with logo in src / alt / class
    for m in re.finditer(r'<img[^>]+>', html, re.I):
        tag = m.group(0)
        if re.search(r'logo', tag, re.I):
            src = re.search(r'\ssrc="([^"]+)"', tag)
            if src and not src.group(1).startswith('data:'):
                score = (brand in tag.lower()) * 2 + (0 <= m.start() < head_end)
                imgs.append((-score, m.start(), urllib.parse.urljoin(final, src.group(1))))
    found += [('img', u) for _, _, u in sorted(imgs)[:4]]
    # 3. touch icons and icons, 4. og:image
    for rel in ('apple-touch-icon', 'icon'):
        for m in re.finditer(rf'<link[^>]+rel="[^"]*{rel}[^"]*"[^>]*>', html, re.I):
            href = re.search(r'href="([^"]+)"', m.group(0))
            if href: found.append((rel, urllib.parse.urljoin(final, href.group(1))))
    og = re.search(r'property="og:image"\s+content="([^"]+)"', html) or re.search(r'content="([^"]+)"\s+property="og:image"', html)
    if og: found.append(('og:image', urllib.parse.urljoin(final, og.group(1))))
    return found


def best_logo(page_url):
    """Return (image, source, kind). Prefers vector, then the largest marked logo."""
    tried = []
    for order, (kind, ref) in enumerate(candidates(page_url)):
        try:
            if kind == 'inline-svg':
                im, fmt = svg_to_png(ref), 'svg'
                src = 'inline svg'
            else:
                data, ctype, src = fetch(ref)
                im, fmt = to_image(data, ctype, ref)
            if im.width < 32 or im.height < 32: continue
            rank = {'brandfetch': -1, 'inline-svg': 0, 'img': 1, 'apple-touch-icon': 2, 'icon': 3, 'og:image': 4}[kind]
            tried.append((rank, order, 0, im, src, kind))
        except Exception:
            continue
    if not tried:
        raise SystemExit(f'No logo found on {page_url}. Ask the user for a logo file instead.')
    tried.sort(key=lambda t: t[:3])
    _, _, _, im, src, kind = tried[0]
    return im, src, kind


def analyse(im):
    a = np.array(im).astype(float)
    alpha = a[..., 3]
    has_alpha = (alpha < 10).mean() > 0.02
    if not has_alpha:
        # key out a flat light background by flood-filling from the corners
        rgb = a[..., :3]
        corner = np.median(np.stack([rgb[0, 0], rgb[0, -1], rgb[-1, 0], rgb[-1, -1]]), 0)
        if corner.mean() > 215:
            # soft matte: opacity grows with distance from the background colour, which keeps
            # anti-aliased edges smooth and opens up counters (the hole in an O)
            dist = np.sqrt(((rgb - corner) ** 2).sum(2))
            k = np.clip(dist / 140, 0, 1)
            a[..., :3] = np.clip((rgb - corner * (1 - k[..., None])) / np.maximum(k[..., None], 1e-3), 0, 255)
            a[..., 3] = k * 255
            alpha = a[..., 3]
    vis = a[alpha > 128][:, :3]
    lum = (0.299 * vis[:, 0] + 0.587 * vis[:, 1] + 0.114 * vis[:, 2]) / 255 if len(vis) else np.array([1])
    light = float(np.mean(lum > 0.8))
    dark_px = vis[lum < 0.45] if len(vis) else vis
    brand_dark = tuple(int(v) for v in np.median(dark_px, 0)) if len(dark_px) > 50 else None
    dark = float(np.mean(lum < 0.45))
    sat = (vis.max(1) - vis.min(1)) if len(vis) else np.array([0])
    mono = float(np.mean(sat > 60)) < 0.05 or (len(dark_px) > 50 and float(np.std(dark_px, 0).mean()) < 18 and light < 0.1)
    ys, xs = np.where(alpha > 20)
    im2 = Image.fromarray(a.astype(np.uint8), 'RGBA').crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    return im2, {'width': im2.width, 'height': im2.height, 'light_share': round(light, 2), 'dark_share': round(dark, 2),
                 'mono': bool(mono), 'brand_dark': brand_dark}


def hex_rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source'); ap.add_argument('--name'); ap.add_argument('--set', default='mine')
    ap.add_argument('--style', default='auto', choices=['auto', 'plain', 'badge', 'reverse'])
    ap.add_argument('--badge-color'); ap.add_argument('--tilt', type=float, default=-6)
    o = ap.parse_args()

    if re.match(r'https?://', o.source):
        im, src, kind = best_logo(o.source)
        name = o.name or urllib.parse.urlparse(o.source).netloc.replace('www.', '').split('.')[0]
    else:
        data = open(o.source, 'rb').read(); im, kind = to_image(data, '', o.source)[0], 'file'; src = o.source
        name = o.name or os.path.splitext(os.path.basename(o.source))[0]
    name = re.sub(r'[^a-z0-9-]+', '-', name.lower()).strip('-') + '-logo'

    logo, info = analyse(im)
    warnings = []
    if kind != 'inline-svg' and not str(src).lower().split('?')[0].endswith('.svg') and max(logo.width, logo.height) < MIN_PX:
        warnings.append(f'Logo is only {logo.width}x{logo.height}px and will look soft. Ask for a PNG at least {MIN_PX}px wide or an SVG.')
    if kind in ('icon', 'apple-touch-icon', 'og:image'):
        warnings.append(f'No logo marked on the page; used the site {kind}. Confirm it is the right mark.')

    style = o.style
    wide = logo.width / logo.height > 3
    if info['light_share'] > 0.3 and info['dark_share'] > 0.3:
        warnings.append('Logo mixes light and dark parts, so part of it may vanish on any one badge colour. '
                        'Check the preview, or ask for a one-colour or reversed version.')
    if style == 'auto':
        if info['light_share'] > 0.3: style = 'badge'
        elif wide: style = 'reverse'   # thin wide wordmark: LinkedIn's border would wrap each letter
        else: style = 'plain'
    if style == 'reverse' and not info['mono']:
        style = 'badge'; warnings.append('Wide multi-colour wordmark: placed on a badge as-is. A reversed (white) version would read better.')
    if style == 'reverse':   # one-colour dark logo: knock it out to white on its own brand colour
        a = np.array(logo); a[..., :3] = 255
        # thin hairline serifs vanish at card size, so thicken strokes a touch
        import cv2
        r = max(1, round(logo.height * 0.006))
        a[..., 3] = cv2.dilate(a[..., 3], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
        logo = Image.fromarray(a, 'RGBA'); style = 'badge'
        info['reversed'] = True
    color = hex_rgb(o.badge_color) if o.badge_color else (info['brand_dark'] or (22, 27, 46))
    if style == 'badge' and sum(color) > 450: color = (22, 27, 46)

    big = logo.resize((1200, max(1, int(logo.height * 1200 / logo.width))), Image.LANCZOS) if logo.width >= logo.height \
        else logo.resize((max(1, int(logo.width * 1000 / logo.height)), 1000), Image.LANCZOS)
    os.makedirs(build.RAW, exist_ok=True)
    if style == 'badge':
        pad = int(min(big.width, big.height) * 0.28)
        W, H = big.width + 2 * pad, big.height + 2 * pad
        card = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(card).rounded_rectangle((0, 0, W - 1, H - 1), int(min(W, H) * 0.18), fill=color + (255,))
        card.alpha_composite(big, (pad, pad)); build.place(card, o.tilt, name)
    else:
        build.place(big, o.tilt, name)

    folder = f'{build.OUT}/{o.set}'
    for sub in build.FINISHES: os.makedirs(f'{folder}/{sub}', exist_ok=True)
    build.export(name, folder, color)
    build.contact_sheet(folder, [name], f'{folder}/{name}-preview.png')
    print(json.dumps({'name': name, 'source': str(src), 'found_as': kind, 'treatment': style,
                      'badge_color': '#%02x%02x%02x' % color, **info, 'warnings': warnings,
                      'files': {f: f'{folder}/{f}/{name}.png' for f in build.FINISHES}}, indent=2, default=str))


if __name__ == '__main__':
    main()

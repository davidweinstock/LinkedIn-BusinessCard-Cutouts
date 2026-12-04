"""Preview the back of a LinkedIn business card with stickers placed on it.

Usage:
  python3 scripts/card_preview.py --color #0b3a6e --out card.png <sticker> [<sticker> ...]

<sticker> is a sticker name in build/raw/ (e.g. phone-screen) or a path to a transparent PNG.
Up to four stickers go in the corners, like LinkedIn's own example. LinkedIn's white cut-out
border is simulated, so the preview matches what the app shows after upload.
"""
import argparse, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

CARD_W, CARD_H, RADIUS = 1700, 1060, 70          # same ratio as the in-app card
SLOTS = [(0.20, 0.27), (0.80, 0.27), (0.20, 0.73), (0.80, 0.73)]


def linkedin_border(im, width=28):
    a = (np.array(im)[:, :, 3] > 20).astype(np.uint8) * 255
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, build.disk(30))
    cs, _ = cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros_like(a); cv2.drawContours(filled, cs, -1, 255, -1)
    border = cv2.GaussianBlur(cv2.dilate(filled, build.disk(width)), (0, 0), 4) > 127
    out = np.zeros((*a.shape, 4), np.uint8); out[border] = (255, 255, 255, 255)
    o = Image.fromarray(out, 'RGBA'); o.alpha_composite(im)
    return build.art_of(o)


def load(s):
    path = s if os.path.exists(s) else f'{build.RAW}/{s}.png'
    return Image.open(path).convert('RGBA')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stickers', nargs='+'); ap.add_argument('--color', default='#111111')
    ap.add_argument('--out', default='card-preview.png'); ap.add_argument('--size', type=float, default=0.40)
    o = ap.parse_args()
    col = tuple(int(o.color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
    card = Image.new('RGBA', (CARD_W, CARD_H), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle((0, 0, CARD_W - 1, CARD_H - 1), RADIUS, fill=col + (255,))
    for (fx, fy), s in zip(SLOTS, o.stickers[:4]):
        st = linkedin_border(load(s)); box = int(CARD_H * o.size)
        # size by area so wide stickers (wordmarks) aren't shrunk to a sliver
        k = min(box / np.sqrt(st.width * st.height), CARD_W * 0.42 / st.width); st = st.resize((int(st.width * k), int(st.height * k)), Image.LANCZOS)
        m = 50  # keep every sticker inside the card
        x = min(max(int(CARD_W * fx - st.width / 2), m), CARD_W - st.width - m)
        y = min(max(int(CARD_H * fy - st.height / 2), m), CARD_H - st.height - m)
        card.alpha_composite(st, (x, y))
    page = Image.new('RGBA', (CARD_W + 160, CARD_H + 160), (28, 30, 35, 255))
    page.alpha_composite(card, (80, 80)); page.convert('RGB').save(o.out); print(o.out)


if __name__ == '__main__':
    main()

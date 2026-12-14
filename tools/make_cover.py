#!/usr/bin/env python3
"""Compose a Muse-style book cover: photo background + gold Naskh title."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

ROOT = '/downloads/seven-chapters'
FONT_B = '/downloads/covers-src/fonts/Amiri-Bold.ttf'
FONT_R = '/downloads/covers-src/fonts/Amiri-Regular.ttf'
W, H = 1600, 2400
GOLD_HI = (246, 222, 154)
GOLD_LO = (176, 126, 44)
GOLD_LINE = (201, 164, 76)
IVORY = (243, 236, 220)

WORDS = {1: 'فصل واحد', 2: 'فصلان', 3: 'ثلاثة فصول', 4: 'أربعة فصول', 5: 'خمسة فصول',
         6: 'ستة فصول', 7: 'سبعة فصول', 8: 'ثمانية فصول', 9: 'تسعة فصول', 10: 'عشرة فصول'}


def cover_fit(im, w, h):
    r = max(w / im.width, h / im.height)
    im = im.resize((max(w, int(im.width * r + 0.5)), max(h, int(im.height * r + 0.5))), Image.LANCZOS)
    x = (im.width - w) // 2
    y = (im.height - h) // 3
    return im.crop((x, y, x + w, y + h))


def darken(im):
    im = ImageEnhance.Color(im).enhance(0.92)
    im = ImageEnhance.Contrast(im).enhance(1.10)
    im = ImageEnhance.Brightness(im).enhance(0.88)
    g = Image.new('L', (1, H))
    for y in range(H):
        t = y / (H - 1)
        if t < 0.34:                      # top: strong shade behind the title
            v = 150 + int(105 * (t / 0.34) ** 0.8)
        elif t > 0.66:                    # bottom: shade behind the name
            v = 128 + int(127 * ((1 - t) / 0.34) ** 0.9)
        else:
            v = 255
        g.putpixel((0, y), v)
    g = g.resize((W, H))
    black = Image.new('RGB', (W, H), (6, 5, 4))
    im = Image.composite(im, black, g)
    # bottom scrim: transparent -> 70% black, so the credit lines stay readable
    a = Image.new('L', (1, H))
    for y in range(H):
        t = y / (H - 1)
        if t < 0.46:
            v = 0
        elif t < 0.78:
            v = int(199 * ((t - 0.46) / 0.32) ** 1.25)
        else:
            v = 199
        a.putpixel((0, y), min(255, v))
    a = a.resize((W, H))
    shade = Image.new('RGB', (W, H), (4, 3, 2))
    return Image.composite(shade, im, a)


def measure(text, font):
    d = ImageDraw.Draw(Image.new('L', (4, 4)))
    return d.textbbox((0, 0), text, font=font, direction='rtl', language='ar')


def gold_block(lines, size, font_path=FONT_B):
    """Render one or more centered lines as a tight gold-gradient RGBA layer."""
    font = ImageFont.truetype(font_path, size)
    step = int(size * 1.18)
    boxes = [measure(l, font) for l in lines]
    wid = max(b[2] - b[0] for b in boxes)
    pad = int(size * 0.45)
    w = wid + pad * 2
    h = step * (len(lines) - 1) + max(b[3] - b[1] for b in boxes) + pad * 2
    mask = Image.new('L', (w, h), 0)
    dm = ImageDraw.Draw(mask)
    y = pad
    for l, b in zip(lines, boxes):
        lw = b[2] - b[0]
        dm.text(((w - lw) // 2 - b[0], y - b[1]), l, font=font, fill=255,
                direction='rtl', language='ar')
        y += step
    bbox = mask.getbbox()
    mask = mask.crop(bbox)
    grad = Image.new('RGB', mask.size)
    dg = ImageDraw.Draw(grad)
    for yy in range(mask.height):
        t = yy / max(1, mask.height - 1)
        dg.line([(0, yy), (mask.width, yy)], fill=tuple(
            int(GOLD_HI[i] + (GOLD_LO[i] - GOLD_HI[i]) * (t ** 0.85)) for i in range(3)))
    out = Image.new('RGBA', mask.size, (0, 0, 0, 0))
    out.paste(grad, (0, 0), mask)
    return out, mask


def layout_title(title, max_w):
    """Return (lines, size): one line if it fits, else two balanced lines."""
    for size in range(178, 116, -4):
        font = ImageFont.truetype(FONT_B, size)
        b = measure(title, font)
        if b[2] - b[0] <= max_w:
            return [title], size
    parts = title.split()
    best, bi = None, 1
    for i in range(1, len(parts)):
        a, c = ' '.join(parts[:i]), ' '.join(parts[i:])
        s = abs(len(a) - len(c))
        if best is None or s < best:
            best, bi = s, i
    lines = [' '.join(parts[:bi]), ' '.join(parts[bi:])]
    size = 150
    while size > 84:
        font = ImageFont.truetype(FONT_B, size)
        if all(measure(l, font)[2] - measure(l, font)[0] <= max_w for l in lines):
            return lines, size
        size -= 4
    return lines, 84


def frame(draw):
    m, gap = 58, 14
    draw.rectangle([m, m, W - m, H - m], outline=GOLD_LINE, width=3)
    draw.rectangle([m + gap, m + gap, W - m - gap, H - m - gap], outline=(150, 120, 58), width=2)
    # corner brackets
    L, T = 132, 8
    for cx, cy, dx, dy in ((m, m, 1, 1), (W - m, m, -1, 1), (m, H - m, 1, -1), (W - m, H - m, -1, -1)):
        draw.line([(cx, cy), (cx + dx * L, cy)], fill=GOLD_HI, width=T)
        draw.line([(cx, cy), (cx, cy + dy * L)], fill=GOLD_HI, width=T)


def stars(base, cy):
    d = ImageDraw.Draw(base)
    cx = W // 2
    for off, r in ((-92, 9), (0, 13), (92, 9)):
        x, y = cx + off, cy
        d.polygon([(x, y - r), (x + r * 0.42, y - r * 0.42), (x + r, y), (x + r * 0.42, y + r * 0.42),
                   (x, y + r), (x - r * 0.42, y + r * 0.42), (x - r, y), (x - r * 0.42, y - r * 0.42)],
                  fill=GOLD_HI)


def rule(base, cy, half=150):
    d = ImageDraw.Draw(base)
    cx = W // 2
    d.line([(cx - half, cy), (cx - 16, cy)], fill=GOLD_LINE, width=2)
    d.line([(cx + 16, cy), (cx + half, cy)], fill=GOLD_LINE, width=2)
    d.polygon([(cx, cy - 9), (cx + 9, cy), (cx, cy + 9), (cx - 9, cy)], fill=GOLD_HI)


def paste_glow(base, layer, mask, xy, glow=26, strength=0.55):
    dark = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    m = mask.filter(ImageFilter.GaussianBlur(glow))
    dark.paste(Image.new('RGB', layer.size, (4, 3, 2)), (0, 0), m.point(lambda v: int(v * strength)))
    base.alpha_composite(dark, xy)
    base.alpha_composite(layer, xy)


def build(slug, bg_path, out_path, title, genre, chapters, tagline=None):
    bg = darken(cover_fit(Image.open(bg_path).convert('RGB'), W, H))
    base = bg.convert('RGBA')
    frame(ImageDraw.Draw(base))

    lines, size = layout_title(title, W - 2 * 230)
    layer, mask = gold_block(lines, size)

    top = 430
    stars(base, top - 120)
    x = (W - layer.width) // 2
    paste_glow(base, layer, mask, (x, top), glow=30, strength=0.6)
    y_bottom = top + layer.height

    # soft dark band behind the rule + genre line so gold reads on any photo
    band = Image.new('L', (W, H), 0)
    db = ImageDraw.Draw(band)
    db.rectangle([120, y_bottom + 20, W - 120, y_bottom + 240], fill=110)
    band = band.filter(ImageFilter.GaussianBlur(55))
    bl = Image.new('RGBA', (W, H), (3, 2, 2, 0))
    bl.putalpha(band)
    base.alpha_composite(bl)

    rule(base, y_bottom + 70)
    gfont = ImageFont.truetype(FONT_R, 64)
    gd = ImageDraw.Draw(base)
    box = gd.textbbox((0, 0), genre, font=gfont, direction='rtl', language='ar')
    gd.text(((W - (box[2] - box[0])) // 2 - box[0], y_bottom + 104), genre, font=gfont,
            fill=(228, 198, 132), direction='rtl', language='ar')

    halo = Image.new('L', (W, H), 0)
    dh = ImageDraw.Draw(halo)
    dh.rectangle([0, H - 470, W, H - 150], fill=120)
    halo = halo.filter(ImageFilter.GaussianBlur(60))
    base.alpha_composite(Image.new('RGBA', (W, H), (4, 3, 2, 255)).point(lambda v: v), (0, 0)) if False else None
    darklayer = Image.new('RGBA', (W, H), (3, 2, 2, 0))
    darklayer.putalpha(halo)
    base.alpha_composite(darklayer)

    nfont = ImageFont.truetype(FONT_R, 64)
    nm = 'تأليف حمدي خالد'
    box = gd.textbbox((0, 0), nm, font=nfont, direction='rtl', language='ar')
    gd.text(((W - (box[2] - box[0])) // 2 - box[0], H - 372), nm, font=nfont,
            fill=IVORY, direction='rtl', language='ar')
    cfont = ImageFont.truetype(FONT_R, 56)
    ct = WORDS.get(chapters, '%d فصول' % chapters)
    box = gd.textbbox((0, 0), ct, font=cfont, direction='rtl', language='ar')
    gd.text(((W - (box[2] - box[0])) // 2 - box[0], H - 252), ct, font=cfont,
            fill=(233, 222, 198), direction='rtl', language='ar')

    out = base.convert('RGB')
    out.save(out_path, quality=95)
    return out


if __name__ == '__main__':
    d = json.load(open(os.path.join(ROOT, 'data/novels.json'), encoding='utf-8'))
    nov = {n['slug']: n for n in d['novels']}
    slug = sys.argv[1]
    bg = sys.argv[2]
    n = nov[slug]
    genre = 'رواية ' + (n.get('genre') or '')
    out = build(slug, bg, '/downloads/covers-src/%s-new.png' % slug, n['title'], genre,
                len(n.get('chapters', [])), n.get('tagline'))
    print('wrote /downloads/covers-src/%s-new.png' % slug, out.size)

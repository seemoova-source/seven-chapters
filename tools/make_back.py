#!/usr/bin/env python3
"""Compose a back cover (900x1350) in the house style from the front's background photo.

    python3 tools/make_back.py <slug>
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont

ROOT = '/downloads/seven-chapters'
FB = '/downloads/covers-src/fonts/Amiri-Bold.ttf'
FR = '/downloads/covers-src/fonts/Amiri-Regular.ttf'
GOLD = (214, 178, 106)
IVORY = (238, 230, 214)
W, H = 900, 1350


def wrap(draw, text, font, maxw):
    words = text.split()
    lines, cur = [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def build(slug, bg_path, out_path, title, genre, tagline):
    im = Image.open(bg_path).convert('RGB')
    r = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * r + 1), int(im.height * r + 1)), Image.LANCZOS)
    x = (im.width - W) // 2
    y = (im.height - H) // 2
    im = im.crop((x, y, x + W, y + H)).filter(ImageFilter.GaussianBlur(26))
    im = ImageEnhance.Brightness(im).enhance(0.30)
    im = ImageEnhance.Color(im).enhance(0.55)
    veil = Image.new('RGB', (W, H), (10, 9, 8))
    im = Image.blend(im, veil, 0.55)
    d = ImageDraw.Draw(im)
    ft = ImageFont.truetype(FB, 62)
    fg = ImageFont.truetype(FR, 30)
    fb = ImageFont.truetype(FR, 34)
    fa = ImageFont.truetype(FB, 34)
    # frame
    d.rectangle([46, 46, W - 46, H - 46], outline=(150, 120, 62), width=2)
    # title
    ty = 190
    for ln in wrap(d, title, ft, W - 220):
        d.text((W // 2, ty), ln, font=ft, fill=GOLD, anchor='ma', direction='rtl', language='ar')
        ty += 78
    ty += 14
    d.text((W // 2, ty), genre, font=fg, fill=IVORY, anchor='ma', direction='rtl', language='ar')
    ty += 60
    d.line([W // 2 - 90, ty, W // 2 + 90, ty], fill=GOLD, width=2)
    ty += 60
    for ln in wrap(d, tagline, fb, W - 240):
        d.text((W // 2, ty), ln, font=fb, fill=(226, 216, 198), anchor='ma', direction='rtl', language='ar')
        ty += 54
    d.text((W // 2, H - 210), 'تأليف', font=fg, fill=(196, 186, 168), anchor='ma', direction='rtl', language='ar')
    d.text((W // 2, H - 165), 'حمدي خالد', font=fa, fill=GOLD, anchor='ma', direction='rtl', language='ar')
    im.save(out_path, quality=88, method=6)
    print('back', out_path, os.path.getsize(out_path))


if __name__ == '__main__':
    slug = sys.argv[1]
    d = json.load(open(os.path.join(ROOT, 'data/novels.json'), encoding='utf-8'))
    n = {x['slug']: x for x in d['novels']}[slug]
    g = n.get('genre') or ''
    g = g if g.startswith('رواية ') else 'رواية ' + g
    build(slug, '/downloads/bg-%s.png' % slug, os.path.join(ROOT, 'covers/%s-back.webp' % slug),
          n['title'], g, n.get('tagline') or '')

import json, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = '/downloads/seven-chapters'
FB = '/downloads/covers-src/fonts/Amiri-Bold.ttf'
CW, CH = 380, 570
GAP, PAD, LAB = 12, 26, 46

slugs = sys.argv[1].split(',')
out = sys.argv[2]
d = json.load(open(os.path.join(ROOT, 'data/novels.json'), encoding='utf-8'))
nov = {n['slug']: n for n in d['novels']}

cols = 2
rows = (len(slugs) + cols - 1) // cols
pair_w = CW * 2 + 8
cell_w = pair_w + GAP * 2
cell_h = CH + LAB + GAP
W = cols * cell_w + GAP
H = rows * cell_h + GAP
sheet = Image.new('RGB', (W, H), (14, 13, 12))
dr = ImageDraw.Draw(sheet)
font = ImageFont.truetype(FB, 26)
small = ImageFont.truetype(FB, 20)

for i, s in enumerate(slugs):
    r, c = divmod(i, cols)
    x0 = GAP + c * cell_w + GAP // 2
    y0 = GAP + r * cell_h
    old = Image.open(os.path.join(ROOT, nov[s]['cover'])).convert('RGB').resize((CW, CH), Image.LANCZOS)
    new = Image.open('/downloads/covers-src/%s-new.png' % s).convert('RGB').resize((CW, CH), Image.LANCZOS)
    sheet.paste(old, (x0, y0))
    sheet.paste(new, (x0 + CW + 8, y0))
    t = nov[s]['title']
    dr.text((x0 + pair_w // 2, y0 + CH + 8), t, font=font, fill=(232, 214, 178), anchor='ma', direction='rtl', language='ar')
    dr.text((x0 + CW // 2, y0 + CH + 8), 'قديم', font=small, fill=(150, 140, 125), anchor='ma', direction='rtl', language='ar')
    dr.text((x0 + CW + 8 + CW // 2, y0 + CH + 8), 'جديد', font=small, fill=(210, 176, 110), anchor='ma', direction='rtl', language='ar')

sheet.save(out)
print('wrote', out, sheet.size)

#!/usr/bin/env python3
"""One round of cover work: compose, export, rebuild thumbs + share cards, grid.

    python3 tools/round.py 21-khetab,22-sheta,...
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_cover as mc
from PIL import Image

ROOT = mc.ROOT
slugs = sys.argv[1].split(',')
skip_grid = '--no-grid' in sys.argv

for s in slugs:
    bg = '/downloads/bg-%s.png' % s
    if not os.path.exists(bg):
        print('MISSING BG', s)
        continue
    d = mc.json.load(open(os.path.join(ROOT, 'data/novels.json'), encoding='utf-8'))
    n = {x['slug']: x for x in d['novels']}[s]
    g = n.get('genre') or ''
    g = g if g.startswith('رواية ') else 'رواية ' + g
    mc.build(s, bg, '/downloads/covers-src/%s-new.png' % s, n['title'],
             g, len(n.get('chapters', [])), n.get('tagline'))
    im = Image.open('/downloads/covers-src/%s-new.png' % s).resize((900, 1350), Image.LANCZOS)
    im.save(os.path.join(ROOT, 'covers/%s-front.webp' % s), quality=88, method=6)
    for w in (320, 480):
        p = os.path.join(ROOT, 'covers/thumbs/%s-%d.webp' % (s, w))
        if os.path.exists(p):
            os.remove(p)
    print('composed', s, os.path.getsize(os.path.join(ROOT, 'covers/%s-front.webp' % s)))

subprocess.run([sys.executable, os.path.join(ROOT, 'tools/make_thumbs.py')], check=True)
for s in slugs:
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools/make_share_cards.py'), '--slug', s],
                   check=True, stdout=subprocess.DEVNULL)
if not skip_grid:
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools/make_grid.py'), ','.join(slugs),
                    '/downloads/shots/grid-%s.png' % slugs[0]], check=True)
print('done')

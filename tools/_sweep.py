import glob, os, re, json, urllib.request, concurrent.futures

os.chdir('/downloads/seven-chapters')
BASE = 'https://seemoova-source.github.io/seven-chapters/'
pages = ['index.html']
for extra in ('about.html',):
    if os.path.exists(extra):
        pages.append(extra)
pages += sorted(os.path.relpath(p, '.') for p in glob.glob('n/*.html'))

withback, noback = [], []
for p in pages:
    if not p.startswith('n/'):
        continue
    html = open(p, encoding='utf-8').read()
    if re.search(r'back-cover|id="back"', html):
        withback.append(p)
    else:
        noback.append(p)

print('novel pages:', len(withback) + len(noback), '| with back:', len(withback), '| without:', len(noback))
print('without back pages:', noback)

def check(p):
    url = BASE + p
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return p, r.status
    except Exception as e:
        return p, 'ERR %s' % e

bad = []
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    for p, st in ex.map(check, pages):
        if st != 200:
            bad.append((p, st))
print('checked:', len(pages), '| not 200:', len(bad))
for b in bad:
    print('  ', b)

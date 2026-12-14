#!/usr/bin/env python3
"""Check structure and chapter word counts on public Seven Chapters URLs; read-only.
Usage: python seven-chapters-check.py https://seemoova-source.github.io/seven-chapters/n/FILE.html
Counts Arabic word tokens in prose; does not certify language, completeness of manuscript, or covers.
"""
import re, sys
from urllib.parse import urlsplit
from urllib.request import urlopen
from bs4 import BeautifulSoup

def words(text):
    return len(re.findall(r'[\u0621-\u064a]+',re.sub(r'[\u064b-\u065f\u0670ـ]','',text)))

def page(url):
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname!='seemoova-source.github.io' or not re.fullmatch(r'/seven-chapters/n/[a-z0-9-]+\.html',u.path):
        raise ValueError('Expected an observed Seven Chapters novel-page URL')
    with urlopen(url, timeout=12) as r:
        soup=BeautifulSoup(r.read(),'html.parser',from_encoding='utf-8')
    h=soup.select_one('h1.n-title'); print(h.get_text(' ',strip=True) if h else 'TITLE MISSING')
    bad=not h; headings=set()
    for i in range(1,8):
        el=soup.select_one(f'#ch{i}')
        hd=el.find('h2') if el else None
        heading=hd.get_text(' ',strip=True) if hd else ''
        n=sum(words(p.get_text(' ',strip=True)) for p in el.find_all('p',recursive=False)) if el else 0
        ok=bool(heading and heading not in headings and 1500<=n<=1800)
        print(f'{i}\t{n}\t{"OK" if ok else "CHECK"}\t{heading}')
        bad |= not ok; headings.add(heading)
    for label in ('closing','lesson'):
        el=soup.select_one('#'+label); ok=bool(el and any(words(p.get_text(' ',strip=True)) for p in el.find_all('p')))
        print(f'{label}\t{"OK" if ok else "CHECK"}'); bad |= not ok
    return not bad

if __name__=='__main__':
    if len(sys.argv)<2: sys.exit(__doc__)
    results=[]
    for url in sys.argv[1:]:
        try: results.append(page(url))
        except Exception as exc: print(f'UNVERIFIED: {exc}',file=sys.stderr); results.append(False)
    sys.exit(0 if all(results) else 1)

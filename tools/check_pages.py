#!/usr/bin/env python3
"""Check structure and chapter word counts on public Seven Chapters URLs; read-only.
Usage: python seven-chapters-check.py https://seemoova-source.github.io/seven-chapters/n/FILE.html
Counts Arabic word tokens in prose; does not certify language, completeness of manuscript, or covers.
Practical chapter range is 1450-1850 words. Pages built to an older standard are reported as
«مواصفة قديمة» and are not counted as failures: either no closing/lesson sections, or every
chapter under the floor (old novels written to a shorter chapter length).
"""
import re, sys
from urllib.parse import urlsplit
from urllib.request import urlopen
from bs4 import BeautifulSoup

LO, HI = 1450, 1850

def words(text):
    return len(re.findall(r'[\u0621-\u064a]+',re.sub(r'[\u064b-\u065f\u0670ـ]','',text)))

def _empty(el):
    return not el or not any(words(p.get_text(' ',strip=True)) for p in el.find_all('p'))

def page(url):
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname!='seemoova-source.github.io' or not re.fullmatch(r'/seven-chapters/n/[a-z0-9-]+\.html',u.path):
        raise ValueError('Expected an observed Seven Chapters novel-page URL')
    with urlopen(url, timeout=12) as r:
        soup=BeautifulSoup(r.read(),'html.parser',from_encoding='utf-8')
    h=soup.select_one('h1.n-title'); print(h.get_text(' ',strip=True) if h else 'TITLE MISSING')
    bad=not h
    els={label:soup.select_one('#'+label) for label in ('closing','lesson')}
    no_sections=all(_empty(v) for v in els.values())
    chs=[]
    for i in range(1,8):
        el=soup.select_one(f'#ch{i}')
        hd=el.find('h2') if el else None
        heading=hd.get_text(' ',strip=True) if hd else ''
        n=sum(words(p.get_text(' ',strip=True)) for p in el.find_all('p',recursive=False)) if el else 0
        chs.append((i,n,heading))
    nums=sorted(n for _,n,_ in chs)
    median=nums[len(nums)//2] if nums else 0
    old_spec=no_sections or (median<LO and (max(nums) if nums else 0)<=HI)
    if old_spec:
        print('spec\tمواصفة قديمة (٧ فصول + نهاية، مفيش خاتمة ودرس) — الفصول مش بتتحاسب')
    headings=set()
    for i,n,heading in chs:
        ok=bool(heading and heading not in headings and (old_spec or LO<=n<=HI))
        status='OK' if ok else ('قديم' if old_spec and heading else 'CHECK')
        print(f'{i}\t{n}\t{status}\t{heading}')
        bad |= status=='CHECK'; headings.add(heading)
    if not no_sections:
        for label in ('closing','lesson'):
            el=els[label]
            if el is None:
                print(f'{label}\tمش موجود في الصفحة'); continue
            ok=not _empty(el)
            print(f'{label}\t{"OK" if ok else "CHECK"}'); bad |= not ok
    return not bad

if __name__=='__main__':
    if len(sys.argv)<2: sys.exit(__doc__)
    results=[]
    for url in sys.argv[1:]:
        try: results.append(page(url))
        except Exception as exc: print(f'UNVERIFIED: {exc}',file=sys.stderr); results.append(False)
    sys.exit(0 if all(results) else 1)

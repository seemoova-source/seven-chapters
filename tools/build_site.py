#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني موقع «رواية الـ٧ فصول» من data/novels.json.

  python3 tools/build_site.py

يكتب: index.html، n/<slug>.html، genres.html، about.html، suggest.html، 404.html،
sitemap.xml، robots.txt، manifest.webmanifest، sw.js، qr/<slug>.svg، assets/icon.svg
"""
import json, os, re, html, shutil
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "novels.json")
BASE_URL = "https://seemoova-source.github.io/seven-chapters"
ALL_SLUGS = []  # سلاجات كل الروايات، بتتحقن في الصفحات لزر «رواية عشوائية»
TOPICS_PATH = os.path.join(ROOT, "data", "topics.json")
try:
    TOPICS = json.load(open(TOPICS_PATH, encoding="utf-8"))
except Exception:
    TOPICS = {}
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='12' fill='%230a0908'/%3E"
           "%3Ctext x='32' y='46' font-size='34' text-anchor='middle' fill='%23c9a44c'%3E%E2%9C%A6%3C/text%3E%3C/svg%3E")
ORNAMENT = "✦ ✦ ✦"
SITE_TITLE = "رواية الـ٧ فصول"


def esc(t):
    return html.escape(t or "", quote=False)


def is_dlg(t):
    s = t.strip()
    return s.startswith("«") or s.startswith("–") or s.startswith("—") or s.startswith("- ")


def ar_digits(n):
    return str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


UNITS = ["", "واحدة", "اثنتان", "ثلاث", "أربع", "خمس", "ست", "سبع", "ثمان", "تسع"]
TEENS = {11: "إحدى عشرة", 12: "اثنتا عشرة", 13: "ثلاث عشرة", 14: "أربع عشرة", 15: "خمس عشرة",
         16: "ست عشرة", 17: "سبع عشرة", 18: "ثماني عشرة", 19: "تسع عشرة"}
TENS = {20: "عشرون", 30: "ثلاثون", 40: "أربعون", 50: "خمسون", 60: "ستون", 70: "سبعون",
        80: "ثمانون", 90: "تسعون"}


def ar_words(n):
    if n == 10:
        return "عشر"
    if n < 10:
        return UNITS[n] if n else "صفر"
    if n < 20:
        return TEENS[n]
    if n < 100:
        t, u = (n // 10) * 10, n % 10
        return TENS[t] if not u else "%s و%s" % (UNITS[u], TENS[t])
    return ar_digits(n)


def chapter_range(novels):
    """«سبعة فصول» أو «من سبعة إلى ثمانية فصول» حسب الفصول الفعلية."""
    cs = [len(n.get("chapters") or []) for n in novels if n.get("chapters")]
    if not cs:
        return "سبعة فصول"
    lo, hi = min(cs), max(cs)
    if lo == hi:
        return "%s فصول" % ar_words(lo)
    return "من %s إلى %s فصول" % (ar_words(lo), ar_words(hi))


def count_phrase(n, one, two, few, many):
    if n == 1:
        return one
    if n == 2:
        return two
    if 3 <= n <= 10:
        return few % ar_digits(n)
    return many % ar_digits(n)


def novel_count(n):
    if n == 1:
        return "رواية واحدة"
    if n == 2:
        return "روايتان"
    if 3 <= n <= 10:
        return "%s روايات" % ar_words(n)
    return "%s رواية" % ar_words(n)


def chapter_count(n):
    return count_phrase(n, "فصل واحد", "فصلان", "%s فصول", "%s فصلًا")


def genre_name(g):
    g = (g or "").strip()
    if not g:
        return ""
    return g if g.startswith("رواية") else "رواية " + g


def genre_label(novel):
    g = (novel.get("genre") or "").strip()
    if not g:
        return ""
    return g if g.startswith("رواية") else "رواية " + g


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load():
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def read_chapter(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return [ln.rstrip("\n") for ln in f if ln.strip()]


def ar_norm(s):
    s = re.sub(r"[\u064b-\u0652\u0670\u0640]", "", s or "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ئ", "ي"), ("ؤ", "و"), ("ة", "ه")):
        s = s.replace(a, b)
    s = re.sub(r"[^\u0621-\u064a0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_QUOTE_CH = {}


def quote_chapter(novel):
    """مكان الاقتباس في الرواية (chN أو closing/lesson) عشان اللينك يودّي على الجملة نفسها."""
    key = (novel.get("slug"), novel.get("quote"))
    if key in _QUOTE_CH:
        return _QUOTE_CH[key]
    _QUOTE_CH[key] = ""
    res = _quote_chapter(novel)
    _QUOTE_CH[key] = res
    return res


def _quote_chapter(novel):
    q = ar_norm(novel.get("quote"))
    if not q:
        return ""
    for i, c in enumerate(novel.get("chapters") or []):
        f = c.get("file")
        if not f or not os.path.exists(os.path.join(ROOT, f)):
            continue
        if q in ar_norm(" ".join(read_chapter(f))):
            return "ch%d" % (i + 1)
    for key in ("closing", "lesson"):
        c = novel.get(key) or {}
        f = c.get("file")
        if f and os.path.exists(os.path.join(ROOT, f)) and q in ar_norm(" ".join(read_chapter(f))):
            return key
    return ""


def cover_path(novel):
    c = novel.get("cover") or ""
    if not c:
        return None
    stem = os.path.splitext(c)[0]
    for cand in (stem + ".webp", c, stem + ".png", stem + ".jpg"):
        if os.path.exists(os.path.join(ROOT, cand)):
            return cand
    return None


def og_cover(novel):
    """صورة المشاركة: png/jpg لأن واتساب وفيسبوك ما بيحبوش webp."""
    c = novel.get("cover") or ""
    stem = os.path.splitext(c)[0]
    for cand in (stem + ".png", stem + ".jpg", stem + ".webp", c):
        if cand and os.path.exists(os.path.join(ROOT, cand)):
            return cand
    return None


def has_cover(novel):
    return cover_path(novel) is not None


def thumb_path(novel, w):
    rel = "covers/thumbs/%s-%d.webp" % (novel["slug"], w)
    return rel if os.path.exists(os.path.join(ROOT, rel)) else None


def cover_block(novel, prefix="", cls="", eager=False, vt=False, sizes=None):
    vt_attr = ' style="view-transition-name:vt-%s"' % novel["slug"] if vt else ""
    if has_cover(novel):
        full = cover_path(novel)
        t320, t480 = thumb_path(novel, 320), thumb_path(novel, 480)
        if t320 and t480:
            srcset = "%s%s 320w, %s%s 480w, %s%s 900w" % (prefix, t320, prefix, t480, prefix, full)
            return ('<div class="cover %s"%s><img src="%s%s" srcset="%s" '
                    'sizes="%s" width="900" height="1350" '
                    'alt="غلاف رواية %s" loading="%s" decoding="async"%s></div>'
                    % (cls, vt_attr, prefix, t480, srcset,
                       sizes or "(max-width: 620px) 44vw, 220px", esc(novel["title"]),
                       "eager" if eager else "lazy",
                       ' fetchpriority="high"' if eager else ""))
        return ('<div class="cover %s"%s><img src="%s%s" alt="غلاف رواية %s" loading="%s" decoding="async"></div>'
                % (cls, vt_attr, prefix, full, esc(novel["title"]),
                   "eager" if eager else "lazy"))
    return ('<div class="cover ph %s"%s role="img" aria-label="غلاف رواية %s">'
            '<div class="ph-in"><span class="orn">✦</span><span class="ph-title">%s</span></div></div>'
            % (cls, vt_attr, esc(novel["title"]), esc(novel["title"])))


def display_order(novels):
    return sorted(novels, key=lambda n: (n.get("added", ""), n.get("order", 0)), reverse=True)


# ---------------------------------------------------------------- chrome

NAV = [("index.html", "الرئيسية", "home"), ("genres.html", "الأنواع", "genres"),
       ("quotes.html", "اقتباسات", "quotes"), ("lessons.html", "الدروس", "lessons"), ("map.html", "الخريطة", "map"),
       ("index.html#shelf", "كل الروايات", ""), ("time.html", "على قد وقتك", "time"),
       ("stats.html", "الأرقام", "stats"),
       ("my.html", "مكتبتي", "my"),
       ("about.html", "عن الكاتب", "about"),
       ("suggest.html", "اقترح فكرة", "suggest")]


def topbar(prefix, active=""):
    links = "".join('<a href="%s%s"%s>%s</a>'
                    % (prefix, href, ' class="on"' if key and key == active else "", esc(label))
                    for href, label, key in NAV)
    return """<header class="topbar">
  <a class="brand" href="%(p)sindex.html">%(site)s</a>
  <nav class="nav" aria-label="التنقل الرئيسي">%(links)s</nav>
  <button class="icon-btn rnd-btn" type="button" data-random data-prefix="%(p)s" aria-label="رواية عشوائية" title="رواية عشوائية">رواية عشوائية <span aria-hidden="true">✦</span></button>
  <button class="icon-btn theme-btn" type="button" aria-label="الوضع الليلي أو النهاري" title="الوضع الليلي/النهاري">☾</button>
</header>""" % {"p": prefix, "site": SITE_TITLE, "links": links}


JOINFIX_RE = re.compile(r"[صض]و")


def joinfix(body):
    """خط عريف رقعة بيفصل الصاد/الضاد عن الواو اللي بعدها (فصول، صوت، صور، وضوء).
    بنلفّ العنوان اللي فيه الحالة دي لوحده في span بخط أميري، والباقي يفضل عريف رقعة."""
    def sub(m):
        tag, attrs, inner = m.group(1), m.group(2) or "", m.group(3)
        if "<" in inner or "jf" in attrs or not JOINFIX_RE.search(inner):
            return m.group(0)
        return '<h%s%s><span class="jf">%s</span></h%s>' % (tag, attrs, inner, tag)
    body = re.sub(r"<h([123])((?:\s[^>]*)?)>([^<]+)</h\1>", sub, body)
    # سطر «٧ فصول» الصغير تحت كل كارت بيستخدم نفس الخط الزخرفي
    return re.sub(r'<span class="meta">([^<]*[صض]و[^<]*)</span>',
                  r'<span class="meta"><span class="jf">\1</span></span>', body)


def page(title, desc, body, prefix="", active="", og_image=None, canonical=None, extra_head="", body_class="", overlay="", og_type="website", og_w=2160, og_h=2700):
    body = joinfix(body)
    og = ""
    if og_image:
        og = ('<meta property="og:image" content="%s/%s">\n'
              '<meta property="og:image:width" content="%d">\n'
              '<meta property="og:image:height" content="%d">\n'
              '<meta property="og:image:alt" content="%s">\n'
              % (BASE_URL, og_image, og_w, og_h, esc(title)))
    else:
        # الصفحات اللي مش رواية: كارت الموقع العام
        og = ('<meta property="og:image" content="%s/assets/og-site-v2.jpg">\n'
              '<meta property="og:image:width" content="1200">\n'
              '<meta property="og:image:height" content="630">\n'
              '<meta property="og:image:alt" content="رواية الـ٧ فصول — تأليف حمدي خالد">\n' % BASE_URL)
    can = '<link rel="canonical" href="%s/%s">\n' % (BASE_URL, canonical) if canonical else ""
    return """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>document.documentElement.className+=' js';try{var t=localStorage.getItem('sc-theme');if(t)document.documentElement.setAttribute('data-theme',t);var fs=localStorage.getItem('sc-font');if(fs)document.documentElement.style.setProperty('--reader-scale',fs);var sp=localStorage.getItem('sc-space');if(sp)document.documentElement.style.setProperty('--reader-space',sp);try{var wd=JSON.parse(localStorage.getItem('sc-wide')||'0');if(wd===1||wd==='1')document.documentElement.setAttribute('data-readwide','');}catch(e){}}catch(e){}</script>
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<meta name="theme-color" content="#0a0908">
<meta property="og:type" content="%(ogtype)s">
<meta property="og:locale" content="ar_EG">
<meta property="og:site_name" content="%(site)s">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
%(og)s%(can)s<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="%(fav)s">
<link rel="manifest" href="%(p)smanifest.webmanifest">
<link rel="alternate" type="application/rss+xml" title="%(site)s" href="%(base)s/feed.xml">
<link rel="apple-touch-icon" href="%(p)sassets/icon-192.png">
<link rel="preload" href="%(p)sassets/fonts/Amiri-arabic-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="%(p)sassets/fonts/ArefRuqaa-arabic-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="%(p)sassets/fonts.css">
<link rel="stylesheet" href="%(p)sassets/site.css">
%(extra)s</head>
<body class="%(body_class)s">
%(overlay)s
<a class="skip" href="#main">تخطّى إلى النص</a>
<div class="cursor-light" aria-hidden="true"></div>
<canvas id="stars" aria-hidden="true"></canvas>
%(topbar)s
<main class="wrap" id="main" tabindex="-1">
%(body)s
</main>
<nav class="totop-nav" aria-label="أدوات الصفحة"><a class="totop" href="#" aria-label="إلى الأعلى">↑</a></nav>
<script type="application/json" id="sc-novels">%(slugs)s</script>
<script src="%(p)sassets/site.js"></script>
</body>
</html>
""" % {"overlay": overlay, "title": esc(title), "desc": esc(desc), "og": og, "can": can, "fav": FAVICON,
       "p": prefix, "extra": extra_head, "topbar": topbar(prefix, active), "body": body,
       "site": SITE_TITLE, "body_class": body_class, "ogtype": og_type,
       "slugs": json.dumps(ALL_SLUGS, ensure_ascii=False), "base": BASE_URL}


def foot(prefix=""):
    rss = ('<a class="foot-rss" href="%sfeed.xml" type="application/rss+xml">تابع الجديد (RSS)</a>' % prefix)
    return ('<footer class="foot">' + rss +
            '<button class="act install" type="button" data-install hidden>أضف الموقع للشاشة الرئيسية</button>'
            '<span class="orn">✦</span>'
            '<nav class="foot-nav" aria-label="روابط الموقع">'
            '<a href="%sindex.html">الروايات</a>'
            '<a href="%sgenres.html">الأنواع</a>'
            '<a href="%stime.html">على قد وقتك</a>'
            '<a href="%slessons.html">الدروس</a>'
            '<a href="%sfind.html">بحث في النصوص</a>'
            '<a href="%sdownloads.html">نزّل EPUB</a>'
            '<a href="%sstats.html">الأرقام</a>'
            '<a href="%smy.html">مكتبتي</a>'
            '<a href="%sabout.html">عن الكاتب</a>'
            '<a href="%ssuggest.html">اقترح فكرة رواية</a>'
            '</nav>'
            '<p>%s — تأليف حمدي خالد</p>'
            '<p class="foot-x"><a href="https://seemoova-source.github.io/siraj-web/">اقرا في التطبيق</a> — كل الأعمال في مكتبة السراج، تتثبت على الشاشة وتشتغل من غير نت</p>'
            '<p class="foot-x"><a href="https://seemoova-source.github.io/hamdy-apps/">باقي أعمالي</a> — التطبيقات والمواقع</p>'
            '<p class="offline" id="offline-note" hidden>بتقرأ من غير نت — الروايات اللي فتحتها قبل كده شغالة.</p>'
            '</footer>' % (prefix, prefix, prefix, prefix, prefix, prefix, prefix, prefix, prefix, prefix, SITE_TITLE))


# ---------------------------------------------------------------- home

def card_html(n, idx):
    return ('<div class="card-wrap reveal" style="--i:%d" data-added="%s" data-order="%d" '
            'data-title="%s" data-genre="%s" data-slug="%s" data-topics="%s" data-min="%d">\n'
            '  <a class="card" href="n/%s.html">\n'
            '    %s\n'
            '    <h3>%s</h3>\n'
            '    <p class="genre">%s</p>\n'
            '    <p class="line">%s</p>\n'
            '    <span class="meta">%s</span>\n'
            '  </a>\n'
            '  <button class="fav-btn" type="button" data-fav="%s" aria-label="أضف للمفضلة" '
            'aria-pressed="false" title="المفضلة">☆</button>\n'
            '</div>' % (idx, n.get("added", ""), n.get("order", 0), esc(n["title"]),
                        esc((n.get("genre") or "").strip()), n["slug"],
                        esc(" ".join(TOPICS.get(n["slug"], []))), novel_minutes(n)[0], n["slug"],
                        cover_block(n, eager=idx < 4, vt=True), esc(n["title"]),
                        esc(genre_label(n)), esc(n.get("tagline", "")),
                        chapter_count(len(n["chapters"])), n["slug"]))


def week_pick(ordered):
    """رواية الأسبوع: اختيار ثابت طول الأسبوع، وبيتغيّر لوحده مع أول rebuild كل أسبوع."""
    import datetime as _dt
    iso = _dt.date.today().isocalendar()
    return ordered[(iso[0] * 7 + iso[1] * 3) % len(ordered)]



def asset_build_id():
    """بصمة قصيرة من ملفات الستايل والسكريبت: كاش الأوفلاين يتغيّر لوحده مع أي تعديل."""
    import hashlib
    h = hashlib.sha1()
    for rel in ("assets/site.css", "assets/site.js", "assets/fonts.css"):
        with open(os.path.join(ROOT, rel), "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:8]


def page_index(data):
    site = data["site"]
    novels = data["novels"]
    ordered = display_order(novels)
    cards = "\n".join(card_html(n, i) for i, n in enumerate(ordered))

    from collections import Counter
    gc = Counter((n.get("genre") or "").strip() for n in novels if (n.get("genre") or "").strip())
    genres = sorted(gc, key=lambda g: (-gc[g], g))
    tabs = ['<button type="button" class="on" data-genre="all">الكل <i>%s</i></button>' % ar_digits(len(novels))]
    # فلتر «بدأتها»: بيظهر بس لو القارئ فاتح رواية أو خلّصها، ومكانه جنب «الكل» عشان يتشاف
    tabs.append('<button type="button" data-genre="__read" hidden>بدأتها <i>▶</i></button>')
    # الأنواع ٦١ نوع، فشريط الفلتر بياخد أكبر ١٠ بس والباقي في صفحة الأنواع
    for g in genres[:10]:
        tabs.append('<button type="button" data-genre="%s">%s <i>%s</i></button>' % (esc(g), esc(genre_name(g)), ar_digits(gc[g])))
    tabs.append('<button type="button" data-genre="__fav">المفضلة <i>☆</i></button>')
    tabs.append('<a class="tab-more" href="genres.html">كل الأنواع <i>%s</i></a>' % ar_digits(len(genres)))
    tabs = "\n      ".join(tabs)

    latest = ordered[:4]
    latest_cards = "\n".join(
        '<a class="mini" href="n/%s.html">%s<span>%s</span></a>' % (n["slug"], cover_block(n), esc(n["title"]))
        for n in latest)

    wk = week_pick(ordered)
    wk_min = novel_minutes(wk)[0]
    if wk_min <= 50:
        wk_why = "قصيرة — تنقرأ في قعدة واحدة (%s دقيقة)." % ar_digits(wk_min)
    elif wk_min >= 65:
        wk_why = "من أطول الروايات — %s دقيقة على مهل، لو عايز حاجة تسكنك كام يوم." % ar_digits(wk_min)
    else:
        wk_why = "%s دقيقة — قعدة طويلة شوية وتخلصها في يوم." % ar_digits(wk_min)
    week_block = """  <section class="week-pick" aria-labelledby="wk-h">
    <p class="wk-k">رواية الأسبوع</p>
    <a class="wk-a" href="n/%(slug)s.html">
      %(cover)s
      <div class="wk-t">
        <h2 id="wk-h">%(title)s</h2>
        <p class="wk-m">%(genre)s · %(nch)s</p>
        <p class="wk-w">%(why)s</p>
      </div>
    </a>
    <p class="wk-more"><a href="time.html">شوف كل الروايات على قد وقتك ←</a></p>
  </section>

""" % {"slug": wk["slug"], "cover": cover_block(wk, sizes="86px"), "title": esc(wk["title"]),
       "genre": esc(genre_label(wk)), "nch": chapter_count(len(wk["chapters"])), "why": esc(wk_why)}

    dates = published_dates()
    newest = sorted([n for n in novels if dates.get(n["slug"])],
                    key=lambda n: (dates[n["slug"]], n.get("order", 0)), reverse=True)[:3]
    new_items = "\n".join(
        '<a class="new-item" href="n/%s.html">%s<span class="ni-t">%s</span>'
        '<span class="ni-d">%s</span></a>'
        % (n["slug"], cover_block(n, sizes="88px"), esc(n["title"]), ar_date(dates[n["slug"]]))
        for n in newest)
    new_strip = ("""  <section class="newstrip" aria-labelledby="new-h">
    <h2 id="new-h">جديد</h2>
    <div class="new-row">%s</div>
  </section>

""" % new_items) if newest else ""

    dq_pool = [{"s": n["slug"], "t": n["title"], "q": n["quote"], "c": quote_chapter(n)}
               for n in ordered if (n.get("quote") or "").strip()]
    dailyq = """  <section class="dq" id="dq" aria-labelledby="dq-h">
    <h2 id="dq-h">اقتباس النهارده</h2>
    <figure class="qcard" id="dq-card" hidden>
      <blockquote class="qtext" id="dq-text"></blockquote>
      <figcaption class="qmeta"><span class="qnovel" id="dq-title"></span>
        <span class="qacts"><a class="act" id="dq-link" href="index.html">اقرا الرواية</a>
        <button class="act" type="button" data-qsave="1">احفظ</button>
        <button class="act" type="button" id="dq-copy" data-qcopy="">انسخ الاقتباس</button>
        <button class="act" type="button" id="dq-img">صوّر الاقتباس</button></span>
      </figcaption>
    </figure>
  </section>

"""
    with open(os.path.join(ROOT, "assets", "dq.json"), "w", encoding="utf-8") as _f:
        json.dump(dq_pool, _f, ensure_ascii=False, separators=(",", ":"))

    body = new_strip + """  <header class="mast">
    <p class="kicker">تأليف %(author)s</p>
    <h1 class="site-title">%(site)s</h1>
    <p class="tag">%(intro)s</p>
    <div class="count" id="count">%(count)s</div>
    <div class="search">
      <input id="q" type="search" placeholder="ابحث بالاسم، بالنوع، أو بالموضوع…" aria-label="ابحث بالاسم، بالنوع، أو بالموضوع" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="sugg" aria-autocomplete="list">
      <ul class="sugg" id="sugg" role="listbox" aria-label="اقتراحات البحث" hidden></ul>
    </div>
    <p class="find-link"><a href="find.html">تدوّر جوه نصوص الروايات نفسها؟ البحث في النصوص كلها ←</a></p>
    <div class="hero-acts">
      <button class="act primary" id="random-btn" type="button">رواية عشوائية <span aria-hidden="true">✦</span></button>
      <a class="act resume-top" id="resume-top" href="#" hidden>
        <span class="rt-k">كمّل القراءة</span>
        <span class="rt-v" id="resume-top-v"></span>
      </a>
    </div>
  </header>


  <div class="rule"><i>✦</i></div>

  <section class="latest" aria-labelledby="latest-h">
    <h2 id="latest-h">أحدث الإضافات</h2>
    <div class="latest-row">%(latest)s</div>
  </section>

%(week)s%(dailyq)s  <section class="latest resume-home" id="resume-home" aria-labelledby="rh-h" hidden>
    <h2 id="rh-h">كمّل القراءة</h2>
    <div class="latest-row" id="resume-row"></div>
  </section>

  <section class="most-read" id="most-read" aria-labelledby="mr-h" hidden>
    <h2 id="mr-h">الأكثر قراءة عندك</h2>
    <ol class="mr-list" id="mr-list"></ol>
  </section>

  <div class="genres" role="group" aria-label="تصفية حسب النوع">
      %(tabs)s
  </div>

  <div class="sortbar" role="group" aria-label="ترتيب الروايات">
    <button type="button" data-sort="newest" class="on">الأحدث</button>
    <button type="button" data-sort="oldest">الأقدم</button>
    <button type="button" data-sort="alpha">أبجدي</button>
    <button type="button" data-sort="short">الأقصر</button>
    <button type="button" data-sort="long">الأطول</button>
  </div>

  <section class="notify reveal" id="notify">
    <div class="nt-txt">
      <h2>بلّغني بالجديد</h2>
      <p>خلاصة الموقع بتوصل كل رواية جديدة أول ما تنزل. حط اللينك في قارئ RSS أو بوت تليجرام.</p>
      <p class="nt-seen" id="nt-seen" hidden>اللي فاتك من آخر زيارة: <b id="nt-count"></b> <span id="nt-list"></span></p>
    </div>
    <div class="nt-act">
      <button class="act primary" type="button" data-feed-copy>انسخ لينك الخلاصة</button>
      <a class="act" href="feed.xml" target="_blank" rel="noopener">افتح الخلاصة</a>
    </div>
  </section>

  <p class="dl-cta"><a class="act" href="downloads.html">نزّل الروايات EPUB — كل رواية لوحدها أو الكتاب الجامع</a></p>
  <section class="shelf" id="shelf">
%(cards)s
  </section>
  <p class="nores" id="nores" hidden>لا توجد رواية مطابقة</p>

  %(foot)s
""" % {"author": esc(site["author"]), "site": esc(site["title"]), "intro": esc(site["intro"]),
       "count": esc(novel_count(len(novels))), "latest": latest_cards, "tabs": tabs, "week": week_block,
       "cards": cards, "foot": foot(""), "dailyq": dailyq}

    intro = ("""<div class="intro" id="intro" hidden aria-hidden="true">
  <div class="intro-in">
    <span class="intro-kicker">تأليف %s</span>
    <span class="intro-title">%s</span>
    <span class="intro-rule"></span>
  </div>
</div>""" % (esc(site["author"]), esc(site["title"])))
    return page("%s — تأليف %s" % (site["title"], site["author"]),
                site["intro"], body, prefix="", active="home",
                og_image=("assets/share/%s.jpg" % ordered[0]["slug"]) if ordered else None, canonical="index.html",
                extra_head='<script type="application/ld+json">%s</script>\n' % json.dumps({
                    "@context": "https://schema.org", "@type": "WebSite",
                    "name": site["title"], "alternateName": "رواية ال7 فصول",
                    "url": BASE_URL + "/", "inLanguage": "ar",
                    "description": site["intro"],
                    "author": {"@type": "Person", "name": site["author"], "url": BASE_URL + "/about.html"}},
                    ensure_ascii=False, separators=(",", ":")),
                overlay=intro)


# ---------------------------------------------------------------- novel


_MIN_CACHE = {}


def novel_minutes(novel):
    """(دقايق القراءة, عدد الكلمات) لرواية واحدة — محسوب مرة واحدة ومتخزّن."""
    slug = novel["slug"]
    if slug in _MIN_CACHE:
        return _MIN_CACHE[slug]
    w = 0
    for c in novel["chapters"]:
        w += len(" ".join(read_chapter(c["file"])).split())
    if novel.get("closing"):
        w += len(" ".join(read_chapter(novel["closing"]["file"])).split())
    if novel.get("lesson"):
        w += len(" ".join(read_chapter(novel["lesson"]["file"])).split())
    res = (max(1, round(w / 190)), w)
    _MIN_CACHE[slug] = res
    return res


def suggest_next(novel, novels, ordered):
    """قصة تانية من نفس النوع (أو الأقرب له) للاقتراح في آخر كل قصة."""
    others = [n for n in novels if n["slug"] != novel["slug"]]
    if not others:
        return None, ""
    genre = (novel.get("genre") or "").strip()
    def dist(n):
        return abs((n.get("order") or 0) - (novel.get("order") or 0))
    same = [n for n in others if (n.get("genre") or "").strip() == genre and genre]
    if same:
        return sorted(same, key=dist)[0], "same"
    words = set(w for w in genre.split() if len(w) > 2)
    near = [n for n in others if words & set((n.get("genre") or "").split())]
    if near:
        return sorted(near, key=dist)[0], "near"
    return sorted(others, key=dist)[0], "any"


def next_story_html(pick):
    if not pick:
        return ""
    return ('  <section class="next-story" aria-label="القصة اللي بعدها">\n'
            '    <p class="ns-k">القصة اللي بعدها</p>\n'
            '    <a class="ns-a" href="%s.html"><span class="ns-t">%s</span><span class="ns-g">%s</span></a>\n'
            '  </section>\n' % (pick["slug"], esc(pick["title"]), esc(genre_label(pick))))


GENERIC_TAGLINE = re.compile(r"^(تأليف\s+)?حمدي خالد\.?$")


def novel_desc(novel, site, chapters, words):
    """وصف حقيقي للرواية يظهر في البحث وعند المشاركة (مش «تأليف حمدي خالد» بس)."""
    tag = (novel.get("tagline") or "").strip()
    genre = (genre_label(novel) or "رواية قصيرة").strip()
    if tag and not GENERIC_TAGLINE.match(tag):
        return tag
    hook = ""
    for c in chapters:
        for para in read_chapter(c["file"]):
            t = para.strip()
            if len(t) < 40 or is_dlg(t) or t.startswith("الفصل"):
                continue
            hook = t
            break
        if hook:
            break
    if hook:
        if len(hook) > 130:
            cut = hook[:130]
            sp = cut.rfind(" ")
            hook = (cut[:sp] if sp > 60 else cut).rstrip("،,.") + "…"
        return "%s — %s من %s فصول، تأليف %s." % (hook, genre, ar_words(len(chapters)), site["author"])
    return "%s من %s فصول، تأليف %s." % (genre, ar_words(len(chapters)), site["author"])


def page_novel(novel, prev_n, next_n, site, pick=None):
    chapters = novel["chapters"]
    ded = "<br>".join(esc(d) for d in novel.get("dedication", []))
    def _mins(w):
        return max(1, round(w / 190))

    def _wcount(path):
        return len(" ".join(read_chapter(path)).split())

    ch_words = [_wcount(c["file"]) for c in chapters]
    words = sum(ch_words)
    if novel.get("lesson"):
        words += _wcount(novel["lesson"]["file"])
    minutes = max(1, round(words / 190))

    # دقايق القراءة جنب كل فصل في الفهرس: القارئ يعرف يختار على قد وقته
    toc_items = "\n".join(
        '<li><a href="#ch%d"><span class="toc-t">%s</span><span class="toc-m">%s د</span></a></li>'
        % (i + 1, esc(c["title"]), ar_digits(_mins(ch_words[i]))) for i, c in enumerate(chapters))
    if novel.get("closing"):
        toc_items += ('\n        <li><a href="#closing"><span class="toc-t">الخاتمة</span>'
                      '<span class="toc-m">%s د</span></a></li>'
                      % ar_digits(_mins(_wcount(novel["closing"]["file"]))))
    if novel.get("lesson"):
        toc_items += ('\n        <li><a href="#lesson"><span class="toc-t">%s</span>'
                      '<span class="toc-m">%s د</span></a></li>'
                      % (esc(novel["lesson"]["title"]), ar_digits(_mins(_wcount(novel["lesson"]["file"])))))

    secs = []
    for i, c in enumerate(chapters):
        ps = "\n".join('<p class="%s">%s</p>' % ("dlg" if is_dlg(p) else "", esc(p))
                       for p in read_chapter(c["file"]))
        nav = []
        if i > 0:
            nav.append('<a class="prev" href="#ch%d"><span>الفصل السابق</span><b>%s</b></a>'
                       % (i, esc(chapters[i - 1]["title"])))
        else:
            nav.append('<a class="off" href="#ch1" aria-hidden="true"><span>الفصل السابق</span><b>—</b></a>')
        if i + 1 < len(chapters):
            nav.append('<a class="next" href="#ch%d"><span>الفصل التالي</span><b>%s</b></a>'
                       % (i + 2, esc(chapters[i + 1]["title"])))
        elif novel.get("closing"):
            nav.append('<a class="next" href="#closing"><span>وبعد الفصول</span><b>الخاتمة</b></a>')
        elif novel.get("lesson"):
            nav.append('<a class="next" href="#lesson"><span>وبعد الفصول</span><b>%s</b></a>'
                       % esc(novel["lesson"]["title"]))
        else:
            nav.append('<a class="next off" href="#ch%d" aria-hidden="true"><span>الفصل التالي</span><b>—</b></a>' % (i + 1))
        sub = c.get("subtitle") or ""
        sub_html = '<p class="sub">%s</p>' % esc(sub) if sub else ""
        # الوقت الباقي في الرواية بعد الفصل ده: يساعد القارئ يقرر يكمّل دلوقتي ولا لأ
        rem = sum(ch_words[i + 1:])
        if novel.get("closing"):
            rem += _wcount(novel["closing"]["file"])
        if novel.get("lesson"):
            rem += _wcount(novel["lesson"]["file"])
        left_html = ('<p class="chap-left">فاضل حوالي %s د في الرواية</p>' % ar_digits(max(1, round(rem / 190)))
                     if rem > 0 else "")
        secs.append(
            '<section class="chap reveal" style="--i:0" id="ch%d" data-chapter="%d">\n'
            '<div class="h"><span>%s</span><h2>%s</h2>%s<em>%s</em>'
            '<button class="say" type="button" data-say="ch%d" aria-label="اسمع الفصل بصوت">اسمع الفصل</button>'
            '<button class="ch-link" type="button" data-chlink="ch%d" aria-label="انسخ لينك الفصل" title="لينك الفصل">لينك</button>'
            '<a class="ch-link ch-fix" href="https://wa.me/201003469020?text=%s" target="_blank" rel="noopener"'
            ' aria-label="بلّغ عن غلطة في الفصل" title="غلطة في النص؟">غلطة</a></div>\n%s\n'
            '<nav class="chapnav" aria-label="التنقل بعد فصل %s">%s</nav>\n%s</section>'
            % (i + 1, i + 1, esc(c.get("label", "")), esc(c["title"]), sub_html, ORNAMENT, i + 1, i + 1,
               quote("في «%s» — %s (%s): لقيت غلطة في النص: " % (novel["title"], c.get("label", ""), c["title"])),
               ps, esc(c["title"]), "".join(nav), left_html))
    secs = "\n\n".join(secs)

    if novel.get("closing"):
        cps = "\n".join('<p class="%s">%s</p>' % ("dlg" if is_dlg(p) else "", esc(p))
                        for p in read_chapter(novel["closing"]["file"]))
        cnav = '<a class="prev" href="#ch%d"><span>آخر فصل</span><b>%s</b></a>' % (
            len(chapters), esc(chapters[-1]["title"]))
        if novel.get("lesson"):
            cnav += '<a class="next" href="#lesson"><span>وبعدها</span><b>%s</b></a>' % esc(novel["lesson"]["title"])
        secs += ('\n\n<section class="chap closing reveal" id="closing">\n'
                 '<div class="h"><span>الخاتمة</span><h2>%s</h2><em>%s</em></div>\n%s\n'
                 '<nav class="chapnav" aria-label="التنقل بعد الخاتمة">%s</nav>\n</section>'
                 % (esc(novel["closing"]["title"]), ORNAMENT, cps, cnav))

    if novel.get("lesson"):
        lps = "\n".join('<p class="%s">%s</p>' % ("dlg" if is_dlg(p) else "", esc(p))
                        for p in read_chapter(novel["lesson"]["file"]))
        secs += ('\n\n<section class="chap lesson reveal" id="lesson">\n'
                 '<div class="h"><span>وبعد الفصول</span><h2>%s</h2><em>%s</em></div>\n%s\n</section>'
                 % (esc(novel["lesson"]["title"]), ORNAMENT, lps))

    back = novel.get("back") or ""
    if back and os.path.exists(os.path.join(ROOT, back)):
        secs += ('\n\n<section class="back-cover reveal" id="back">\n'
                 '<div class="h"><span>من الغلاف</span><h2>ظهر الغلاف</h2><em>%s</em></div>\n'
                 '<figure class="bc-fig"><img src="../%s" alt="ظهر غلاف رواية %s" width="900" height="1350" '
                 'loading="lazy" decoding="async"></figure>\n</section>' % (ORNAMENT, back, esc(novel["title"])))

    pager = ['<a class="mid" href="../index.html"><span>كل</span><b>الروايات</b></a>']
    if prev_n:
        pager.insert(0, '<a href="%s.html"><span>الرواية السابقة</span><b>%s</b></a>'
                     % (prev_n["slug"], esc(prev_n["title"])))
    if next_n:
        pager.append('<a href="%s.html"><span>الرواية التالية</span><b>%s</b></a>'
                     % (next_n["slug"], esc(next_n["title"])))

    end = novel.get("end") or ["تمت"]
    end_html = "".join('<p class="word">%s</p>' % esc(e) for e in end[:1])
    url = "%s/n/%s.html" % (BASE_URL, novel["slug"])
    hook = "«%s» — %s تُقرأ في %s دقيقة، تأليف %s" % (
        novel["title"], (genre_label(novel) or "رواية قصيرة"), ar_digits(minutes), site["author"])
    watext = quote(hook + "\n" + url)
    desc = novel_desc(novel, site, chapters, words)

    body = """  <article class="hero">
    %(cover)s
    <div class="hmeta">
      <h1 class="n-title">%(title)s</h1>
      <p class="ded">%(ded)s</p>
      <p class="by">تأليف %(author)s</p>
      %(qblock)s
      <div class="chips">
        <a class="chip" href="../index.html?genre=%(genre_q)s">%(genre)s</a>
        <span class="chip">%(nch)s</span>
        <span class="chip">%(words)s كلمة</span>
        <span class="chip">%(mins)s دقائق قراءة</span>
        %(place_chip)s
      </div>
      <div class="actions">
        <a class="act primary" href="#ch1">ابدأ القراءة</a>
        <button class="act fav-btn" type="button" data-fav="%(slug)s">☆ المفضلة</button>
        <button class="act" type="button" data-share data-sharetext="%(sharetext)s">مشاركة</button>
        <button class="act" type="button" data-card>كارت مشاركة</button>
        <button class="act" type="button" data-print>حفظ PDF</button>
        <a class="act" href="../epub/%(slug)s.epub" download>نزّل EPUB</a>
        <button class="act" type="button" data-done>تمت القراءة</button>
        <button class="act" type="button" data-find>دوّر في النص</button>
        <a class="act" href="../qr/%(slug)s.svg" target="_blank" rel="noopener">QR</a>
      </div>
      <div class="reader-tools">
        <span>حجم الخط</span>
        <button class="icon-btn" type="button" data-font="-">أ−</button>
        <button class="icon-btn" type="button" data-font="0">أ</button>
        <button class="icon-btn" type="button" data-font="+">أ+</button>
        <span>تباعد</span>
        <button class="icon-btn" type="button" data-space aria-label="تباعد الأسطر" title="تباعد الأسطر">↕</button>
        <span>عرض</span>
        <button class="icon-btn" type="button" data-wide aria-label="عرض الصفحة" title="عرض الصفحة">⇔</button>
        <span>سرعة الصوت</span>
        <button class="icon-btn" type="button" data-rate aria-label="سرعة القراءة الصوتية" title="سرعة القراءة الصوتية">١×</button>
        <button class="icon-btn" type="button" data-sayall aria-label="اسمع الرواية كلها" title="اسمع الرواية كلها">اسمع الرواية</button>
      </div>
    </div>
  </article>

  <div class="resume" id="resume" hidden>
    <span>فيه مكان وقفت عنده قبل كده.</span>
    <button type="button" class="act" id="resume-go">كمّل من حيث وقفت</button>
  </div>

  <div class="challenge" id="challenge" data-total="%(nch_raw)s" hidden aria-live="polite">
    <span class="ctx" id="ch-ctx"><span>الفصل</span><b id="ch-now">١</b><span>من</span><i id="ch-total">%(nch_ar)s</i></span>
    <span class="cdone" id="ch-done" hidden>خلّصت الرواية ✓</span>
    <span class="cbar" aria-hidden="true"><i id="ch-fill"></i></span>
  </div>

  <div class="cardmodal" id="cardmodal" hidden>
    <div class="cm-box" role="dialog" aria-modal="true" aria-label="كارت مشاركة الرواية">
      <button class="cm-x" type="button" data-card-close aria-label="إغلاق">✕</button>
      <img src="../assets/share/%(slug)s.jpg" alt="كارت مشاركة رواية %(title)s" width="1080" height="1350" loading="lazy" decoding="async">
      <div class="cm-actions">
        <button class="act primary" type="button" data-card-share>مشاركة الكارت</button>
        <a class="act" href="../assets/share/%(slug)s.jpg" download="%(slug)s-card.jpg">تنزيل الصورة</a>
        <a class="act" href="https://wa.me/?text=%(watext)s" target="_blank" rel="noopener">واتساب</a>
      </div>
    </div>
  </div>

  <nav class="toc-panel" id="toc" aria-label="الفهرس">
    <h2>الفهرس</h2>
    <div class="nfind">
      <input id="nfq" type="search" placeholder="دوّر جوه الرواية…" aria-label="ابحث داخل نص الرواية" autocomplete="off">
      <div class="nfind-res" id="nfres" hidden aria-live="polite"></div>
    </div>
    <ol class="toc-list">
%(toc)s
    </ol>
  </nav>

  <a class="toc-fab" id="toc-fab" href="#toc" aria-label="ارجع للفهرس">الفهرس</a>

%(secs)s

  <div class="endmark">
    <span class="orn">%(orn)s</span>
    %(end)s
    <p class="name">تأليف %(author)s</p>
  </div>

  <section class="fbx" aria-label="رأيك في الرواية">
    <p class="fbx-t">خلصت «%(title)s»؟ قول للكاتب رأيك في سطر، أو ابعتله فكرة رواية جديدة.</p>
    <div class="fbx-a">
      <a class="act" href="https://wa.me/201003469020?text=%(fbq)s" target="_blank" rel="noopener">رأيي على واتساب</a>
      <a class="act" href="../suggest.html">اقترح فكرة رواية</a>
      <button class="act" type="button" data-nshare="%(slug)s">شارك إنك خلّصتها</button>
    </div>
  </section>

  <nav class="pager" aria-label="التنقل بين الروايات">
    %(pager)s
  </nav>

%(nextstory)s

  <p class="print-url">%(printurl)s</p>
  %(foot)s
""" % {"cover": cover_block(novel, "../", "hero-cover", eager=True, vt=True, sizes="(max-width: 620px) 62vw, 320px"), "title": esc(novel["title"]),
       "ded": ded, "author": esc(site["author"]), "genre": esc(genre_label(novel)),
       "genre_q": quote((novel.get("genre") or "").strip()),
       "nch": chapter_count(len(chapters)) + (" وخاتمة" if novel.get("closing") else ""), "nch_raw": len(chapters), "nch_ar": ar_digits(len(chapters)), "words": ar_digits(words), "mins": ar_digits(minutes),
       "place_chip": (('<a class="chip chip-place" href="../map.html#gov-%s">أحداثها في %s</a>'
                       % (quote(novel["place"]), esc(novel["place"]))) if novel.get("place") else ""),
       "qblock": (('<figure class="qcard nquote"><blockquote class="qtext">%s</blockquote>'
                   '<figcaption class="qmeta"><span class="qnovel">%s</span>'
                   '<span class="qacts"><button class="act" type="button" data-qsave="1">احفظ</button>'
                   '<button class="act" type="button" data-qimg="1">صوّر</button>'
                   '<button class="act" type="button" data-qcopy="%s">انسخ الاقتباس</button>'
                   '</span></figcaption></figure>') % (esc(novel["quote"]), esc(novel["title"]), esc(novel["slug"]))
                  if novel.get("quote") else ""),
       "slug": novel["slug"], "watext": watext, "sharetext": esc(hook),
       "fbq": quote("قرأت «%s» على موقعك وحبيت أقول رأيي: " % novel["title"]),
       "slug": novel["slug"],
       "printurl": "%s — تأليف %s<br><bdi dir=\"ltr\">%s</bdi>" % (esc(site["title"]), esc(site["author"]), BASE_URL.replace("https://", "")), "toc": toc_items, "secs": secs, "orn": ORNAMENT, "end": end_html,
       "pager": "".join(pager), "nextstory": next_story_html(pick), "foot": foot("../")}

    ld = {
        "@context": "https://schema.org",
        "@type": "Book",
        "name": novel["title"],
        "author": {"@type": "Person", "name": site["author"], "url": BASE_URL + "/about.html"},
        "inLanguage": "ar",
        "url": url,
        "image": "%s/assets/share/%s.jpg" % (BASE_URL, novel["slug"]),
        "description": desc,
        "genre": (genre_label(novel) or "رواية قصيرة"),
        "wordCount": words,
        "datePublished": novel.get("added", ""),
        "bookFormat": "https://schema.org/EBook",
        "isPartOf": {"@type": "CollectionPage", "name": site["title"], "url": BASE_URL + "/"},
    }
    extra = ('<meta property="book:author" content="%s">\n'
             '<script type="application/ld+json">%s</script>\n'
             % (esc(site["author"]), json.dumps(ld, ensure_ascii=False, separators=(",", ":"))))
    return page("%s — %s" % (novel["title"], site["title"]), desc, body, prefix="../",
                active="", og_image="assets/share/%s.jpg" % novel["slug"], canonical="n/%s.html" % novel["slug"],
                extra_head=extra, body_class="novel-page", og_type="book")


# ---------------------------------------------------------------- genres

GENRE_ICONS = [
    ("تشويق", "⌕"), ("غموض", "◑"), ("تحقق", "⌕"), ("فانتازيا", "✧"), ("سحرية", "✵"),
    ("تاريخ", "⌛"), ("ديستوبيا", "◼"), ("مغامر", "⚓"), ("ساخر", "☺"), ("فني", "✎"),
    ("نفسي", "◐"), ("إنساني", "❥"), ("عائل", "⌂"), ("درام", "◈"), ("واقعي", "▣"),
    ("اجتماع", "✦"),
]


def genre_icon(g):
    for key, glyph in GENRE_ICONS:
        if key in (g or ""):
            return glyph
    return "✦"


GENRE_FAMILIES = [
    ("تشويق وجريمة", "⌕", ["تشويقية", "غموض", "غموض ريفي", "بوليسية", "بوليسية تاريخية", "جريمة",
                            "قضائية", "دراما قضائية"]),
    ("رعب ونفسي", "◑", ["رعب", "رعب هادئ", "رعب نفسي", "نفسية", "كوارث"]),
    ("خيال وفانتازيا", "✧", ["فانتازيا", "واقعية سحرية", "ديستوبيا", "خيال علمي", "خيال علمي قريب",
                             "مغامرة", "مغامرة علمية"]),
    ("دراما وحياة", "◈", ["درامية", "دراما موسيقية", "دراما طبية", "دراما عمالية", "دراما مدرسية",
                          "دراما فندقية", "دراما جبلية", "دراما تجارية", "دراما زراعية", "دراما اقتصادية",
                          "دراما إذاعية", "دراما شعبية", "مسرحية", "يوميات", "رسائلية", "تكوين",
                          "سيرة", "سيرة متخيلة", "فنية"]),
    ("عائلة ومجتمع", "⌂", ["اجتماعية", "عائلية", "إنسانية", "ريفية", "شعبية", "واقعية", "طعام"]),
    ("تاريخ وأسطورة", "⌛", ["تاريخية", "تاريخ بديل", "ملحمية", "فولكلورية"]),
    ("علم وفكر", "✎", ["علمية", "فكرية", "رياضية", "أكاديمية", "صناعية"]),
    ("كوميديا", "☺", ["ساخرة", "كوميديا سوداء"]),
    ("حب ورومانسية", "❥", ["رومانسية"]),
    ("أماكن ورحلات", "⚓", ["رحلات", "بحرية", "صحراوية", "حرب"]),
]


def fam_slug(name):
    for i, (fam, _icon, _gs) in enumerate(GENRE_FAMILIES):
        if fam == name:
            return "fam-%d" % (i + 1)
    return "fam-other"


FAM_JS = """<script>
(function () {
  var chips = [].slice.call(document.querySelectorAll('.fam-chip'));
  var secs = [].slice.call(document.querySelectorAll('.fam-sec'));
  if (!chips.length) return;
  chips.forEach(function (b) {
    b.addEventListener('click', function () {
      var f = b.getAttribute('data-fam');
      chips.forEach(function (x) { x.classList.toggle('on', x === b); });
      secs.forEach(function (s) {
        s.hidden = f !== 'all' && s.getAttribute('data-fam') !== f;
      });
    });
  });
})();
</script>"""


def page_genres(data):
    novels = data["novels"]
    from collections import Counter, defaultdict
    by = defaultdict(list)
    for n in display_order(novels):
        g = (n.get("genre") or "").strip()
        if g:
            by[g].append(n)
    order = sorted(by, key=lambda g: (-len(by[g]), g))

    def card(i, g):
        titles = " · ".join(esc(n["title"]) for n in by[g][:3])
        more = " و%s" % ar_words(len(by[g]) - 3) if len(by[g]) > 3 else ""
        return """<a class="genre-card reveal" style="--i:%d" href="index.html?genre=%s">
        <span class="g-icon" aria-hidden="true">%s</span>
        <span class="g-name">%s</span>
        <span class="g-count">%s</span>
        <span class="g-titles">%s%s</span>
      </a>""" % (i, esc(g), genre_icon(g), esc(genre_name(g)), novel_count(len(by[g])), titles, more)

    fam_of = {}
    for fam, icon, gs in GENRE_FAMILIES:
        for g in gs:
            fam_of[g] = fam

    chips = ['<button type="button" class="fam-chip on" data-fam="all">الكل <i>%s</i></button>'
             % ar_digits(len(novels))]
    sections = []
    idx = 0
    for fam, icon, gs in GENRE_FAMILIES:
        present = [g for g in order if fam_of.get(g) == fam]
        if not present:
            continue
        total = sum(len(by[g]) for g in present)
        chips.append('<button type="button" class="fam-chip" data-fam="%s">%s <i>%s</i></button>'
                     % (fam_slug(fam), esc(fam), ar_digits(total)))
        cards = []
        for g in present:
            cards.append(card(idx, g))
            idx += 1
        sections.append("""  <section class="fam-sec" data-fam="%s">
    <h2 class="fam-h"><span aria-hidden="true">%s</span> <a href="%s.html">%s</a> <em>%s · %s</em></h2>
    <div class="genre-grid">
      %s
    </div>
  </section>""" % (fam_slug(fam), icon, fam_slug(fam), esc(fam), novel_count(total), ar_words(len(present)),
                   "\n      ".join(cards)))

    # أي نوع لسه مش في عائلة (احتياطي — المفروض ميحصلش)
    rest = [g for g in order if g not in fam_of]
    if rest:
        sections.append("""  <section class="fam-sec" data-fam="fam-other">
    <h2 class="fam-h"><span aria-hidden="true">✦</span> أنواع تانية</h2>
    <div class="genre-grid">
      %s
    </div>
  </section>""" % "\n      ".join(card(idx + i, g) for i, g in enumerate(rest)))

    body = """  <header class="page-head">
    <p class="kicker">تصفح</p>
    <h1 class="page-title">الأنواع</h1>
    <p class="page-sub">%s في %s نوع، مجمّعين في %s عائلة. اضغط على عائلة تشوف أنواعها كلها، أو على أي نوع تشوف رواياته.</p>
  </header>
  <div class="fam-chips" role="group" aria-label="تصفية بالعائلة">
    %s
  </div>
%s
  %s
""" % (novel_count(len(novels)), ar_words(len(order)), ar_words(len(GENRE_FAMILIES)),
       "\n    ".join(chips), "\n".join(sections), FAM_JS + foot(""))
    return page("الأنواع — %s" % SITE_TITLE,
                "أنواع روايات حمدي خالد: " + "، ".join(order), body,
                active="genres", canonical="genres.html")


# ---------------------------------------------------------------- quotes

# ---------------------------------------------------------------- الخريطة

def _paths(rings):
    out = []
    for r in rings:
        out.append("M" + " L".join("%g,%g" % (x, y) for x, y in r) + " Z")
    return " ".join(out)


def page_map(data):
    geo = load_json(os.path.join(ROOT, "data", "egypt.json"))
    places = load_json(os.path.join(ROOT, "data", "places.json"))
    by_gov = places.get("by_gov", {})
    total = places.get("novels_total", len(data["novels"]))
    placed = places.get("novels_placed", 0)
    counts = {g: len(v) for g, v in by_gov.items()}

    def level(n):
        if n <= 0:
            return 0
        if n == 1:
            return 1
        if n <= 3:
            return 2
        return 3

    def centroid(ring):
        a = cx = cy = 0.0
        for i in range(len(ring)):
            x1, y1 = ring[i]
            x2, y2 = ring[(i + 1) % len(ring)]
            f = x1 * y2 - x2 * y1
            a += f
            cx += (x1 + x2) * f
            cy += (y1 + y2) * f
        if abs(a) < 1e-6:
            xs = [q[0] for q in ring]; ys = [q[1] for q in ring]
            return (sum(xs) / len(xs), sum(ys) / len(ys))
        a *= 0.5
        return (cx / (6 * a), cy / (6 * a))

    shapes, spots = [], []
    for g in geo["govs"]:
        ar = g["ar"]
        n = counts.get(ar, 0)
        shapes.append('<path class="gv g%d" d="%s" data-gov="%s"><title>%s%s</title></path>'
                      % (level(n), _paths(g["rings"]), esc(ar), esc(ar),
                         (" — %s رواية" % ar_digits(n)) if n else " — مفيش رواية بتذكرها"))
        if n:
            cx, cy = centroid(max(g["rings"], key=len))
            spots.append([ar, cx, cy, n])

    for i in range(len(spots)):
        for j in range(i):
            for _ in range(8):
                dx, dy = spots[i][1] - spots[j][1], spots[i][2] - spots[j][2]
                d = (dx * dx + dy * dy) ** 0.5
                if d >= 46:
                    break
                if d < 1:
                    dx, dy, d = 1.0, -1.0, 1.414
                spots[i][1] += dx / d * 16
                spots[i][2] += dy / d * 16

    pins = []
    for ar, cx, cy, n in spots:
        pins.append('<g class="pin lv%d" data-gov="%s" tabindex="0" role="button" aria-label="%s">'
                    '<circle cx="%.1f" cy="%.1f" r="23"></circle>'
                    '<text x="%.1f" y="%.1f">%s</text></g>'
                    % (level(n), esc(ar), esc(ar), cx, cy, cx, cy + 8, ar_digits(n)))

    order = sorted(by_gov.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    cards = []
    for gov, items in order:
        links = "".join('<li><a href="n/%s.html">%s</a><i>%s</i></li>'
                        % (esc(it["slug"]), esc(it["title"]),
                           ar_digits(it["hits"]) if it.get("hits") else "")
                        for it in items)
        cards.append('<article class="govcard" id="gov-%s"><h2>%s</h2><p class="gc-n">%s</p>'
                     '<ol class="gc-list">%s</ol></article>'
                     % (esc(gov), esc(gov),
                        count_phrase(len(items), "رواية واحدة", "روايتين", "%s روايات", "%s رواية"), links))

    opens = places.get("open", [])
    open_sec = ""
    if opens:
        lis = "".join('<li><a href="n/%s.html">%s</a></li>' % (esc(o["slug"]), esc(o["title"]))
                      for o in opens)
        open_sec = ('<section class="openspot" id="open">\n'
                    '  <h2>مكان مفتوح</h2>\n'
                    '  <p class="gc-n">%s — أحداثها مش متحددة بمحافظة معينة في النص نفسه.</p>\n'
                    '  <ul class="gc-list open-list">%s</ul>\n</section>'
                    % (count_phrase(len(opens), "رواية واحدة", "روايتين", "%s روايات", "%s رواية"), lis))

    body = """  <header class="page-head">
    <p class="kicker">الخريطة</p>
    <h1 class="page-title">مصر في الروايات</h1>
    <p class="page-sub">%(sub)s</p>
  </header>

  <div class="mapwrap">
    <figure class="egmap">
      <svg viewBox="0 0 %(w)g %(h)g" role="group" aria-label="خريطة مصر ومحافظاتها">
        <g class="govs">%(shapes)s</g>
        <g class="pins">%(pins)s</g>
      </svg>
      <figcaption><span class="fine">توزيع المحافظات ترجيح من أجواء كل رواية.</span>
        <span class="lic">%(lic)s</span></figcaption>
    </figure>

    <aside class="mapside">
      <p class="mapnote">كل رواية متعلّمة على المحافظة اللي بتحصل فيها.</p>
      <div class="maplegend">
        <span><i class="sw g1"></i>رواية واحدة</span>
        <span><i class="sw g2"></i>٢–٣ روايات</span>
        <span><i class="sw g3"></i>٤ روايات أو أكتر</span>
      </div>
    </aside>
  </div>

  <section class="govcards">%(cards)s</section>
  %(open_sec)s

  <script>
  (function(){
    var wrap = document.querySelector('.mapwrap');
    if (!wrap) return;
    function go(name){
      var el = document.getElementById('gov-' + name);
      if (!el) return;
      el.scrollIntoView({behavior: 'smooth', block: 'center'});
      el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
    }
    wrap.addEventListener('click', function(e){
      var t = e.target.closest ? e.target.closest('[data-gov]') : null;
      if (t) go(t.getAttribute('data-gov'));
    });
    wrap.addEventListener('keydown', function(e){
      if (e.key !== 'Enter' && e.key !== ' ') return;
      var t = e.target.closest ? e.target.closest('[data-gov]') : null;
      if (t) { e.preventDefault(); go(t.getAttribute('data-gov')); }
    });
  })();
  </script>""" % {
        "sub": "%s رواية على %s محافظة. دوس على المحافظة تشوف رواياتها."
               % (ar_digits(total), ar_digits(len(order))),
        "w": geo["w"], "h": geo["h"], "shapes": "".join(shapes), "pins": "".join(pins),
        "lic": esc(geo.get("license", "")),
        "open_sec": open_sec,
        "cards": "\n".join(cards),
    }
    return page("مصر في الروايات — %s" % SITE_TITLE,
                "خريطة مصر والمحافظات اللي الروايات بتذكر أماكن فيها.",
                body, active="map", canonical="map.html")



def page_quotes(data):
    novels = [n for n in display_order(data["novels"]) if (n.get("quote") or "").strip()]
    def anchor_of(n):
        a = quote_chapter(n)
        return ("#" + a) if a else ""
    cards = []
    for i, n in enumerate(novels):
        anc = anchor_of(n)
        cards.append("""<figure class="qcard reveal" style="--i:%d">
      <blockquote class="qtext">%s</blockquote>
      <figcaption class="qmeta">
        <a class="qnovel" href="n/%s.html%s">%s</a>
        <span class="qgenre">%s</span>
      </figcaption>
      <div class="qacts">
        <button class="act" type="button" data-qcard="%s" data-qtitle="%s">كارت المشاركة</button>
        <button class="act" type="button" data-qcopy="%s">انسخ الاقتباس</button>
        <a class="act" href="n/%s.html%s">%s</a>
      </div>
    </figure>""" % (i, esc(n["quote"]), n["slug"], anc, esc(n["title"]),
                    esc(genre_name(n.get("genre"))), n["slug"], esc(n["title"]), n["slug"], n["slug"], anc,
                    "اقرأ مكان الاقتباس" if anc else "اقرأ الرواية"))
    modal = """  <div class="cardmodal" id="cardmodal" hidden>
    <div class="cm-box" role="dialog" aria-modal="true" aria-label="كارت المشاركة">
      <button class="cm-x" type="button" data-card-close aria-label="إغلاق">✕</button>
      <img src="" alt="" width="1080" height="1350" loading="lazy" decoding="async">
      <div class="cm-actions">
        <button class="act primary" type="button" data-card-share>مشاركة الكارت</button>
        <a class="act" href="" data-card-dl download>تنزيل الصورة</a>
        <a class="act" href="" data-card-wa target="_blank" rel="noopener">واتساب</a>
      </div>
    </div>
  </div>"""
    body = """  <header class="page-head">
    <p class="kicker">من داخل الروايات</p>
    <h1 class="page-title">اقتباسات</h1>
    <p class="page-sub">%s، جملة من كل رواية بنصها. اضغط «كارت المشاركة» يطلع لك الكارت جاهز.</p>
  </header>

  <div class="find-wrap qfind">
    <input id="qq" type="search" placeholder="دوّر في الاقتباسات بكلمة أو باسم رواية…" autocomplete="off" spellcheck="false" aria-label="ابحث في الاقتباسات">
    <p class="find-stat" id="qstat" role="status" aria-live="polite">%s اقتباس</p>
  </div>

  <div class="qgrid" id="qgrid">
    %s
  </div>
  <p class="nores" id="qnone" hidden>مفيش اقتباس فيه الكلمة دي — جرّب كلمة أقصر.</p>
%s

  %s
""" % (novel_count(len(cards)), ar_digits(len(novels)), "\n    ".join(cards), modal, foot(""))
    return page("اقتباسات — %s" % SITE_TITLE,
                "اقتباسات من روايات %s، جملة من كل رواية بنصها." % data["site"]["author"],
                body, active="quotes", canonical="quotes.html")


# ---------------------------------------------------------------- about

def bio_blocks():
    """نص النبذة زي ما الكاتب بعتها بالحرف من data/bio.txt."""
    path = os.path.join(ROOT, "data", "bio.txt")
    if not os.path.exists(path):
        return None
    lines = [l.rstrip("\n") for l in open(path, encoding="utf-8")]
    blocks = {"name": "", "role": "", "paras": [], "ideas_title": "", "ideas": []}
    for raw in lines:
        t = raw.strip()
        if not t:
            continue
        if t.startswith("- "):
            blocks["ideas"].append(t[2:].strip())
            continue
        if not blocks["paras"] and not blocks["name"] and "—" in t:
            name, role = t.split("—", 1)
            blocks["name"], blocks["role"] = name.strip(), role.strip()
            continue
        if blocks["ideas"] and len(t) < 40 and t.endswith((":", "")) and not blocks["ideas_title"]:
            pass
        if t in ("أفكاره المحورية",):
            blocks["ideas_title"] = t
            continue
        blocks["paras"].append(t)
    return blocks


def page_about(data):
    site = data["site"]
    n = len(data["novels"])
    bb = bio_blocks()
    if bb and bb["paras"]:
        name = bb["name"] or "حمدي خالد"
        role = bb["role"]
        bio_html = "".join('<p class="bio">%s</p>' % esc(p) for p in bb["paras"])
        ideas = ""
        if bb["ideas"]:
            items = "".join("<li>%s</li>" % esc(i) for i in bb["ideas"])
            ideas = ('\n      <section class="ideas">\n'
                     '        <h2>%s</h2>\n'
                     '        <ul>%s</ul>\n'
                     '      </section>' % (esc(bb["ideas_title"] or "أفكاره المحورية"), items))
        role_html = '<p class="author-role">%s</p>' % esc(role) if role else ""
    else:
        name = site["author"]
        role_html = ""
        bio_html = ('<p class="bio">%s</p>' % esc(
            "روائي مصري، يكتب الرواية القصيرة منذ ٢٠١٢. يقدّم هنا %s، كل واحدة %s "
            "ونهاية مكتملة ودرس يخرج من الأحداث." % (novel_count(n), chapter_range(data["novels"]))))
        ideas = ""
    body = """  <header class="page-head">
    <p class="kicker">عن الكاتب</p>
    <h1 class="page-title">%(name)s</h1>
    %(role)s
  </header>

  <section class="author">
    <figure class="author-photo">
      <img src="assets/author.jpg" alt="صورة الكاتب %(name)s" width="640" height="800" loading="eager" decoding="async">
    </figure>
    <div class="author-text">
      %(bio)s
      <p class="author-links">
        <a class="act" href="index.html">كل الروايات</a>
        <a class="act" href="genres.html">حسب النوع</a>
      </p>
    </div>
  </section>
  %(ideas)s

  <section class="ideas tips">
    <h2>حاجات تستخدمها وانت بتقرا</h2>
    <ul>
      <li><b>حجم الخط والوضع الليلي:</b> من الأزرار اللي فوق النص في صفحة أي رواية — وتقدر توسّع العمود لو بتقرا من الكمبيوتر.</li>
      <li><b>«اسمع الفصل»:</b> يقرا الفصل بصوت، وتختار سرعته، وفيه «اسمع الرواية» للرواية كلها.</li>
      <li><b>«احفظ» على أي اقتباس:</b> بيتجمّع في «مكتبتي ← اقتباساتي» وترجع له في أي وقت.</li>
      <li><b>«صوّر»:</b> يعمل صورة للاقتباس بمقاس الستوري، تنزّلها أو تبعتها لصاحبك.</li>
      <li><b>«دوّر جوه الرواية»:</b> بحث في نص الرواية اللي بتقراها. وفي القائمة «بحث في النصوص» بيدوّر في الـ١٠٥ رواية كلها.</li>
      <li><b>«نزّل EPUB» و«حفظ PDF»:</b> عشان تقرا من غير نت أو تطبع.</li>
      <li><b>«كمّل من حيث وقفت»:</b> الموقع بيفتكر مكانك على نفس الجهاز، والفهرس بيعلّم الفصول اللي عدّيتها.</li>
      <li><b>على الكمبيوتر:</b> السهم ← للفصل اللي بعده، والسهم → للفصل اللي قبله.</li>
    </ul>
  </section>

  %(foot)s
""" % {"name": esc(name), "role": role_html, "bio": bio_html, "ideas": ideas, "foot": foot("")}
    return page("عن الكاتب — %s" % SITE_TITLE,
                "%s — %s، %s على الموقع." % (name, role or "كاتب", novel_count(n)),
                body, active="about", canonical="about.html")


# ---------------------------------------------------------------- الأرقام

def _num(n):
    """رقم عربي بفواصل آلاف: ١٬٠٩٧٬٤٨٧"""
    return "{:,}".format(int(n)).translate(str.maketrans("0123456789,", "٠١٢٣٤٥٦٧٨٩٬"))


def _iso_day(iso):
    import datetime as _d
    try:
        return _d.datetime.fromisoformat(iso)
    except Exception:
        return None


def time_card(n, idx, mins):
    return ('<div class="card-wrap reveal" style="--i:%d" data-genre="%s" data-min="%d">\n'
            '  <a class="card" href="n/%s.html">\n'
            '    %s\n'
            '    <h3>%s</h3>\n'
            '    <p class="genre">%s</p>\n'
            '    <span class="meta">%s دقيقة</span>\n'
            '  </a>\n'
            '</div>' % (idx, esc((n.get("genre") or "").strip()), mins, n["slug"], cover_block(n),
                        esc(n["title"]), esc(genre_label(n)), ar_digits(mins)))


def write_find_index(data):
    """فهرسين للبحث: عناوين الروايات والفصول (خفيف)، والنصوص كاملة (بيتحمّل عند الطلب)."""
    novels = data["novels"]
    heads, full = [], []
    for n in novels:
        hch, fch = [], []
        entries = [("ch%d" % (i + 1), c["title"], c["file"]) for i, c in enumerate(n["chapters"])]
        if n.get("closing"):
            entries.append(("closing", n["closing"]["title"], n["closing"]["file"]))
        if n.get("lesson"):
            entries.append(("lesson", n["lesson"]["title"], n["lesson"]["file"]))
        for cid, title, path in entries:
            hch.append([cid, title])
            paras = [p.strip() for p in read_chapter(path) if p.strip()]
            fch.append([cid, title, paras])
        heads.append([n["slug"], n["title"], hch])
        full.append([n["slug"], n["title"], fch])
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    with open(os.path.join(ROOT, "data", "find.json"), "w", encoding="utf-8") as f:
        json.dump({"novels": heads}, f, ensure_ascii=False, separators=(",", ":"))
    ft = os.path.join(ROOT, "data", "fulltext")
    os.makedirs(ft, exist_ok=True)
    for slug, title, chs in full:
        with open(os.path.join(ft, slug + ".json"), "w", encoding="utf-8") as f:
            json.dump({"slug": slug, "title": title, "chapters": chs}, f,
                      ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------- downloads

def human_size(n):
    if n >= 1024 * 1024:
        return ar_digits("%.1f" % (n / 1048576.0)).replace(".", "٫") + " ميجا"
    return ar_digits("%d" % max(1, round(n / 1024.0))) + " كيلوبايت"


DL_JS = """<script>
(function () {
  var q = document.getElementById('dlq'), res = document.getElementById('dlres'),
      stat = document.getElementById('dlstat');
  if (!q || !res) return;
  var rows = [].slice.call(res.querySelectorAll('.dl-row'));
  function norm(t) {
    return (t || '').replace(/[\u064B-\u0652\u0670\u0640]/g, '').replace(/[أإآٱ]/g, 'ا')
      .replace(/[ىئ]/g, 'ي').replace(/ؤ/g, 'و').replace(/ة/g, 'ه').toLowerCase();
  }
  function ar(n) {
    return String(n).replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'[+d]; });
  }
  q.addEventListener('input', function () {
    var t = norm(q.value.trim()), n = 0;
    rows.forEach(function (a) {
      var ok = !t || norm(a.getAttribute('data-t')).indexOf(t) > -1;
      a.hidden = !ok;
      if (ok) n++;
    });
    if (stat) stat.textContent = ar(n) + ' ملف';
  });
})();
</script>"""


def page_downloads(data):
    novels = data["novels"]
    rows = []
    total = 0
    for n in novels:
        path = os.path.join(ROOT, "epub", n["slug"] + ".epub")
        size = os.path.getsize(path) if os.path.exists(path) else 0
        total += size
        genre = genre_label(n) or "رواية"
        rows.append('<a class="fr dl-row" href="epub/%s.epub" download="%s.epub" data-t="%s %s">'
                    '<b>%s</b><span>%s · %s</span></a>'
                    % (n["slug"], n["slug"], esc(n["title"]), esc(genre),
                       esc(n["title"]), esc(genre), human_size(size)))
    allp = os.path.join(ROOT, "epub", "seven-chapters-all.epub")
    allsize = os.path.getsize(allp) if os.path.exists(allp) else 0

    body = """  <header class="page-head">
    <p class="kicker">تنزيل</p>
    <h1 class="page-title">نزّل الروايات</h1>
    <p class="page-sub">%s كملفات EPUB تنفتح على أي قارئ كتب — كل رواية لوحدها، أو الكتاب الجامع كله في ملف واحد.</p>
  </header>

  <div class="dl-all">
    <img class="dl-all-cover" src="assets/all-cover.jpg" alt="غلاف الكتاب الجامع" width="88" height="132" loading="lazy" decoding="async">
    <div>
      <h2>الكتاب الجامع</h2>
      <p>%s في ملف واحد · %s</p>
    </div>
    <a class="act primary" href="epub/seven-chapters-all.epub" download>نزّل الكتاب الجامع</a>
  </div>

  <div class="dl-off">
    <div>
      <h2>تقراها من غير نت؟</h2>
      <p id="off-note">بزرار واحد الروايات كلها تتخزن على جهازك وتفضل مقروءة وإنت من غير شبكة (حوالي ١٠ ميجا).</p>
    </div>
    <button class="act" type="button" data-offline-all>⬇ نزّل كل الروايات للقراءة بدون نت</button>
    <i class="dl-off-bar" aria-hidden="true"><b id="off-bar"></b></i>
  </div>

  <div class="find-wrap">
    <input id="dlq" type="search" placeholder="دوّر على رواية بالاسم أو النوع…" autocomplete="off" spellcheck="false" aria-label="ابحث في قائمة التنزيل">
    <p class="find-stat" id="dlstat" role="status" aria-live="polite">%s ملف</p>
  </div>

  <div class="find-res" id="dlres">
    %s
  </div>

  <p class="find-hint">ملف EPUB بينفتح على كوبو وأبل بوكس وتطبيقات القراءة على الموبايل، وكيندل بعد ما تبعته بأداة Send to Kindle. المجموع كله %s.</p>
%s
""" % (novel_count(len(novels)), novel_count(len(novels)), human_size(allsize),
       ar_digits(len(novels) + 1), "\n    ".join(rows), human_size(total), DL_JS)

    return page("نزّل الروايات EPUB — %s" % SITE_TITLE,
                "نزّل روايات %s كملفات EPUB، كل رواية لوحدها أو الكتاب الجامع في ملف واحد." % data["site"]["author"],
                body, active="", canonical="downloads.html")


def page_find(data):
    body = """  <header class="page-head">
    <p class="kicker">بحث</p>
    <h1 class="page-title">دوّر جوه النصوص</h1>
    <p class="page-sub">اكتب كلمة أو اسم شخصية أو جملة قصيرة، وهتلاقيها في أي رواية وأي فصل. البحث بيغطي نصوص %s كلها، مش العناوين بس.</p>
  </header>

  <div class="find-wrap">
    <input id="fq" type="search" placeholder="اكتب كلمة، اسم، أو جملة…" autocomplete="off" spellcheck="false" aria-label="ابحث جوه نصوص الروايات">
    <p class="find-stat" id="fstat" role="status" aria-live="polite"></p>
  </div>

  <div class="recent" id="frec" hidden aria-label="آخر عمليات البحث"></div>

  <div class="find-res" id="fres"></div>

  <p class="find-hint">مش لاقي اللي بتدوّر عليه؟ جرّب كلمة واحدة بس، أو شوف <a href="time.html">الروايات على قد وقتك</a>.</p>
  %s
""" % (novel_count(len(data["novels"])), foot(""))
    return page("دوّر جوه النصوص — %s" % SITE_TITLE,
                "بحث في نص كل روايات حمدي خالد: اكتب كلمة أو اسم شخصية وتلاقي الفصل اللي فيه.",
                body, active="", canonical="find.html", extra_head='<script src="assets/find.js" defer></script>\n')


def page_lessons(data):
    novels = display_order(data["novels"])
    items = []
    for n in novels:
        les = n.get("lesson")
        if not les:
            continue
        paras = read_chapter(les["file"])
        first = ""
        for p in paras:
            t = p.strip()
            if len(t) > 40 and not is_dlg(t):
                first = t
                break
        if not first and paras:
            first = paras[0].strip()
        if len(first) > 200:
            cut = first[:200]
            sp = cut.rfind(" ")
            first = (cut[:sp] if sp > 120 else cut).rstrip("،,.") + "…"
        items.append((n, first))
    cards = "\n".join(
        '<a class="lesson-card reveal" href="n/%s.html#lesson" data-text="%s %s %s">'
        '<p class="lc-k">%s</p>'
        '<h2>%s</h2>'
        '<p class="lc-q">%s</p>'
        '<span class="lc-go">اقرا الدرس كامل ←</span></a>'
        % (n["slug"], esc(n["title"]), esc(genre_label(n)), esc(first),
           esc(genre_label(n)), esc(n["title"]), esc(first))
        for n, first in items)
    body = """  <header class="page-head">
    <p class="kicker">الدروس</p>
    <h1 class="page-title">الدرس اللي بيطلع من كل حكاية</h1>
    <p class="page-sub">كل رواية من %s رواية بتقف بعد آخر فصل وتقول الحاجة اللي اتعلّمناها من الحكاية. دي كل الدروس في مكان واحد.</p>
  </header>

  <div class="lesson-search">
    <input id="lq" type="search" placeholder="دوّر في الدروس…" aria-label="ابحث في الدروس" autocomplete="off">
    <p class="find-stat" id="lst" role="status" aria-live="polite"></p>
  </div>

  <div class="lesson-grid" id="lgrid">
%s
  </div>
  <p class="nores" id="lnores" hidden>مفيش درس فيه الكلمة دي.</p>

  %s
""" % (novel_count(len(data["novels"])), cards, foot(""))
    extra = ("<script>document.addEventListener('DOMContentLoaded',function(){var q=document.getElementById('lq'),g=document.getElementById('lgrid'),"
             "st=document.getElementById('lst'),no=document.getElementById('lnores');if(!q||!g)return;"
             "var cards=[].slice.call(g.querySelectorAll('.lesson-card'));"
             "function norm(t){return (t||'').replace(/[\\u064B-\\u0652\\u0670\\u0640]/g,'')"
             ".replace(/[أإآٱ]/g,'ا').replace(/[ىئ]/g,'ي').replace(/ة/g,'ه').replace(/\\s+/g,' ').trim()}"
             "cards.forEach(function(c){c.setAttribute('data-n',norm(c.getAttribute('data-text')))});"
             "function run(){var t=norm(q.value);var n=0;cards.forEach(function(c){"
             "var ok=!t||c.getAttribute('data-n').indexOf(t)>-1;c.style.display=ok?'':'none';if(ok)n++;});"
             "if(no)no.hidden=n>0;if(st)st.textContent=t?(n+' نتيجة'):'';}"
             "q.addEventListener('input',run);});</script>")
    return page("الدروس المستفادة من كل رواية — %s" % SITE_TITLE,
                "كل درس مستفاد من روايات حمدي خالد في صفحة واحدة: اقرا الخلاصة وافتح الدرس كامل.",
                body, active="lessons", canonical="lessons.html", extra_head=extra + "\n")


def page_time(data):
    rows = []
    for n in display_order(data["novels"]):
        w = 0
        for c in n["chapters"]:
            w += len(" ".join(read_chapter(c["file"])).split())
        if n.get("closing"):
            w += len(" ".join(read_chapter(n["closing"]["file"])).split())
        if n.get("lesson"):
            w += len(" ".join(read_chapter(n["lesson"]["file"])).split())
        rows.append((max(1, round(w / 190)), w, n))
    rows.sort(key=lambda r: (r[0], r[2]["title"]))

    buckets = [
        ("أقل من ٥٠ دقيقة", lambda m: m < 50, "أسرع روايات على الموقع — قعدة واحدة على مكتب أو في المواصلات."),
        ("من ٥٠ لساعة", lambda m: 50 <= m < 60, "قعدة طويلة شوية، وبتخلص الرواية في يوم."),
        ("ساعة وأكتر", lambda m: m >= 60, "الروايات الطويلة، لو عايز حاجة تسكنك كام يوم."),
    ]
    sections = []
    for i, (label, test, note) in enumerate(buckets):
        items = [r for r in rows if test(r[0])]
        if not items:
            continue
        cards = "\n".join(time_card(n, j, mins) for j, (mins, _w, n) in enumerate(items))
        sections.append("""  <section class="lib-sec tsec">
    <h2 class="lib-h">%s <em>%s</em></h2>
    <p class="lib-note">%s</p>
    <div class="shelf tshelf">
%s
    </div>
  </section>""" % (label, novel_count(len(items)), note, cards))

    from collections import Counter as _C
    tgen = _C((r[2].get("genre") or "").strip() for r in rows if (r[2].get("genre") or "").strip())
    tchips = ['<button type="button" class="on" data-tgenre="all">الكل <i>%s</i></button>' % ar_digits(len(rows))]
    for g, _c in sorted(tgen.items(), key=lambda kv: (-kv[1], kv[0]))[:10]:
        tchips.append('<button type="button" data-tgenre="%s">%s <i>%s</i></button>'
                      % (esc(g), esc(genre_name(g)), ar_digits(_c)))
    body = """  <header class="page-head">
    <p class="kicker">تصفح</p>
    <h1 class="page-title">على قد وقتك</h1>
    <p class="page-sub">%s مرتّبة على وقت القراءة: أقصرهم %s دقيقة وأطولهم %s دقيقة. الوقت محسوب على ١٩٠ كلمة في الدقيقة من نص الرواية نفسه، وبيتحدّث مع كل رواية جديدة.</p>
  </header>

  <div class="genres tgenres" role="group" aria-label="تصفية حسب النوع">
      %s
  </div>
  <p class="nores" id="tnone" hidden>مفيش رواية بالنوع ده في القسم ده — جرّب نوع تاني.</p>
%s
  %s
""" % (novel_count(len(rows)), ar_digits(rows[0][0]), ar_digits(rows[-1][0]),
       "\n      ".join(tchips), "\n".join(sections), foot(""))
    return page("على قد وقتك — %s" % SITE_TITLE,
                "كل روايات حمدي خالد مرتّبة على وقت القراءة: روايات تنقرأ في نص ساعة، وأخرى في ساعة، وطويلة لأكتر من كده.",
                body, active="time", canonical="time.html")


def page_my(data):
    body = """  <header class="page-head">
    <p class="kicker">على الجهاز ده</p>
    <h1 class="page-title">مكتبتي</h1>
    <p class="page-sub">الروايات اللي ضفتها للمفضلة، واللي خلّصتها، واللي وقفت في نصها. كله محفوظ على المتصفح اللي بتقرا منه، مش على السيرفر.</p>
    <p class="lib-total" id="lib-total" hidden></p>
  </header>

  <p class="lib-empty" id="lib-error" hidden>مش قادر أحمّل بيانات الروايات دلوقتي. حدّث الصفحة أو جرّب من نت أحسن.</p>

  <section class="lib-sec">
    <h2 class="lib-h">كمّل قراءة <em id="lib-resume-n"></em></h2>
    <div class="shelf" id="lib-resume" hidden></div>
    <p class="lib-empty" id="lib-resume-empty" hidden></p>
  </section>

  <section class="lib-sec">
    <h2 class="lib-h">المفضلة <em id="lib-fav-n"></em></h2>
    <div class="shelf" id="lib-fav" hidden></div>
    <p class="lib-empty" id="lib-fav-empty" hidden></p>
  </section>

  <section class="lib-sec">
    <h2 class="lib-h">خلّصتها <em id="lib-done-n"></em></h2>
    <div class="shelf" id="lib-done" hidden></div>
    <p class="lib-empty" id="lib-done-empty" hidden></p>
  </section>

  <section class="lib-sec" id="lib-time-sec" hidden>
    <h2 class="lib-h">وقت القراءة <em id="lib-time-n"></em></h2>
    <p class="lib-note">الدقايق اللي قعدتها بتقرأ فعلًا — بيتوقف لو سبت الصفحة مفتوحة ومش بتتحرك.</p>
    <div class="rt-bars" id="lib-time-bars"></div>
  </section>

  <section class="lib-sec">
    <h2 class="lib-h">نسخة احتياطية</h2>
    <p class="lib-note">مكتبتك (المفضلة، اللي خلّصته، واقتباساتك) محفوظة على المتصفح ده بس. نزّل نسخة منها لو عايز تنقلها لجهاز تاني أو تحتفظ بيها.</p>
    <div class="lib-io">
      <button type="button" class="act" id="lib-export">نزّل نسخة من مكتبتي</button>
      <label class="act" for="lib-import-file">استورد نسخة</label>
      <input type="file" id="lib-import-file" accept="application/json,.json" hidden>
    </div>
    <p class="lib-note" id="lib-io-status" role="status" aria-live="polite"></p>
  </section>

  <section class="lib-sec" id="lib-quotes-sec" hidden>
    <h2 class="lib-h">اقتباساتي <em id="lib-quotes-n"></em></h2>
    <p class="lib-note">الجمل اللي حددتها وحفظتها وانت بتقرأ. دوس على أي واحدة تروح للفصل بتاعها.</p>
    <div class="qlist" id="lib-quotes"></div>
  </section>

  %s""" % foot("")
    return page("مكتبتي — %s" % SITE_TITLE,
                "مكتبتك انت: الروايات اللي ضفتها للمفضلة، واللي خلّصتها، واللي وقفت في نصها — محفوظة على المتصفح اللي بتقرا منه.",
                body, active="my", canonical="my.html",
                extra_head='<script src="assets/my.js" defer></script>\n')


def page_family(data, fam, icon, gs, n_index):
    novels = data["novels"]
    inside = [n for n in display_order(novels) if (n.get("genre") or "").strip() in gs]
    cards = "\n".join(card_html(n, i) for i, n in enumerate(inside))
    genres_txt = "، ".join(genre_name(g) for g in gs if any((n.get("genre") or "").strip() == g for n in inside))
    minutes = sum(novel_minutes(n)[0] for n in inside)
    slug = fam_slug(fam)
    others = "".join('<a class="act" href="%s.html">%s</a>' % (fam_slug(f), esc(f))
                     for f, _i, _g in GENRE_FAMILIES if f != fam)[:0]
    body = """  <header class="page-head">
    <p class="kicker">عائلة أنواع</p>
    <h1 class="page-title">روايات %(fam)s</h1>
    <p class="page-sub">%(count)s قصيرة في %(ng)s أنواع: %(genres)s. مجموع القراءة حوالي %(mins)s دقيقة.</p>
  </header>

  <p class="cta-row"><a class="act" href="genres.html">كل الأنواع</a> <a class="act" href="downloads.html">نزّل EPUB</a> <a class="act" href="time.html">على قد وقتك</a></p>

  <h2 class="shelf-h">الروايات <em>%(count)s</em></h2>
  <section class="shelf" id="shelf">
%(cards)s
  </section>

  <p class="find-hint">%(fam)s هو تجميع لأنواع قريبة من بعض؛ كل رواية لسه محتفظة بنوعها الأصلي.</p>
""" % {"fam": esc(fam), "count": novel_count(len(inside)), "ng": ar_digits(len(gs)),
       "genres": esc(genres_txt), "mins": ar_digits(minutes), "cards": cards}
    return page("روايات %s — %s" % (fam, SITE_TITLE),
                "روايات %s: %s قصيرة في %s، حوالي %s دقيقة قراءة. تأليف %s."
                % (fam, novel_count(len(inside)), genres_txt, ar_digits(minutes), data["site"]["author"]),
                body, active="genres", canonical=slug + ".html")


def page_stats(data):
    novels = display_order(data["novels"])
    per_novel = []
    for n in novels:
        w = 0
        for c in n["chapters"]:
            w += len(" ".join(read_chapter(c["file"])).split())
        if n.get("closing"):
            w += len(" ".join(read_chapter(n["closing"]["file"])).split())
        if n.get("lesson"):
            w += len(" ".join(read_chapter(n["lesson"]["file"])).split())
        per_novel.append((w, n))

    total_ch = sum(len(n["chapters"]) for n in novels)
    total_words = sum(w for w, _ in per_novel)
    quotes = [n for n in novels if (n.get("quote") or "").strip()]
    lessons = [n for n in novels if n.get("lesson")]

    genres = {}
    for n in novels:
        g = (n.get("genre") or "").strip()
        if g:
            genres[g] = genres.get(g, 0) + 1
    genres_sorted = sorted(genres.items(), key=lambda kv: (-kv[1], kv[0]))
    gmax = max([c for _, c in genres_sorted] or [1])

    places = load_json(os.path.join(ROOT, "data", "places.json"))
    by_gov = places.get("by_gov", {})
    placed = places.get("novels_placed", 0)
    gov_rows = sorted(((g, len(v)) for g, v in by_gov.items()), key=lambda kv: (-kv[1], kv[0]))

    dates = published_dates()
    stamped = []
    for n in novels:
        dt = _iso_day(dates.get(n["slug"], ""))
        if dt:
            stamped.append((dt, n))
    stamped.sort(key=lambda x: x[0])

    def dlabel(dt):
        return "%s %s %s" % (ar_digits(dt.day), AR_MONTHS[dt.month - 1], ar_digits(dt.year))

    first_row = last_row = ""
    if stamped:
        d0, n0 = stamped[0]
        d1, n1 = stamped[-1]
        first_row = ('<li><span>أول رواية اتنشرت على الموقع</span><a href="n/%s.html">%s</a><i>%s</i></li>'
                     % (n0["slug"], esc(n0["title"]), dlabel(d0)))
        last_row = ('<li><span>آخر رواية اتنشرت</span><a href="n/%s.html">%s</a><i>%s</i></li>'
                    % (n1["slug"], esc(n1["title"]), dlabel(d1)))

    longest = max(per_novel, key=lambda x: (x[0], x[1]["title"])) if per_novel else (0, None)
    shortest = min(per_novel, key=lambda x: (x[0], x[1]["title"])) if per_novel else (0, None)

    def big_card(pair, label):
        w, n = pair
        if not n:
            return ""
        return ('<a class="stat-big" href="n/%s.html">'
                '<span class="sb-k">%s</span>'
                '<img class="cover" src="covers/thumbs/%s-320.webp" alt="" loading="lazy" '
                'decoding="async" width="320" height="480">'
                '<b>%s</b><i>%s كلمة · %s</i></a>'
                % (n["slug"], label, n["slug"], esc(n["title"]), _num(w),
                   chapter_count(len(n["chapters"]))))

    tiles = [
        ("الروايات", _num(len(novels))),
        ("الفصول", _num(total_ch)),
        ("الكلمات", _num(total_words)),
        ("الاقتباسات", _num(len(quotes))),
        ("الدروس المستفادة", _num(len(lessons))),
        ("الأنواع", _num(len(genres))),
        ("المحافظات على الخريطة", _num(len(gov_rows))),
    ]
    tile_html = "".join('<div class="stat"><b>%s</b><span>%s</span></div>' % (v, k) for k, v in tiles)

    genre_html = "".join(
        '<li><a href="index.html?genre=%s"><span class="sg-n">%s</span>'
        '<i class="sg-bar"><b style="width:%.1f%%"></b></i>'
        '<em>%s</em></a></li>'
        % (esc(g), esc(genre_name(g)), (c / float(gmax)) * 100.0, _num(c))
        for g, c in genres_sorted)

    gov_html = "".join(
        '<li><a href="map.html#gov-%s"><span>%s</span><em>%s</em></a></li>' % (esc(g), esc(g), _num(c))
        for g, c in gov_rows)

    body = """  <header class="page-head">
    <p class="kicker">السلسلة كاملة</p>
    <h1 class="page-title">السلسلة بالأرقام</h1>
    <p class="page-sub">كل رقم هنا بيتحسب من الروايات نفسها مع كل تحديث للموقع، مفيش رقم مكتوب بالإيد.</p>
  </header>

  <section class="stats-grid">
    %s
  </section>

  <section class="stats-sec">
    <h2 class="stats-h">أول وآخر رواية على الموقع</h2>
    <p class="stats-note">التواريخ دي تواريخ نشر الرواية على الموقع، مش تواريخ كتابتها.</p>
    <ul class="stats-dates">
      %s
      %s
    </ul>
  </section>

  <section class="stats-sec">
    <h2 class="stats-h">أطول رواية وأقصرها</h2>
    <div class="stats-big">
      %s
      %s
    </div>
  </section>

  <section class="stats-sec">
    <h2 class="stats-h">توزيع الأنواع</h2>
    <ul class="stats-genres">
      %s
    </ul>
  </section>

  <section class="stats-sec">
    <h2 class="stats-h">الخريطة</h2>
    <p class="stats-note">%s رواية ليها مكان على الخريطة، في %s محافظة. الرواية الواحدة ممكن تظهر في أكتر من محافظة لو النص بيسمّي أكتر من مكان.</p>
    <ul class="stats-govs">
      %s
    </ul>
  </section>

  %s
""" % (tile_html, first_row, last_row, big_card(longest, "أطول رواية"),
       big_card(shortest, "أقصر رواية"), genre_html, _num(placed), _num(len(gov_rows)),
       gov_html, foot(""))

    return page("السلسلة بالأرقام — %s" % SITE_TITLE,
                "أرقام سلسلة رواية الـ٧ فصول: %s رواية، %s فصل، %s كلمة، وتوزيع الأنواع والمحافظات."
                % (_num(len(novels)), _num(total_ch), _num(total_words)),
                body, active="stats", canonical="stats.html")


def page_suggest(data):
    body = """  <header class="page-head">
    <p class="kicker">شارك</p>
    <h1 class="page-title">اقترح فكرة رواية</h1>
    <p class="page-sub">اكتب فكرتك واضغط الزر: هيتفتح واتساب برسالة جاهزة، وتبعت. مفيش تسجيل ولا إيميل.</p>
  </header>

  <form class="suggest-form" id="suggest-form">
    <label>اسمك (اختياري)
      <input type="text" id="sg-name" maxlength="80" autocomplete="name" placeholder="ممكن تسيبه فاضي">
    </label>
    <label>فكرتك
      <textarea id="sg-idea" rows="6" required maxlength="900" placeholder="حكاية عن…"></textarea>
    </label>
    <button type="submit" class="act primary wa">ابعت الفكرة على واتساب</button>
    <p class="form-note" id="form-note" role="status">الاقتراح بيروح للكاتب على واتساب مباشرة.</p>
    <p class="form-note alt">أو <a id="sg-mail" href="mailto:tonto45610@gmail.com">ابعت بإيميل</a></p>
  </form>

  %s
""" % foot("")
    return page("اقترح فكرة رواية — %s" % SITE_TITLE,
                "ابعت فكرة رواية للكاتب حمدي خالد على واتساب.", body,
                active="suggest", canonical="suggest.html")


# ---------------------------------------------------------------- assets

def write_icons():
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<rect width="512" height="512" rx="96" fill="#0a0908"/>
<rect x="40" y="40" width="432" height="432" rx="64" fill="none" stroke="#c9a44c" stroke-width="6" opacity=".55"/>
<text x="256" y="330" font-size="240" text-anchor="middle" fill="#e6c976" font-family="serif">✦</text>
</svg>"""
    with open(os.path.join(ROOT, "assets", "icon.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    try:
        from PIL import Image, ImageDraw
        for size in (192, 512):
            im = Image.new("RGB", (size, size), "#0a0908")
            d = ImageDraw.Draw(im)
            m = size // 12
            d.rectangle([m, m, size - m, size - m], outline="#c9a44c", width=max(2, size // 90))
            r = size * 0.13
            cx = cy = size / 2
            d.polygon([(cx, cy - r), (cx + r * .35, cy - r * .35), (cx + r, cy), (cx + r * .35, cy + r * .35),
                       (cx, cy + r), (cx - r * .35, cy + r * .35), (cx - r, cy), (cx - r * .35, cy - r * .35)],
                      fill="#e6c976")
            im.save(os.path.join(ROOT, "assets", "icon-%d.png" % size))
    except Exception as e:
        print("icons:", e)


def write_qr(novels):
    outdir = os.path.join(ROOT, "qr")
    os.makedirs(outdir, exist_ok=True)
    try:
        import segno
    except ImportError:
        print("!! segno غير مثبت — مفيش QR")
        return
    for n in novels:
        url = "%s/n/%s.html" % (BASE_URL, n["slug"])
        qr = segno.make(url, error="m")
        qr.save(os.path.join(outdir, n["slug"] + ".svg"), scale=8, border=2,
                dark="#c9a44c", light=None, svgclass=None, lineclass=None, xmldecl=False)
    print("QR: %d" % len(novels))


def write_meta(data):
    novels = data["novels"]
    urls = ["index.html", "genres.html", "quotes.html", "map.html", "stats.html",
            "my.html", "time.html", "find.html", "downloads.html", "lessons.html", "about.html",
            "suggest.html"] + \
           [fam_slug(f) + ".html" for f, _i, _g in GENRE_FAMILIES] + \
           ["n/%s.html" % n["slug"] for n in display_order(novels)]
    today = max([n.get("added", "2026-12-13") for n in novels] or ["2026-12-13"])
    dates = published_dates()

    def lastmod_for(u):
        if u.startswith("n/"):
            slug = u[2:-5]
            return (dates.get(slug) or today)[:10]
        return today[:10]

    items = "\n".join("  <url><loc>%s/%s</loc><lastmod>%s</lastmod></url>" % (BASE_URL, u, lastmod_for(u))
                       for u in urls)
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n' % items)
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as f:
        f.write("User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % BASE_URL)

    MANIFEST_TEXT = r'''{
 "name": "رواية الـ٧ فصول — حمدي خالد",
 "short_name": "٧ فصول",
 "description": "روايات جديدة، كل واحدة من سبعة إلى ثمانية فصول ونهاية مكتملة ودرس يخرج من الأحداث. تأليف حمدي خالد.",
 "lang": "ar",
 "dir": "rtl",
 "id": "./",
 "start_url": "./index.html",
 "scope": "./",
 "display": "standalone",
 "display_override": ["standalone", "minimal-ui"],
 "orientation": "portrait",
 "background_color": "#0a0908",
 "theme_color": "#0a0908",
 "categories": ["books", "education"],
 "icons": [
  { "src": "assets/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },
  { "src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },
  { "src": "assets/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" },
  { "src": "assets/icon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any" }
 ]
}
'''
    manifest = json.loads(MANIFEST_TEXT)
    with open(os.path.join(ROOT, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        f.write(MANIFEST_TEXT)

    sw = """/* رواية الـ٧ فصول — service worker
   يخزّن الموقع وكل فصل يفتحه القارئ، عشان يكمّل قراءة من غير نت.
   لو غيّرت أي ملف، غيّر رقم النسخة في CACHE. */
const CACHE = 'seven-chapters-%(build_id)s';
const CORE = ['./', './index.html', './genres.html', './about.html', './suggest.html',
  './stats.html', './quotes.html', './map.html', './downloads.html', './find.html',
  './lessons.html', './my.html', './time.html', './manifest.webmanifest',
  './assets/site.css', './assets/site.js', './assets/fonts.css', './assets/dq.json',
  './assets/icon-192.png', './assets/icon-512.png', './assets/icon-maskable-512.png'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return Promise.all(CORE.map(function (u) {
      return c.add(new Request(u, { cache: 'reload' })).catch(function () {});
    }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

function pageKey(url) {
  var u = new URL(url);
  return new Request(u.origin + u.pathname);
}

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;
  if (new URL(req.url).origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then(function (r) {
      if (r && r.ok) {
        var copy = r.clone();
        caches.open(CACHE).then(function (c) { c.put(pageKey(req.url), copy); }).catch(function () {});
      }
      return r;
    }).catch(function () {
      return caches.match(pageKey(req.url), { ignoreSearch: true }).then(function (hit) {
        return hit || caches.match(req, { ignoreSearch: true });
      }).then(function (hit) {
        return hit || caches.match('./index.html');
      });
    }));
    return;
  }

  e.respondWith(caches.match(req).then(function (hit) {
    if (hit) return hit;
    return fetch(req).then(function (r) {
      if (r && r.ok && r.type === 'basic') {
        var copy = r.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
      }
      return r;
    });
  }));
});

"""
    sw = sw % {"build_id": asset_build_id()}
    with open(os.path.join(ROOT, "sw.js"), "w", encoding="utf-8") as f:
        f.write(sw)


def write_author_photo():
    src = "/downloads/1000009597-09313205-9d2684d9.jpg"
    dst = os.path.join(ROOT, "assets", "author.jpg")
    if os.path.exists(dst) or not os.path.exists(src):
        return
    try:
        from PIL import Image
        im = Image.open(src).convert("RGB")
        # بورتريه ٤:٥ حوالي الوش
        w, h = im.size
        cw = int(h * 0.8)
        cx = int(w * 0.35)
        left = max(0, min(w - cw, cx - cw // 2))
        top = 0
        im = im.crop((left, top, left + cw, top + int(cw / 0.8)))
        im = im.resize((800, 1000), Image.LANCZOS)
        im.save(dst, "JPEG", quality=88, optimize=True)
        print("صورة الكاتب: assets/author.jpg")
    except Exception as e:
        print("author photo:", e)


# ---------------------------------------------------------------- build

AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def ar_date(iso):
    """«١٤ ديسمبر» من تاريخ ISO. بيرجع فاضي لو التاريخ مش مفهوم."""
    import datetime as _d
    try:
        dt = _d.datetime.fromisoformat(iso)
    except Exception:
        return ""
    return "%s %s" % (ar_digits(dt.day), AR_MONTHS[dt.month - 1])


def published_dates():
    """تواريخ النشر من git: أول كوميت فيه الرواية. مفيش تواريخ مقدّرة."""
    fp = os.path.join(ROOT, "data", "published_dates.json")
    if not os.path.exists(fp):
        return {}
    with open(fp, encoding="utf-8") as f:
        return json.load(f).get("published", {})


def rfc822(iso):
    import datetime as _d
    from email.utils import format_datetime
    try:
        return format_datetime(_d.datetime.fromisoformat(iso))
    except Exception:
        return ""


def load_redirects():
    """روابط قديمة (اسم الملف القديم) → السلاج الحالي."""
    fp = os.path.join(ROOT, "data", "redirects.json")
    if not os.path.exists(fp):
        return []
    with open(fp, encoding="utf-8") as f:
        data = json.load(f)
    return [r for r in data.get("redirects", []) if r.get("from") and r.get("to")]


def write_redirects(novels):
    """صفحة تحويل دائمة لكل رابط قديم: canonical + refresh + تحويل فوري.

    GitHub Pages مابيعملش 301 من السيرفر، فأقرب حاجة إن الصفحة نفسها تحوّل
    فورًا وتقول لمحركات البحث إن العنوان الصح هو الجديد (noindex + canonical).
    """
    slugs = {n["slug"] for n in novels}
    wrote = 0
    for r in load_redirects():
        if r["to"] not in slugs:
            print("تحويل مرفوض: %s → %s (السلاج الجديد مش موجود)" % (r["from"], r["to"]))
            continue
        if r["from"] in slugs:
            print("تحويل متجاهل: %s بقى سلاج حقيقي" % r["from"])
            continue
        target = "%s.html" % r["to"]
        head = ('<meta name="robots" content="noindex,follow">\n'
                '<meta http-equiv="refresh" content="0; url=%s">\n'
                '<script>location.replace("%s" + location.hash);</script>\n' % (target, target))
        body = ('  <header class="page-head">\n'
                '    <p class="kicker">تحويل</p>\n'
                '    <h1 class="page-title">%s</h1>\n'
                '    <p class="page-sub">الصفحة دي اتغيّر عنوانها. بنوديك على الجديدة.</p>\n'
                '  </header>\n'
                '  <p style="text-align:center"><a class="act primary" href="%s">افتح الصفحة</a></p>\n'
                % (esc(r.get("title") or r["to"]), target))
        with open(os.path.join(ROOT, "n", r["from"] + ".html"), "w", encoding="utf-8") as f:
            f.write(page("%s — %s" % (r.get("title") or "", SITE_TITLE),
                         "الصفحة اتغيّر عنوانها", body, prefix="../",
                         canonical="n/%s" % target, extra_head=head))
        wrote += 1
    return wrote


def build():
    # فحص نصوص الروايات الأول: لو فيه حرف تالف أو «\n» حرفية، البناء بيقف
    try:
        import check_text
        if check_text.main() != 0:
            raise SystemExit("البناء وقف: فيه مشكلة في نصوص الروايات (شوف الرسالة فوق).")
    except ImportError:
        pass
    data = load()
    site = data["site"]
    novels = data["novels"]
    ordered = display_order(novels)
    global ALL_SLUGS
    ALL_SLUGS = [n["slug"] for n in novels]
    os.makedirs(os.path.join(ROOT, "n"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)

    write_author_photo()
    write_icons()
    write_qr(novels)
    write_meta(data)
    write_find_index(data)

    for i, n in enumerate(ordered):
        prev_n = ordered[i - 1] if i > 0 else None
        next_n = ordered[i + 1] if i + 1 < len(ordered) else None
        pick, _kind = suggest_next(n, novels, ordered)
        with open(os.path.join(ROOT, "n", n["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write(page_novel(n, prev_n, next_n, site, pick))

    n_redirects = write_redirects(novels)

    pages = {
        "index.html": page_index(data),
        "genres.html": page_genres(data),
        "stats.html": page_stats(data),
        "my.html": page_my(data),
        "time.html": page_time(data),
        "find.html": page_find(data),
        "downloads.html": page_downloads(data),
        "lessons.html": page_lessons(data),
        "about.html": page_about(data),
        "suggest.html": page_suggest(data),
        "quotes.html": page_quotes(data),
        "map.html": page_map(data),
    }
    for name, html_text in pages.items():
        with open(os.path.join(ROOT, name), "w", encoding="utf-8") as f:
            f.write(html_text)

    for i, (fam, icon, gs) in enumerate(GENRE_FAMILIES):
        with open(os.path.join(ROOT, fam_slug(fam) + ".html"), "w", encoding="utf-8") as f:
            f.write(page_family(data, fam, icon, gs, i))

    # 404
    recents = display_order(novels)[:4]
    rec_cards = "".join('<a class="mini" href="%s/n/%s.html">%s<span>%s</span></a>'
                        % (BASE_URL, n["slug"], cover_block(n, BASE_URL + "/"), esc(n["title"]))
                        for n in recents)
    body404 = """  <header class="page-head">
    <p class="kicker">٤٠٤</p>
    <h1 class="page-title">الصفحة مش موجودة</h1>
    <p class="page-sub">يمكن الرابط اتغيّر أو اتكتب غلط. دوّر بالاسم، أو ابدأ من هنا.</p>
  </header>
  <form class="search404" action="%s/find.html" method="get" role="search">
    <input type="search" name="q" placeholder="اكتب اسم رواية أو كلمة من النص…" aria-label="بحث في نصوص الروايات">
    <button class="act primary" type="submit">دوّر</button>
  </form>
  <p class="cta-row"><a class="act" href="%s/index.html">كل الروايات</a> <a class="act" href="%s/genres.html">الأنواع</a> <a class="act" href="%s/downloads.html">نزّل EPUB</a></p>
  <section class="nf-recent" aria-label="أحدث الروايات">
    <p class="ns-k">أحدث الروايات</p>
    <div class="latest-row">%s</div>
  </section>
  %s""" % (BASE_URL, BASE_URL, BASE_URL, BASE_URL, rec_cards, foot(BASE_URL + "/"))
    with open(os.path.join(ROOT, "404.html"), "w", encoding="utf-8") as f:
        f.write(page("مش موجودة — %s" % SITE_TITLE, "الصفحة مش موجودة", body404))

    # خلاصة RSS
    import datetime as _dt
    items = []
    dates = published_dates()
    feed_order = sorted(novels,
                        key=lambda x: ((1, dates.get(x["slug"], ""), x.get("order", 0))
                                       if dates.get(x["slug"]) else (0, "", x.get("order", 0))),
                        reverse=True)
    for n in feed_order:
        url = "%s/n/%s.html" % (BASE_URL, n["slug"])
        stamp = rfc822(dates.get(n["slug"], "")) if dates.get(n["slug"]) else ""
        pub = "      <pubDate>%s</pubDate>\n" % stamp if stamp else ""
        mins = novel_minutes(n)[0]
        nch = chapter_count(len(n["chapters"]))
        desc = "%s · %s دقيقة قراءة · %s" % (n.get("tagline") or n["title"],
                                            ar_digits(mins), nch)
        thumb = thumb_path(n, 480)
        # الـ enclosure بيبقى ملف الـ EPUB عشان اللي بيقرا الخلاصة في قارئ RSS
        # يقدر ينزّل الرواية نفسها؛ الغلاف بيتحط في media:content.
        epub_rel = "epub/%s.epub" % n["slug"]
        epub_abs = os.path.join(ROOT, epub_rel)
        enc = ""
        if os.path.exists(epub_abs):
            enc = ('      <enclosure url="%s/%s" type="application/epub+zip" length="%d"/>\n'
                   % (BASE_URL, epub_rel, os.path.getsize(epub_abs)))
        med = ""
        if thumb:
            med = ('      <media:content url="%s/%s" medium="image" type="image/webp"/>\n'
                   % (BASE_URL, thumb))
        items.append("    <item>\n"
                     "      <title>%s</title>\n"
                     "      <link>%s</link>\n"
                     "      <guid isPermaLink=\"true\">%s</guid>\n"
                     "%s"
                     "%s"
                     "%s"
                     "      <description>%s</description>\n"
                     "    </item>"
                     % (esc(n["title"]), url, url, pub, enc, med, esc(desc)))
    feed = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">\n'
            '  <channel>\n'
            '    <title>%s</title>\n'
            '    <link>%s/</link>\n'
            '    <atom:link href="%s/feed.xml" rel="self" type="application/rss+xml"/>\n'
            '    <description>%s</description>\n'
            '    <language>ar</language>\n'
            '    <lastBuildDate>%s</lastBuildDate>\n'
            '    <ttl>720</ttl>\n'
            '%s\n'
            '  </channel>\n'
            '</rss>\n'
            % (esc(site["title"]), BASE_URL, BASE_URL, esc(site.get("intro", "")),
               rfc822(max(dates.values())) if dates else "",
               "\n".join(items)))
    with open(os.path.join(ROOT, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(feed)

    keep = {n["slug"] + ".html" for n in novels}
    keep |= {r["from"] + ".html" for r in load_redirects()}
    for fn in os.listdir(os.path.join(ROOT, "n")):
        if fn.endswith(".html") and fn not in keep:
            os.remove(os.path.join(ROOT, "n", fn))

    print("بُني الموقع: %d رواية، %d فصل، %d صفحة، %d تحويل" % (len(novels),
          sum(len(n["chapters"]) for n in novels), len(pages) + len(novels) + 1, n_redirects))
    return len(novels)


if __name__ == "__main__":
    build()

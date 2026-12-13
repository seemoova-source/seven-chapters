#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني صفحات موقع «رواية الـ٧ فصول» من data/novels.json.

كل رواية عنصر واحد في data/novels.json، ونص كل فصل في ملف .txt مستقل
(سطر لكل فقرة). هذا الملف يقرأ البيانات ويكتب index.html و n/<slug>.html.

    python3 tools/build_site.py
"""
import json, os, re, html, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "novels.json")
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='12' fill='%230a0908'/%3E"
           "%3Ctext x='32' y='46' font-size='34' text-anchor='middle' fill='%23c9a44c'%3E%E2%9C%A6%3C/text%3E%3C/svg%3E")
ORNAMENT = "✦ ✦ ✦"


def genre_label(novel):
    g = (novel.get("genre") or "").strip()
    if not g:
        return ""
    if g.startswith("رواية"):
        return g
    return "رواية " + g


def esc(t):
    return html.escape(t, quote=False)


def is_dlg(t):
    s = t.strip()
    return s.startswith("«") or s.startswith("–") or s.startswith("—") or s.startswith("- ")


def ar_digits(n):
    return str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


def count_phrase(n, one, two, few, many):
    """صيغة عربية سليمة للعدد: رواية واحدة / روايتان / ٧ روايات / ١١ رواية."""
    if n == 1:
        return one
    if n == 2:
        return two
    if 3 <= n <= 10:
        return few % ar_digits(n)
    return many % ar_digits(n)


UNITS = ["", "واحدة", "اثنتان", "ثلاث", "أربع", "خمس", "ست", "سبع", "ثمان", "تسع"]
TEENS = {11: "إحدى عشرة", 12: "اثنتا عشرة", 13: "ثلاث عشرة", 14: "أربع عشرة", 15: "خمس عشرة",
         16: "ست عشرة", 17: "سبع عشرة", 18: "ثماني عشرة", 19: "تسع عشرة"}
TENS = {20: "عشرون", 30: "ثلاثون", 40: "أربعون", 50: "خمسون", 60: "ستون", 70: "سبعون",
        80: "ثمانون", 90: "تسعون"}


def ar_words(n):
    """رقم بالكلام للعرض: ثلاث عشرة، ثمان وثلاثون…"""
    if n <= 10:
        return UNITS[n] if n else "صفر"
    if n < 20:
        return TEENS[n]
    if n < 100:
        t, u = (n // 10) * 10, n % 10
        return TENS[t] if not u else "%s و%s" % (UNITS[u], TENS[t])
    return ar_digits(n)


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


def load():
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def read_chapter(rel):
    path = os.path.join(ROOT, rel)
    with open(path, encoding="utf-8") as f:
        return [ln.rstrip("\n") for ln in f if ln.strip()]


def cover_path(novel):
    """يرجّح نسخة webp الخفيفة إن وُجدت، وإلا الأصل."""
    c = novel.get("cover") or ""
    if not c:
        return None
    stem, ext = os.path.splitext(c)
    webp = stem + ".webp"
    if os.path.exists(os.path.join(ROOT, webp)):
        return webp
    if os.path.exists(os.path.join(ROOT, c)):
        return c
    return None


def has_cover(novel):
    return cover_path(novel) is not None


def cover_block(novel, prefix="", cls="", eager=False, vt=None):
    vt_attr = ' style="view-transition-name:vt-%s"' % novel["slug"] if vt else ""
    if has_cover(novel):
        return ('<div class="cover %s"%s><img src="%s%s" alt="غلاف رواية %s" loading="%s" decoding="async"></div>'
                % (cls, vt_attr, prefix, cover_path(novel), esc(novel["title"]), "eager" if eager else "lazy"))
    return ('<div class="cover ph %s"%s role="img" aria-label="غلاف رواية %s">'
            '<div class="ph-in"><span class="orn">✦</span><span class="ph-title">%s</span></div></div>'
            % (cls, vt_attr, esc(novel["title"]), esc(novel["title"])))


def display_order(novels):
    """الأحدث أولًا: تاريخ الإضافة، ثم رقم الترتيب."""
    return sorted(novels, key=lambda n: (n.get("added", ""), n.get("order", 0)), reverse=True)


def page_novel(novel, prev_n, next_n, site):
    chapters = novel["chapters"]
    ded = "<br>".join(esc(d) for d in novel.get("dedication", []))
    toc_items = "\n".join(
        '<li><a href="#ch%d">%s</a></li>' % (i + 1, esc(c["title"])) for i, c in enumerate(chapters))
    if novel.get("lesson"):
        toc_items += '\n        <li><a href="#lesson">%s</a></li>' % esc(novel["lesson"]["title"])

    secs = []
    for i, c in enumerate(chapters):
        paras = read_chapter(c["file"])
        ps = "\n".join('<p class="%s">%s</p>' % ("dlg" if is_dlg(p) else "", esc(p)) for p in paras)
        nav = []
        if i > 0:
            nav.append('<a class="prev" href="#ch%d"><span>الفصل السابق</span><b>%s</b></a>'
                       % (i, esc(chapters[i - 1]["title"])))
        else:
            nav.append('<a class="off" href="#ch1" aria-hidden="true"><span>الفصل السابق</span><b>—</b></a>')
        if i + 1 < len(chapters):
            nav.append('<a class="next" href="#ch%d"><span>الفصل التالي</span><b>%s</b></a>'
                       % (i + 2, esc(chapters[i + 1]["title"])))
        elif novel.get("lesson"):
            nav.append('<a class="next" href="#lesson"><span>وبعد الفصول</span><b>%s</b></a>'
                       % esc(novel["lesson"]["title"]))
        else:
            nav.append('<a class="next off" href="#ch%d" aria-hidden="true"><span>الفصل التالي</span><b>—</b></a>' % (i + 1))
        sub = c.get("subtitle") or ""
        sub_html = '<p class="sub">%s</p>' % esc(sub) if sub else ""
        secs.append(
            '<section class="chap reveal" style="--i:0" id="ch%d">\n'
            '<div class="h"><span>%s</span><h2>%s</h2>%s<em>%s</em></div>\n%s\n'
            '<nav class="chapnav">%s</nav>\n</section>'
            % (i + 1, esc(c.get("label", "")), esc(c["title"]), sub_html, ORNAMENT, ps, "".join(nav)))
    secs = "\n\n".join(secs)

    if novel.get("lesson"):
        lp = read_chapter(novel["lesson"]["file"])
        lps = "\n".join('<p class="%s">%s</p>' % ("dlg" if is_dlg(p) else "", esc(p)) for p in lp)
        secs += ('\n\n<section class="chap lesson reveal" id="lesson">\n'
                 '<div class="h"><span>وبعد الفصول</span><h2>%s</h2><em>%s</em></div>\n%s\n</section>'
                 % (esc(novel["lesson"]["title"]), ORNAMENT, lps))

    pager = ['<a class="mid" href="../index.html"><span>كل</span><b>الروايات</b></a>']
    if prev_n:
        pager.insert(0, '<a href="%s.html"><span>الرواية السابقة</span><b>%s</b></a>'
                     % (prev_n["slug"], esc(prev_n["title"])))
    if next_n:
        pager.append('<a href="%s.html"><span>الرواية التالية</span><b>%s</b></a>'
                     % (next_n["slug"], esc(next_n["title"])))

    end = novel.get("end") or ["تمت"]
    end_html = "".join('<p class="word">%s</p>' % esc(e) for e in end[:1])
    og_img = ""
    if has_cover(novel):
        og_img = ('<meta property="og:image" content="https://seemoova-source.github.io/seven-chapters/%s">\n'
                  % cover_path(novel))
    desc = novel.get("tagline") or ("رواية «%s» — سبعة فصول ونهاية مكتملة." % novel["title"])

    return """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>document.documentElement.className+=' js'</script>
<title>%(title)s — %(site)s</title>
<meta name="description" content="%(desc)s">
<meta name="theme-color" content="#0a0908">
<meta property="og:type" content="book">
<meta property="og:site_name" content="%(site)s">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
%(og_img)s<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="%(fav)s">
<link rel="preload" href="../assets/fonts/Amiri-arabic-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="../assets/fonts/ArefRuqaa-arabic-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="../assets/fonts.css">
<link rel="stylesheet" href="../assets/site.css">
</head>
<body>
<div class="cursor-light" aria-hidden="true"></div>
<canvas id="stars" aria-hidden="true"></canvas>
<div class="progress" aria-hidden="true"></div>
<header class="topbar">
  <a class="brand" href="../index.html">%(site)s</a>
  <a class="toc-btn" href="#toc">الفهرس</a>
</header>
<main class="wrap">
  <article class="hero">
    %(cover)s
    <div class="hmeta">
      <h1 class="n-title">%(title)s</h1>
      <p class="ded">%(ded)s</p>
      <p class="by">تأليف %(author)s</p>
      <div class="chips"><span class="chip">%(genre)s</span><span class="chip">%(nch)s</span></div>
    </div>
  </article>

  <nav class="toc-panel" id="toc" aria-label="الفهرس">
    <h2>الفهرس</h2>
    <ol class="toc-list">
%(toc)s
    </ol>
  </nav>

%(secs)s

  <div class="endmark">
    <span class="orn">%(orn)s</span>
    %(end)s
    <p class="name">تأليف %(author)s</p>
  </div>

  <nav class="pager" aria-label="التنقل بين الروايات">
    %(pager)s
  </nav>

  <footer class="foot"><span class="orn">✦</span>%(site)s — تأليف %(author)s</footer>
</main>
<a class="totop" href="#" aria-label="إلى الأعلى">↑</a>
<script src="../assets/site.js"></script>
</body>
</html>
""" % {
        "site": esc(site["title"]), "author": esc(site["author"]),
        "title": esc(novel["title"]), "desc": esc(desc), "og_img": og_img, "fav": FAVICON,
        "cover": cover_block(novel, "../", "hero-cover", eager=True, vt=True), "ded": ded,
        "nch": chapter_count(len(chapters)), "genre": esc(genre_label(novel)), "toc": toc_items, "secs": secs,
        "end": end_html, "orn": ORNAMENT, "pager": "".join(pager),
    }


def page_index(novels, site):
    ordered = display_order(novels)
    cards = []
    for idx, n in enumerate(ordered):
        cards.append(
            '<a class="card reveal" style="--i:%d" href="n/%s.html" data-added="%s" data-order="%d" data-title="%s" data-genre="%s">\n'
            '  %s\n'
            '  <h3>%s</h3>\n'
            '  <p class="genre">%s</p>\n'
            '  <p class="line">%s</p>\n'
            '  <span class="meta">%s</span>\n'
            '</a>' % (idx, n["slug"], n.get("added", ""), n.get("order", 0), esc(n["title"]),
                      esc((n.get("genre") or "").strip()),
                      cover_block(n, eager=idx < 4, vt=True), esc(n["title"]), esc(genre_label(n)),
                      esc(n.get("tagline", "")), chapter_count(len(n["chapters"]))))
    cards = "\n".join(cards)

    # التبويبات تتولّد من أنواع الروايات نفسها
    from collections import Counter
    genre_counts = Counter((n.get("genre") or "").strip() for n in novels if (n.get("genre") or "").strip())
    genres = sorted(genre_counts, key=lambda g: (-genre_counts[g], g))
    tabs = ['<button type="button" class="on" data-genre="all">الكل <i>%s</i></button>' % ar_digits(len(novels))]
    for g in genres:
        tabs.append('<button type="button" data-genre="%s">%s <i>%s</i></button>'
                    % (esc(g), esc(g), ar_digits(genre_counts[g])))
    tabs = "\n      ".join(tabs)
    og_img = ""
    first = next((n for n in ordered if has_cover(n)), None)
    if first:
        og_img = ('<meta property="og:image" content="https://seemoova-source.github.io/seven-chapters/%s">\n'
                  % cover_path(first))
    intro = site["intro"]
    count = novel_count(len(novels))

    return """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script>document.documentElement.className+=' js'</script>
<title>%(site)s — تأليف %(author)s</title>
<meta name="description" content="%(desc)s">
<meta name="theme-color" content="#0a0908">
<meta property="og:type" content="website">
<meta property="og:site_name" content="%(site)s">
<meta property="og:title" content="%(site)s — تأليف %(author)s">
<meta property="og:description" content="%(desc)s">
%(og_img)s<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="%(fav)s">
<link rel="preload" href="assets/fonts/Amiri-arabic-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/ArefRuqaa-arabic-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/fonts.css">
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<div class="cursor-light" aria-hidden="true"></div>
<canvas id="stars" aria-hidden="true"></canvas>
<main class="wrap">
  <header class="mast">
    <p class="kicker">تأليف %(author)s</p>
    <h1 class="site-title">%(site)s</h1>
    <p class="tag">%(intro)s</p>
    <div class="count" id="count">%(count)s</div>
    <div class="search">
      <input id="q" type="search" placeholder="ابحث باسم الرواية…" aria-label="ابحث باسم الرواية">
    </div>
  </header>

  <div class="rule"><i>✦</i></div>

  <div class="genres" role="group" aria-label="تصفية حسب النوع">
      %(tabs)s
  </div>

  <div class="sortbar" role="group" aria-label="ترتيب الروايات">
    <button type="button" data-sort="newest" class="on">الأحدث</button>
    <button type="button" data-sort="oldest">الأقدم</button>
    <button type="button" data-sort="alpha">أبجدي</button>
  </div>

  <section class="shelf">
%(cards)s
  </section>
  <p class="nores" id="nores" hidden>لا توجد رواية بهذا الاسم</p>

  <footer class="foot"><span class="orn">✦</span>%(site)s — تأليف %(author)s</footer>
</main>
<script src="assets/site.js"></script>
</body>
</html>
""" % {
        "site": esc(site["title"]), "author": esc(site["author"]), "desc": esc(intro),
        "og_img": og_img, "fav": FAVICON, "intro": esc(intro), "count": esc(count), "cards": cards,
        "tabs": tabs,
    }


def build():
    data = load()
    site = data["site"]
    novels = data["novels"]
    ordered = display_order(novels)
    os.makedirs(os.path.join(ROOT, "n"), exist_ok=True)

    for i, n in enumerate(ordered):
        prev_n = ordered[i - 1] if i > 0 else None
        next_n = ordered[i + 1] if i + 1 < len(ordered) else None
        out = page_novel(n, prev_n, next_n, site)
        with open(os.path.join(ROOT, "n", n["slug"] + ".html"), "w", encoding="utf-8") as f:
            f.write(out)

    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as f:
        f.write(page_index(novels, site))

    # حذف صفحات روايات لم تعد في الملف
    keep = {n["slug"] + ".html" for n in novels}
    for fn in os.listdir(os.path.join(ROOT, "n")):
        if fn.endswith(".html") and fn not in keep:
            os.remove(os.path.join(ROOT, "n", fn))

    print("بُني الموقع: %d رواية، %d فصل" % (len(novels), sum(len(n["chapters"]) for n in novels)))
    return len(novels)


if __name__ == "__main__":
    build()

# -*- coding: utf-8 -*-
"""بيبني نسخة EPUB لكل رواية في epub/<slug>.epub — للنزول على أي قارئ كتب.

بيتقرا من نفس بيانات الموقع (data/novels.json + ملفات الفصول)، فمفيش نسخة تانية
من النص محتاجة تتحدّث. شغّله بعد build_site.py:

    python3 tools/build_epub.py
"""
import os
import sys
import html
import uuid
import io
import zipfile
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_site as B  # noqa: E402


def arn(n):
    """أرقام عربية-هندية: كل رقم في الكتاب المصدَّر يطلع عربي زي الموقع."""
    return B.ar_digits(n)

OUT = os.path.join(B.ROOT, "epub")
NS = uuid.UUID("6f9619ff-8b86-d011-b42d-00c04fc964ff")
STAMP = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


def esc(t):
    return html.escape(t or "", quote=False)


def mins(txt):
    """دقايق قراية الفصل: ١٩٠ كلمة/دقيقة، نفس معيار الموقع."""
    return max(1, round(len((txt or "").split()) / 190))


def nav_label(i, t, x):
    """دقايق القراية للفصول بس — مش للغلاف ولا صفحة العنوان ولا «عن الموقع»."""
    key = str(i or "")
    if key.startswith("ch") or key in ("closing", "lesson"):
        return "%s · %s د" % (t, arn(mins(x)))
    return t


def xhtml(title, body, css="style.css"):
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="ar" lang="ar" dir="rtl">\n'
            '<head><meta charset="utf-8"/><title>%s</title>'
            '<link rel="stylesheet" type="text/css" href="%s"/></head>\n'
            '<body>%s</body>\n</html>\n' % (esc(title), css, body))


def paras(points):
    out = []
    for p in points:
        cls = ' class="dlg"' if B.is_dlg(p) else ""
        out.append("<p%s>%s</p>" % (cls, esc(p)))
    return "\n".join(out)


CSS = """@charset "utf-8";
body{font-family:serif;line-height:1.9;margin:1.2em;text-align:justify}
h1,h2{font-weight:700;text-align:center;margin:1.4em 0 .8em;line-height:1.6}
p{margin:0 0 .85em;text-indent:1.2em}
p.dlg{text-indent:0;margin-inline-start:1.2em;font-style:normal}
.sub{text-align:center;color:#666;text-indent:0}
.cover{text-align:center;margin:0;padding:0}
.cover img{max-width:100%;height:auto}
.meta{text-align:center;color:#666;text-indent:0;font-size:.9em}
"""


def cover_bytes(novel):
    """غلاف EPUB خفيف (600 بكسل عرضًا، JPEG) بدل صورة الشير الكبيرة."""
    if not B.has_cover(novel):
        return None
    src = os.path.join(B.ROOT, B.cover_path(novel))
    if not os.path.exists(src):
        return None
    try:
        from PIL import Image
    except Exception:
        alt = os.path.join(B.ROOT, "assets/share/%s.jpg" % novel["slug"])
        return open(alt, "rb").read() if os.path.exists(alt) else None
    im = Image.open(src).convert("RGB")
    w = 600
    h = max(1, round(im.height * w / im.width))
    im = im.resize((w, h), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=82, optimize=True, progressive=True)
    return buf.getvalue()


def build_one(novel, site):
    slug = novel["slug"]
    title = novel["title"]
    author = site.get("author", "حمدي خالد")
    genre = B.genre_label(novel) or ""
    bookid = "urn:uuid:%s" % uuid.uuid5(NS, "seven-chapters/%s" % slug)

    docs = []          # (id, href, title, xhtml)
    docs.append(("cover", "cover.xhtml", "الغلاف",
                 xhtml(title, '<div class="cover"><img src="cover.jpg" alt="%s"/></div>' % esc(title))))
    docs.append(("titlepage", "title.xhtml", title,
                 xhtml(title,
                       '<h1>%s</h1><p class="meta">%s</p>'
                       '<p class="meta">تأليف %s</p>'
                       '<p class="meta">%s</p>'
                       % (esc(title), esc(genre), esc(author), esc(B.chapter_count(len(novel["chapters"])))))))

    for i, c in enumerate(novel["chapters"]):
        sub = c.get("subtitle") or ""
        body = ('<h2>%s</h2>%s\n%s' % (esc(c["title"]),
                                      '<p class="sub">%s</p>' % esc(sub) if sub else "",
                                      paras(B.read_chapter(c["file"]))))
        docs.append(("ch%d" % (i + 1), "ch%d.xhtml" % (i + 1), c["title"], xhtml(c["title"], body)))

    if novel.get("closing"):
        c = novel["closing"]
        docs.append(("closing", "closing.xhtml", c["title"],
                     xhtml(c["title"], '<h2>%s</h2>\n%s' % (esc(c["title"]), paras(B.read_chapter(c["file"]))))))
    if novel.get("lesson"):
        c = novel["lesson"]
        docs.append(("lesson", "lesson.xhtml", c["title"],
                     xhtml(c["title"], '<h2>%s</h2>\n%s' % (esc(c["title"]), paras(B.read_chapter(c["file"]))))))

    # ---------- nav.xhtml
    nav_items = "\n".join('<li><a href="%s">%s</a></li>' % (href, esc(nav_label(_id, t, _x)))
                          for _id, href, t, _x in docs[1:])
    nav = xhtml("المحتويات",
                '<nav epub:type="toc" id="toc" xmlns:epub="http://www.idpf.org/2007/ops">'
                '<h1>المحتويات</h1><ol>%s</ol></nav>' % nav_items)

    # ---------- toc.ncx (للقراء القديمة)
    points = "\n".join(
        '<navPoint id="np%d" playOrder="%d"><navLabel><text>%s</text></navLabel>'
        '<content src="%s"/></navPoint>' % (i + 1, i + 1, esc(nav_label(_id, t, _x)), href)
        for i, (_id, href, t, _x) in enumerate(docs))
    ncx = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="ar">\n'
           '<head><meta name="dtb:uid" content="%s"/></head>\n'
           '<docTitle><text>%s</text></docTitle>\n<navMap>%s</navMap>\n</ncx>\n'
           % (bookid, esc(title), points))

    # ---------- content.opf
    manifest = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
                '<item id="css" href="style.css" media-type="text/css"/>']
    cover_data = cover_bytes(novel)
    if cover_data:
        manifest.append('<item id="cover-img" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>')
    for _id, href, _t, _x in docs:
        manifest.append('<item id="%s" href="%s" media-type="application/xhtml+xml"/>' % (_id, href))
    spine = "\n".join('<itemref idref="%s"/>' % _id for _id, _h, _t, _x in docs)
    desc = B.novel_desc(novel, site, novel["chapters"],
                        sum(len(" ".join(B.read_chapter(c["file"])).split()) for c in novel["chapters"]))
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" '
           'xml:lang="ar" dir="rtl">\n'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
           '<dc:identifier id="bookid">%s</dc:identifier>\n'
           '<dc:title>%s</dc:title>\n<dc:creator>%s</dc:creator>\n'
           '<dc:language>ar</dc:language>\n<dc:description>%s</dc:description>\n'
           '<dc:subject>%s</dc:subject>\n'
           '<dc:publisher>%s</dc:publisher>\n'
           '<meta property="dcterms:modified">%s</meta>\n'
           '<meta name="cover" content="cover-img"/>\n'
           '</metadata>\n<manifest>\n%s\n</manifest>\n'
           '<spine toc="ncx" page-progression-direction="rtl">\n%s\n</spine>\n</package>\n'
           % (bookid, esc(title), esc(author), esc(desc), esc(genre or "رواية"),
              esc(B.SITE_TITLE), STAMP, "\n".join(manifest), spine))

    container = ('<?xml version="1.0" encoding="utf-8"?>\n'
                 '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
                 '<rootfiles><rootfile full-path="OEBPS/content.opf" '
                 'media-type="application/oebps-package+xml"/></rootfiles>\n</container>\n')

    path = os.path.join(OUT, slug + ".epub")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/toc.ncx", ncx, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS, compress_type=zipfile.ZIP_DEFLATED)
        if cover_data:
            z.writestr("OEBPS/cover.jpg", cover_data, compress_type=zipfile.ZIP_STORED)
        for _id, href, _t, x in docs:
            z.writestr("OEBPS/" + href, x, compress_type=zipfile.ZIP_DEFLATED)
    return path, len(docs)


def build_all(data, site):
    """كتاب واحد فيه كل الروايات — للنزول مرة واحدة على أي قارئ كتب."""
    novels = data["novels"]
    author = site.get("author", "حمدي خالد")
    bookid = "urn:uuid:%s" % uuid.uuid5(NS, "seven-chapters/all")
    title = "كل روايات %s — %s" % (B.SITE_TITLE, author)

    cover_path = os.path.join(B.ROOT, "assets", "all-cover.jpg")
    cover_data = open(cover_path, "rb").read() if os.path.exists(cover_path) else None

    docs = [("cover", "cover.xhtml", "الغلاف",
             xhtml(title, '<div class="cover"><img src="cover.jpg" alt="%s"/></div>' % esc(title))),
            ("titlepage", "title.xhtml", "البداية",
             xhtml(title,
                   '<h1>%s</h1><p class="meta">%s رواية قصيرة</p>'
                   '<p class="meta">تأليف %s</p>'
                   '<p class="meta">كل رواية من سبعة إلى ثمانية فصول ونهاية مكتملة ودرس.</p>'
                   % (esc(title), arn(len(novels)), esc(author))))]

    for i, n in enumerate(novels):
        body = ['<h1>%s</h1>' % esc(n["title"]),
                '<p class="meta">%s · تأليف %s</p>' % (esc(B.genre_label(n) or "رواية"), esc(author))]
        for c in n["chapters"]:
            sub = c.get("subtitle") or ""
            body.append('<h2>%s</h2>' % esc(c["title"]))
            if sub:
                body.append('<p class="sub">%s</p>' % esc(sub))
            body.append(paras(B.read_chapter(c["file"])))
        for key in ("closing", "lesson"):
            c = n.get(key)
            if c:
                body.append('<h2>%s</h2>' % esc(c["title"]))
                body.append(paras(B.read_chapter(c["file"])))
        docs.append(("n%d" % (i + 1), "n%d.xhtml" % (i + 1), n["title"],
                     xhtml(n["title"], "\n".join(body))))

    docs.append(("about", "about.xhtml", "عن الموقع",
                 xhtml("عن الموقع",
                       '<h1>عن الموقع</h1>'
                       '<p>هذا الكتاب جُمع من موقع <b>%s</b> — كل روايات %s في مكان واحد، '
                       'تُقرأ على الموقع أو تُنزَّل كتابًا، وتشتغل من غير إنترنت بعد أول زيارة.</p>'
                       '<p class="meta">%s</p>'
                       '<p class="meta">إن وصلتك نسخة من هذا الملف، تقدر تلاقي الباقي على %s</p>'
                       % (esc(B.SITE_TITLE), esc(author), esc(B.BASE_URL), esc(B.BASE_URL)))))
    nav_items = "\n".join('<li><a href="%s">%s</a></li>' % (href, esc(nav_label(_i, t, _x)))
                          for _i, href, t, _x in docs[1:])
    nav = xhtml("المحتويات",
                '<nav epub:type="toc" id="toc" xmlns:epub="http://www.idpf.org/2007/ops">'
                '<h1>المحتويات</h1><ol>%s</ol></nav>' % nav_items)
    points = "\n".join(
        '<navPoint id="np%d" playOrder="%d"><navLabel><text>%s</text></navLabel>'
        '<content src="%s"/></navPoint>' % (i + 1, i + 1, esc(nav_label(_id, t, _x)), href)
        for i, (_id, href, t, _x) in enumerate(docs))
    ncx = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="ar">\n'
           '<head><meta name="dtb:uid" content="%s"/></head>\n'
           '<docTitle><text>%s</text></docTitle>\n<navMap>%s</navMap>\n</ncx>\n'
           % (bookid, esc(title), points))

    manifest = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
                '<item id="css" href="style.css" media-type="text/css"/>']
    for _id, href, _t, _x in docs:
        manifest.append('<item id="%s" href="%s" media-type="application/xhtml+xml"/>' % (_id, href))
    if cover_data:
        manifest.append('<item id="cover-img" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>')
    spine = "\n".join('<itemref idref="%s"/>' % _id for _id, _h, _t, _x in docs)
    desc = "كل روايات %s في كتاب واحد: %s رواية قصيرة، كل واحدة من سبعة إلى ثمانية فصول." % (author, arn(len(novels)))
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" '
           'xml:lang="ar" dir="rtl">\n'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
           '<dc:identifier id="bookid">%s</dc:identifier>\n'
           '<dc:title>%s</dc:title>\n<dc:creator>%s</dc:creator>\n'
           '<dc:language>ar</dc:language>\n<dc:description>%s</dc:description>\n'
           '<dc:subject>روايات قصيرة</dc:subject>\n<dc:publisher>%s</dc:publisher>\n'
           '<meta property="dcterms:modified">%s</meta>\n'
           '%s'
           '</metadata>\n<manifest>\n%s\n</manifest>\n'
           '<spine toc="ncx" page-progression-direction="rtl">\n%s\n</spine>\n</package>\n'
           % (bookid, esc(title), esc(author), esc(desc), esc(B.SITE_TITLE), STAMP,
              ('<meta name="cover" content="cover-img"/>\n' if cover_data else ""),
              "\n".join(manifest), spine))

    container = ('<?xml version="1.0" encoding="utf-8"?>\n'
                 '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
                 '<rootfiles><rootfile full-path="OEBPS/content.opf" '
                 'media-type="application/oebps-package+xml"/></rootfiles>\n</container>\n')

    path = os.path.join(OUT, "seven-chapters-all.epub")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/content.opf", opf, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/toc.ncx", ncx, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS, compress_type=zipfile.ZIP_DEFLATED)
        for _id, href, _t, x in docs:
            z.writestr("OEBPS/" + href, x, compress_type=zipfile.ZIP_DEFLATED)
        if cover_data:
            z.writestr("OEBPS/cover.jpg", cover_data, compress_type=zipfile.ZIP_STORED)
    return path, len(docs)


def main():
    data = B.load()
    site = data["site"]
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for n in data["novels"]:
        path, docs = build_one(n, site)
        total += os.path.getsize(path)
    allpath, alldocs = build_all(data, site)
    print("اتعمل %d ملف EPUB — %d كيلوبايت" % (len(data["novels"]), total // 1024))
    print("الكتاب الجامع: %d قسم — %d كيلوبايت" % (alldocs, os.path.getsize(allpath) // 1024))


if __name__ == "__main__":
    main()

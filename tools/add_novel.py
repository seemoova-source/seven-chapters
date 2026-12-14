#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يضيف رواية واحدة إلى الموقع من ملفها، ثم يعيد بناء الصفحات.

    python3 tools/add_novel.py --docx "/downloads/اسم الرواية.docx" --genre درامية
    python3 tools/add_novel.py --docx "/downloads/اسم الرواية.docx" --update

ما يفعله:
  1. يقرأ ملف الوورد ويستخرج: العنوان، النوع، سطر التعريف، الإهداء، الفصول
     ونصوصها بالحرف، وقسم «الدرس المستفاد» لو موجود.
  2. يكتب نص كل فصل في data/texts/<slug>/chNN.txt (سطر لكل فقرة).
  3. يضيف عنصرًا واحدًا في data/novels.json (أو يحدّث الموجود مع --update).
  4. يحفظ نسخة من الملف في sources/.
  5. يعيد بناء كل الصفحات عبر tools/build_site.py.
  6. يتحقق إن النص المكتوب مطابق لملف الوورد سطرًا بسطر.
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "novels.json")
TEXTS = os.path.join(ROOT, "data", "texts")
AUTHOR = "حمدي خالد"

CHAPTER_RE = re.compile(r"^\s*الفصل\s+\S+\s*$")
TOC_RE = re.compile(r"^\s*\d+\.\s+")
ORNAMENT_RE = re.compile(r"^[\s✦✧✶✷✸★☆❖❖◆◇◈*•]+$")
LESSON_RE = re.compile(r"^\s*(الدرس المستفاد|الدرس|درس مستفاد|الخاتمة)\s*$")
GENRE_RE = re.compile(r"^\s*رواية\s+\S{2,20}\s*$")

TRANSLIT = {
    "ا": "a", "أ": "a", "إ": "a", "آ": "a", "ٱ": "a", "ب": "b", "ت": "t", "ث": "th",
    "ج": "j", "ح": "h", "خ": "kh", "د": "d", "ذ": "dh", "ر": "r", "ز": "z", "س": "s",
    "ش": "sh", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a", "غ": "gh", "ف": "f",
    "ق": "q", "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "و": "w", "ي": "y",
    "ى": "a", "ة": "a", "ء": "", "ئ": "y", "ؤ": "w",
}


def slugify(title):
    s = "".join(TRANSLIT.get(ch, ch) for ch in title)
    s = unicodedata.normalize("NFKD", s)
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s or "novel"


def load_data():
    if os.path.exists(DATA):
        with open(DATA, encoding="utf-8") as f:
            return json.load(f)
    return {"site": {"title": "رواية الـ٧ فصول", "author": AUTHOR,
                     "intro": "روايات جديدة، كل واحدة سبعة فصول ونهاية مكتملة ودرس يخرج من الأحداث. تأليف حمدي خالد."},
            "novels": []}


def save_data(data):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


_PAGE_BREAKS = set()


def paragraphs_from_docx(path):
    """فقرات الملف، مع تسجيل مواضع فواصل الصفحات في _PAGE_BREAKS."""
    global _PAGE_BREAKS
    import docx
    from docx.oxml.ns import qn
    _PAGE_BREAKS = set()
    d = docx.Document(path)
    out = []
    for i, par in enumerate(d.paragraphs):
        out.append(par.text)
        for br in par._p.findall(".//" + qn("w:br")):
            if br.get(qn("w:type")) == "page":
                _PAGE_BREAKS.add(i)
    return out


def paragraphs_from_txt(path):
    with open(path, encoding="utf-8") as f:
        return [ln.rstrip("\n") for ln in f]


def is_subtitle(t):
    """سطر قصير بلا علامة نهاية يقع أول الفصل بعد الزخرفة: عنوان فرعي."""
    s = t.strip()
    if not s or len(s) > 45:
        return False
    if s[-1] in ".؟!:»…":
        return False
    if s[0] in "«–—-":
        return False
    return True


def short_line(text, limit=108):
    t = text.strip()
    m = re.match(r"(.{12,%d}?[.؟!])(?=\s|$)" % limit, t)
    if m:
        return m.group(1)
    cut = t[:limit]
    i = max(cut.rfind("،"), cut.rfind("؛"), cut.rfind(","))
    if i > 45:
        return t[:i + 1] + "…"
    return t[:limit].rsplit(" ", 1)[0] + "…"


def parse(path):
    """يستخرج بنية الرواية من ملف الوورد/النص."""
    global _PAGE_BREAKS
    _PAGE_BREAKS = set()
    paras = paragraphs_from_docx(path) if path.lower().endswith(".docx") else paragraphs_from_txt(path)
    ne = [(i, t.strip()) for i, t in enumerate(paras) if t.strip()]
    if not ne:
        raise SystemExit("الملف فاضي: " + path)

    # فهرس المحتويات: سطر «الفهرس» ثم سطور مرقّمة — يُستبعد من النص
    toc_titles, toc_span = [], None
    toc_k = next((k for k, (i, t) in enumerate(ne) if t == "الفهرس"), None)
    if toc_k is not None:
        j = toc_k + 1
        while j < len(ne) and TOC_RE.match(ne[j][1]):
            toc_titles.append(TOC_RE.sub("", ne[j][1]).strip())
            j += 1
        if toc_titles:
            toc_span = (toc_k, j)
            ne = [(i, t) for k2, (i, t) in enumerate(ne) if not (toc_k <= k2 < j)]
    toc_set = set(toc_titles)

    # العنوان: أول سطر ليس زخرفة ولا كلمة «رواية»
    title_k, title = None, None
    for k, (i, t) in enumerate(ne):
        if ORNAMENT_RE.match(t) or t in ("رواية", "رواية قصيرة"):
            continue
        title_k, title = k, t
        break
    if not title:
        raise SystemExit("مش لاقي عنوان الرواية في الملف")

    def after_page_break(k):
        i = ne[k][0]
        prev = ne[k - 1][0] if k > 0 else -1
        return any(j in _PAGE_BREAKS for j in range(prev, i))

    # بدايات الفصول: عنوان «الفصل …» أو بداية صفحة جديدة
    starts = []
    for k, (i, t) in enumerate(ne):
        if k <= title_k:
            continue
        if LESSON_RE.match(t) or t == title:
            continue
        if CHAPTER_RE.match(t):
            ttl = ne[k + 1][1] if k + 1 < len(ne) else ""
            if ORNAMENT_RE.match(ttl):
                ttl = ""
            starts.append((k, t, ttl))
        elif toc_set:
            if t in toc_set and after_page_break(k):
                starts.append((k, "", t))
        elif after_page_break(k) and len(t) <= 60 and is_subtitle(t):
            starts.append((k, "", t))
    if not starts:
        raise SystemExit("مش لاقي أي «الفصل الأول» في الملف")

    # المقدمة بين العنوان وأول فصل: النوع، سطر التعريف، الإهداء
    first_ch = starts[0][0]
    head = [t for k, (i, t) in enumerate(ne) if title_k < k < first_ch and not ORNAMENT_RE.match(t)]
    dedication = [t for t in head if t.startswith("إلى") or t.startswith("وإلى")]
    genre, tagline = "", ""
    for t in head:
        if t in ("تأليف", AUTHOR, "رواية", "رواية قصيرة") or t in dedication or t == title:
            continue
        if GENRE_RE.match(t):
            genre = re.sub(r"^رواية\s+", "", t).strip()
        elif len(t) <= 70 and not tagline:
            tagline = t

    chapters, lesson, closing, end = [], None, None, []
    for n, (k, label, ttl) in enumerate(starts):
        stop_k = starts[n + 1][0] if n + 1 < len(starts) else len(ne)
        s = k + 1
        if label and s < stop_k and ne[s][1] == ttl:
            s += 1
        while s < stop_k and ORNAMENT_RE.match(ne[s][1]):
            s += 1
        body = [t for i, t in ne[s:stop_k] if t.strip() and not ORNAMENT_RE.match(t)]

        # «الخاتمة» و«الدرس المستفاد» في آخر الرواية: كل واحد قسم لوحده
        if n + 1 == len(starts):
            cuts = [j for j, t in enumerate(body) if LESSON_RE.match(t)]
            # عنوانين متكررين ورا بعض بيتحسبوا عنوان واحد
            ded = []
            for j in cuts:
                if ded and body[ded[-1]].strip() == body[j].strip():
                    continue
                ded.append(j)
            cuts = ded
            if cuts:
                def clean(paras):
                    out = [t for t in paras if t.strip() and not ORNAMENT_RE.match(t)]
                    return [t for t in out if t.strip() != title
                            and not t.strip().startswith("تأليف") and t.strip() != "تمت"]
                if len(cuts) >= 2:
                    a, b = cuts[0], cuts[1]
                    closing = {"title": body[a].strip(), "paras": clean(body[a + 1:b])}
                    lesson = {"title": body[b].strip(), "paras": clean(body[b + 1:])}
                else:
                    a = cuts[0]
                    closing = None
                    lesson = {"title": body[a].strip(), "paras": clean(body[a + 1:])}
                body = body[:cuts[0]]

        # آخر سطرين «تمت» و«تأليف حمدي خالد»
        while body and (body[-1].strip() in ("تمت", AUTHOR, title) or body[-1].strip().startswith("تأليف")):
            end.insert(0, body.pop().strip())

        sub = ""
        if body and is_subtitle(body[0]):
            sub = body.pop(0).strip()
        chapters.append({"label": label, "title": ttl, "subtitle": sub, "paras": body})

    return {"title": title, "dedication": dedication, "chapters": chapters,
            "lesson": lesson, "closing": closing, "genre": genre, "tagline": tagline,
            "end": [e for e in (end or ["تمت"]) if e != title], "all": [t for i, t in ne]}


def optimize_cover(rel):
    """يخفّف الغلاف إلى webp (نفس المقاس والشكل) لو الملف موجود. يرجّع المسار المستخدم."""
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        return rel
    if path.lower().endswith(".webp"):
        return rel
    try:
        from PIL import Image
    except ImportError:
        return rel
    out = os.path.splitext(rel)[0] + ".webp"
    out_path = os.path.join(ROOT, out)
    im = Image.open(path).convert("RGB")
    if im.width > 900:
        im = im.resize((900, round(im.height * 900 / im.width)), Image.LANCZOS)
    im.save(out_path, "WEBP", quality=84, method=6)
    print("الغلاف:", out, "%.0f KB" % (os.path.getsize(out_path) / 1024))
    return out


def add(args):
    data = load_data()
    parsed = parse(args.docx)
    title = args.title or parsed["title"]
    if args.title and parsed["title"] != args.title:
        raise SystemExit("عنوان الملف «%s» مش مطابق للاسم المطلوب «%s»" % (parsed["title"], args.title))

    existing = next((n for n in data["novels"] if n["title"] == title), None)
    if existing and not args.update:
        raise SystemExit("الرواية موجودة بالفعل: %s  (استخدم --update لتحديث نسختها)" % title)

    if existing:
        order, slug = existing["order"], existing["slug"]
    else:
        order = max([n.get("order", 0) for n in data["novels"]] + [0]) + 1
        slug = args.slug or "%02d-%s" % (order, slugify(title))
        if any(n["slug"] == slug for n in data["novels"]):
            raise SystemExit("الـ slug مستخدم بالفعل: " + slug)

    total = sum(len(c["paras"]) for c in parsed["chapters"])

    # نصوص الفصول: ملف لكل فصل، سطر لكل فقرة، بالحرف
    outdir = os.path.join(TEXTS, slug)
    os.makedirs(outdir, exist_ok=True)
    chapters = []
    for i, c in enumerate(parsed["chapters"], 1):
        rel = "data/texts/%s/ch%02d.txt" % (slug, i)
        with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as f:
            f.write("\n".join(c["paras"]) + "\n")
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            back = [ln.rstrip("\n") for ln in f if ln.strip()]
        if back != [p for p in c["paras"] if p.strip()]:
            raise SystemExit("فرق بين ملف الوورد والنص المكتوب في الفصل %d" % i)
        chapters.append({"label": c["label"], "title": c["title"],
                         "subtitle": c.get("subtitle", ""), "file": rel})

    closing = None
    if parsed.get("closing"):
        rel = "data/texts/%s/closing.txt" % slug
        with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as f:
            f.write("\n".join(parsed["closing"]["paras"]) + "\n")
        closing = {"title": parsed["closing"]["title"], "file": rel}

    lesson = None
    if parsed["lesson"]:
        rel = "data/texts/%s/lesson.txt" % slug
        with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as f:
            f.write("\n".join(parsed["lesson"]["paras"]) + "\n")
        lesson = {"title": parsed["lesson"]["title"], "file": rel}

    # نحفظ نسخة من ملف المصدر جوه المستودع
    os.makedirs(os.path.join(ROOT, "sources"), exist_ok=True)
    ext = os.path.splitext(args.docx)[1].lower()
    source_rel = "sources/%s%s" % (slug, ext)
    shutil.copyfile(args.docx, os.path.join(ROOT, source_rel))

    cover = args.cover or (existing["cover"] if existing else "covers/%s-front.png" % slug)
    cover = optimize_cover(cover)

    genre = args.genre or parsed["genre"] or (existing or {}).get("genre", "")
    tagline = args.tagline or parsed["tagline"] or short_line(parsed["chapters"][0]["paras"][0])

    if existing:
        existing.update({"chapters": chapters, "dedication": parsed["dedication"],
                         "end": parsed["end"], "lesson": lesson, "closing": closing,
                         "source": source_rel,
                         "genre": genre, "tagline": tagline})
        if args.cover:
            existing["cover"] = cover
        novel = existing
        print("تم تحديث: %s  (%s)  %d فصل / %d فقرة" % (title, slug, len(chapters), total))
    else:
        novel = {"slug": slug, "title": title, "tagline": tagline, "genre": genre,
                 "cover": cover, "dedication": parsed["dedication"],
                 "added": args.date or datetime.date.today().isoformat(),
                 "order": order, "source": source_rel, "end": parsed["end"],
                 "lesson": lesson, "closing": closing, "chapters": chapters}
        data["novels"].append(novel)
        print("تمت إضافة: %s  (%s)  %d فصل / %d فقرة" % (title, slug, len(chapters), total))
    save_data(data)

    print("النوع:", genre or "—", "| الغلاف:", novel["cover"],
          "→", "موجود" if os.path.exists(os.path.join(ROOT, novel["cover"])) else "ناقص (إطار مؤقت)")
    if closing:
        print("قسم الخاتمة:", closing["title"], len(parsed["closing"]["paras"]), "فقرة")
    if lesson:
        print("قسم الدرس المستفاد:", lesson["title"], len(parsed["lesson"]["paras"]), "فقرة")

    if not args.data_only:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import build_site
        build_site.build()
        print("صفحة الرواية: n/%s.html" % slug)

    if args.publish:
        publish(("تحديث رواية: " if existing else "إضافة رواية: ") + title)
    return novel


def publish(msg):
    def run(cmd):
        print("$", " ".join(cmd))
        subprocess.run(cmd, cwd=ROOT, check=True)
    run(["git", "add", "-A"])
    run(["git", "commit", "-m", msg])
    run(["git", "pull", "--rebase", "--autostash", "origin", "main"])
    run(["git", "push", "origin", "main"])


def main():
    ap = argparse.ArgumentParser(description="إضافة رواية إلى موقع رواية الـ٧ فصول")
    ap.add_argument("--docx", required=True, help="ملف الرواية (docx أو txt)")
    ap.add_argument("--title", help="اسم الرواية إن اختلف عن الملف")
    ap.add_argument("--slug", help="اسم مختصر للرابط (اختياري)")
    ap.add_argument("--tagline", help="سطر التعريف في الكارت")
    ap.add_argument("--genre", help="نوع الرواية: درامية، تاريخية، فانتازيا…")
    ap.add_argument("--cover", help="مسار الغلاف داخل المستودع، مثال covers/xx-front.png")
    ap.add_argument("--date", help="تاريخ الإضافة YYYY-MM-DD (افتراضيًا النهاردة)")
    ap.add_argument("--update", action="store_true", help="استبدل نسخة موجودة بنفس الاسم")
    ap.add_argument("--data-only", action="store_true", help="أضف للملف بدون بناء")
    ap.add_argument("--publish", action="store_true", help="commit + push بعد البناء")
    add(ap.parse_args())


if __name__ == "__main__":
    main()

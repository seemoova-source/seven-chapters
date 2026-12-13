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
LESSON_RE = re.compile(r"^\s*(الدرس المستفاد|الدرس|الخاتمة)\s*$")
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


def paragraphs_from_docx(path):
    import docx
    return [p.text for p in docx.Document(path).paragraphs]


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
    paras = paragraphs_from_docx(path) if path.lower().endswith(".docx") else paragraphs_from_txt(path)
    ne = [(i, t) for i, t in enumerate(paras) if t.strip()]
    if not ne:
        raise SystemExit("الملف فاضي: " + path)

    # العنوان: أول سطر ليس زخرفة وليس كلمة «رواية» (المؤشرات كلها في نفس القائمة المضغوطة)
    title_k, title = None, None
    for k, (i, t) in enumerate(ne):
        s = t.strip()
        if ORNAMENT_RE.match(s) or s == "رواية":
            continue
        title_k, title = k, s
        break
    if not title:
        raise SystemExit("مش لاقي عنوان الرواية في الملف")

    # بدايات الفصول
    starts = []
    for k, (i, t) in enumerate(ne):
        if CHAPTER_RE.match(t):
            ttl = ne[k + 1][1].strip() if k + 1 < len(ne) else ""
            orn = ne[k + 2][1].strip() if k + 2 < len(ne) else ""
            if ORNAMENT_RE.match(orn):
                starts.append((k, t.strip(), ttl))
    if not starts:
        raise SystemExit("مش لاقي أي «الفصل الأول» في الملف")

    # المقدمة بين العنوان وأول فصل: النوع، سطر التعريف، الإهداء
    first_ch = starts[0][0]
    head = [t.strip() for k, (i, t) in enumerate(ne) if title_k < k < first_ch and not ORNAMENT_RE.match(t.strip())]
    dedication = [t for t in head if t.startswith("إلى") or t.startswith("وإلى")]
    genre, tagline = "", ""
    for t in head:
        if t in ("تأليف", AUTHOR, "رواية") or t in dedication:
            continue
        if GENRE_RE.match(t):
            genre = re.sub(r"^رواية\s+", "", t).strip()
        elif len(t) <= 70 and not tagline:
            tagline = t

    chapters, lesson = [], None
    for n, (k, label, ttl) in enumerate(starts):
        stop_k = starts[n + 1][0] if n + 1 < len(starts) else len(ne)
        body = [t for i, t in ne[k + 3:stop_k] if t.strip()]

        # «الدرس المستفاد» / «الخاتمة» في آخر الرواية: قسم لوحده
        if n + 1 == len(starts):
            cut = next((j for j, t in enumerate(body) if LESSON_RE.match(t)), None)
            if cut is not None:
                rest = [t for t in body[cut + 1:] if t.strip() and not ORNAMENT_RE.match(t.strip())]
                rest = [t for t in rest if t.strip() not in ("تمت", "تأليف", AUTHOR, title)]
                lesson = {"title": body[cut].strip(), "paras": rest}
                body = body[:cut]

        # آخر سطرين «تمت» و«تأليف حمدي خالد»
        end = []
        while body and body[-1].strip() in ("تمت", "تأليف", AUTHOR, title):
            end.insert(0, body.pop().strip())

        sub = ""
        if body and is_subtitle(body[0]):
            sub = body.pop(0).strip()
        chapters.append({"label": label, "title": ttl, "subtitle": sub, "paras": body})

    return {"title": title, "dedication": dedication, "chapters": chapters,
            "lesson": lesson, "genre": genre, "tagline": tagline,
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
                         "end": parsed["end"], "lesson": lesson, "source": source_rel,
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
                 "lesson": lesson, "chapters": chapters}
        data["novels"].append(novel)
        print("تمت إضافة: %s  (%s)  %d فصل / %d فقرة" % (title, slug, len(chapters), total))
    save_data(data)

    print("النوع:", genre or "—", "| الغلاف:", novel["cover"],
          "→", "موجود" if os.path.exists(os.path.join(ROOT, novel["cover"])) else "ناقص (إطار مؤقت)")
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

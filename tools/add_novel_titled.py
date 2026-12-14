#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إضافة رواية ملفها بيسمّي الفصول بعنوانها بس (من غير سطر «الفصل الأول»)
وفهرسها من غير أرقام.

    python3 tools/add_novel_titled.py --docx "..." --slug 74-qafaz --genre "رواية مسرحية" --cover covers/74-qafaz-front.webp

بيتحقق إن كل فقرة في الملف اتكتبت بالحرف، ومبيكتبش أي حاجة مش موجودة في الملف.
"""
import argparse, datetime, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_novel as A

END_MARKERS = ("تمت", "تمّت")
ORDINAL = ["الفصل الأول", "الفصل الثاني", "الفصل الثالث", "الفصل الرابع",
           "الفصل الخامس", "الفصل السادس", "الفصل السابع", "الفصل الثامن"]
SKIP_LINES = ("إهداء", "الإهداء", "الفهرس", "فهرس المحتويات")


def split_lines(paras):
    out = []
    for p in paras:
        out.extend(x.strip() for x in p.split("\n") if x.strip())
    return out


def build(path):
    paras = A.paragraphs_from_docx(path)
    ne = [(i, t.strip()) for i, t in enumerate(paras) if t.strip()]
    if not ne:
        raise SystemExit("الملف فاضي")

    title_k = next(k for k, (i, t) in enumerate(ne)
                   if not A.ORNAMENT_RE.match(t) and t not in ("رواية", "رواية قصيرة"))
    title = ne[title_k][1]

    toc_k = next((k for k, (i, t) in enumerate(ne) if t in ("الفهرس", "فهرس المحتويات", "المحتويات")), None)
    if toc_k is None:
        raise SystemExit("مفيش «الفهرس» في الملف")
    toc, j = [], toc_k + 1
    while j < len(ne):
        t = ne[j][1]
        if A.ORNAMENT_RE.match(t):
            j += 1
            continue
        if len(t) > 60 or t[-1] in ".؟!:»…":
            break
        # سطر الفهرس ممكن يبدأ برقم الفصل بالأرقام العربية أو اللاتينية
        t = re.sub(r"^[\s\u0660-\u0669\u06f0-\u06f9\d]+[\s.\-–]*", "", t).strip()
        if not t or t in toc:
            break
        toc.append(t)
        j += 1
    if not toc:
        raise SystemExit("الفهرس طلع فاضي")

    # بداية كل قسم: أول ظهور لعنوان من الفهرس بعد الفهرس
    starts, pos = [], j
    for t in toc:
        k = next((x for x in range(pos, len(ne)) if ne[x][1] == t), None)
        if k is None:
            raise SystemExit("مش لاقي بداية القسم: " + t)
        starts.append(k)
        pos = k + 1

    sections = []
    for n, k in enumerate(starts):
        stop = starts[n + 1] if n + 1 < len(starts) else len(ne)
        body = []
        for x in range(k + 1, stop):
            t = ne[x][1]
            if A.ORNAMENT_RE.match(t) or t in END_MARKERS or t.startswith("تأليف"):
                continue
            body.append(t)
        sections.append({"title": ne[k][1], "paras": body, "head": k})

    lesson_t = next((s for s in sections if A.LESSON_RE.match(s["title"])), None)
    rest = [s for s in sections if s is not lesson_t]
    if lesson_t is None or len(rest) < 2:
        raise SystemExit("لازم فصول + خاتمة + الدرس المستفاد")
    closing = rest[-1]
    chapters = rest[:-1]

    head = [t for k, (i, t) in enumerate(ne) if title_k < k < toc_k and not A.ORNAMENT_RE.match(t)]
    dedication = split_lines([t for t in head if t.startswith("إلى") or t.startswith("وإلى")])
    genre = tagline = ""
    for t in head:
        if t in ("تأليف", A.AUTHOR, title) or t in dedication or t in SKIP_LINES:
            continue
        if t.startswith("تأليف"):
            continue
        if A.GENRE_RE.match(t):
            genre = t
        elif len(t) <= 70 and not tagline:
            tagline = t

    # كل فقرة في الملف لازم تكون اتستهلكت في مكان واحد
    used = {ne[title_k][0], ne[toc_k][0]}
    used |= {ne[k][0] for k in range(toc_k + 1, j)}
    used |= {ne[s["head"]][0] for s in sections}
    for s in sections:
        used |= {ne[x][0] for x in range(s["head"] + 1, s["head"] + 1 + 0)}
    for k, (i, t) in enumerate(ne):
        if k <= title_k or k == toc_k or toc_k < k < j or k in starts:
            continue
        if A.ORNAMENT_RE.match(t) or t in END_MARKERS or t.startswith("تأليف") or t in SKIP_LINES:
            continue
        used.add(i)
    def structural(t):
        return (A.ORNAMENT_RE.match(t) or t in END_MARKERS
                or t.startswith("تأليف") or t in SKIP_LINES)

    missing = [t for i, t in ne if i not in used and not structural(t)]
    if missing:
        raise SystemExit("فقرات مش داخلة في أي قسم: %s" % [m[:60] for m in missing[:5]])

    return {"title": title, "genre": genre, "tagline": tagline, "dedication": dedication,
            "chapters": chapters, "closing": closing, "lesson": lesson_t}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx", required=True)
    ap.add_argument("--slug", required=True)
    ap.add_argument("--genre", default="")
    ap.add_argument("--cover", default="")
    ap.add_argument("--back", default="")
    args = ap.parse_args()

    st = build(args.docx)
    data = A.load_data()
    if any(n["slug"] == args.slug or n["title"] == st["title"] for n in data["novels"]):
        raise SystemExit("الرواية موجودة بالفعل")

    outdir = os.path.join(A.TEXTS, args.slug)
    os.makedirs(outdir, exist_ok=True)
    def write(rel, paras, name):
        path = os.path.join(A.ROOT, rel)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(paras) + "\n")
        with open(path, encoding="utf-8") as f:
            back = [ln.rstrip("\n") for ln in f if ln.strip()]
        if back != [p for p in paras if p.strip()]:
            raise SystemExit("فرق بين الملف والنص المكتوب: " + name)
        return rel

    chapters = []
    for i, c in enumerate(st["chapters"], 1):
        rel = write("data/texts/%s/ch%02d.txt" % (args.slug, i), c["paras"], "الفصل %d" % i)
        # «الفصل الأول» سطر تصميم فوق عنوان الفصل (مش من نص الرواية)
        chapters.append({"label": ORDINAL[i - 1] if i <= len(ORDINAL) else "", "title": c["title"],
                         "subtitle": "", "file": rel})
    closing = {"title": st["closing"]["title"],
               "file": write("data/texts/%s/closing.txt" % args.slug, st["closing"]["paras"], "الخاتمة")}
    lesson = {"title": st["lesson"]["title"],
              "file": write("data/texts/%s/lesson.txt" % args.slug, st["lesson"]["paras"], "الدرس")}

    os.makedirs(os.path.join(A.ROOT, "sources"), exist_ok=True)
    src_rel = "sources/%s.docx" % args.slug
    shutil.copyfile(args.docx, os.path.join(A.ROOT, src_rel))

    order = max(n.get("order", 0) for n in data["novels"]) + 1
    novel = {"slug": args.slug, "title": st["title"],
             "tagline": st["tagline"] or A.short_line(st["chapters"][0]["paras"][0]),
             "genre": args.genre or st["genre"], "cover": args.cover,
             "dedication": st["dedication"], "added": datetime.date.today().isoformat(),
             "order": order, "source": src_rel, "end": ["تمت"],
             "lesson": lesson, "closing": closing, "chapters": chapters}
    if args.back:
        novel["back"] = args.back
    data["novels"].append(novel)
    A.save_data(data)
    print("تمت إضافة: %s (%s) %d فصل" % (st["title"], args.slug, len(chapters)))
    print("الخاتمة:", closing["title"], len(st["closing"]["paras"]), "فقرة | الدرس:", len(st["lesson"]["paras"]), "فقرة")
    print("الإهداء:", len(st["dedication"]), "سطر | النوع:", novel["genre"], "| التعريف:", novel["tagline"])


if __name__ == "__main__":
    main()

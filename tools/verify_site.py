#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يتأكد إن كل سطر في ملفات الوورد ظاهر بالحرف في صفحات الموقع.

    python3 tools/verify_site.py                      # يتأكد من كل رواية عندها ملف مصدر
    python3 tools/verify_site.py --docx ملف.docx --title "اسم الرواية"

بيقارن كل فقرة في الملف بالصفحة المبنية n/<slug>.html، وبيطبع أي سطر ناقص.
"""
import argparse, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOC_RE = re.compile(r"^\s*\d+\.\s+")
ORNAMENT_RE = re.compile(r"^[\s✦✧✶✷✸★☆❖◆◇◈*•]+$")


def paragraphs(path):
    if path.lower().endswith(".docx"):
        import docx
        return [p.text for p in docx.Document(path).paragraphs]
    with open(path, encoding="utf-8") as f:
        return [ln.rstrip("\n") for ln in f]


def check(docx_path, novel):
    page_path = os.path.join(ROOT, "n", novel["slug"] + ".html")
    with open(page_path, encoding="utf-8") as f:
        page = html.unescape(f.read())
    # فقرة فيها فاصل سطر جوه الوورد بتتطبع في الصفحة سطر سطر، فبنقارن كل سطر لوحده
    ps = [ln.strip() for p in paragraphs(docx_path) for ln in p.split("\n")]
    LABELS = {"رواية", "رواية قصيرة", "تأليف", "حمدي خالد", "تمت", "تمّت",
              "إهداء", "الإهداء", "الفهرس", "فهرس المحتويات", "المحتويات"}
    TOC_HEADINGS = {"الفهرس", "فهرس المحتويات", "المحتويات"}
    section_titles = {c.get("title", "") for c in novel.get("chapters", [])}
    section_titles |= {(novel.get("closing") or {}).get("title", ""),
                       (novel.get("lesson") or {}).get("title", ""),
                       "الخاتمة", "خاتمة", "الدرس المستفاد", "درس مستفاد"}
    # سطور فهرس المحتويات مش نص رواية: الصفحة بتعمل فهرسها بنفسها
    body, in_toc = [], False
    for p in ps:
        if p in TOC_HEADINGS:
            in_toc = True
            continue
        if in_toc:
            if not p:
                continue
            q = re.sub(r"^[\s\u0660-\u0669\u06f0-\u06f9\d.\-–]+", "", p).strip()
            if re.match(r"^[\d\u0660-\u0669\s.\-–]+$", p) or q in section_titles or p in section_titles:
                continue
            in_toc = False
        body.append(p)
    # سطر النوع («رواية فولكلورية»…) بيانات وصفية مش نص رواية، وبيتغيّر مع دمج الأنواع
    GENRE_LINE = re.compile(r"^رواية\s+[^\s.،]{2,20}(\s+[^\s.،]{2,20}){0,2}$")
    ps = [p for p in body if p and not TOC_RE.match(p) and not ORNAMENT_RE.match(p)
          and p not in LABELS and not p.startswith("تأليف") and not GENRE_LINE.match(p)]
    missing = [p for p in ps if p not in page]
    return len(ps), missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx")
    ap.add_argument("--title")
    args = ap.parse_args()

    data = json.load(open(os.path.join(ROOT, "data", "novels.json"), encoding="utf-8"))
    novels = data["novels"]

    if args.docx:
        target = next((n for n in novels if n["title"] == args.title), None)
        if not target:
            raise SystemExit("الرواية مش موجودة في الملف: %s" % args.title)
        total, missing = check(args.docx, target)
        print("%s: %d سطر، ناقص %d" % (target["title"], total, len(missing)))
        for m in missing[:10]:
            print("   -", m[:80])
        return 0 if not missing else 1

    bad = 0
    for n in novels:
        src = n.get("source")
        if not src or not os.path.exists(os.path.join(ROOT, src)):
            print("— %-22s (مفيش ملف مصدر محفوظ)" % n["title"])
            continue
        total, missing = check(os.path.join(ROOT, src), n)
        bad += len(missing)
        print("%s %-22s %4d سطر، ناقص %d" % ("OK " if not missing else "!! ", n["title"], total, len(missing)))
        for m in missing[:5]:
            print("     -", m[:80])
    print("الإجمالي الناقص:", bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())

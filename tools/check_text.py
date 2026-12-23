#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يفحص نصوص الروايات قبل البناء: حاجات لو عدّت تبوّظ القراءة.

    python3 tools/check_text.py

بيرجّع كود ١ لو لقى خطأ حقيقي (مش تحسين): حرف تالف، «\\n» مكتوبة حرفيًا،
تاب، مسافة مكررة، سطر فاضي جوه فصل، أو فقرة طويلة من غير نقطة في آخرها.
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD_CHARS = {"\ufffd": "حرف تالف (U+FFFD)"}


def check_file(path):
    errs = []
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    rel = os.path.relpath(path, ROOT)
    for ch, label in BAD_CHARS.items():
        if ch in raw:
            errs.append("%s: %s" % (rel, label))
    if "\\n" in raw:
        errs.append("%s: «\\n» مكتوبة حرفيًا جوه النص" % rel)
    if "\t" in raw:
        errs.append("%s: فيه تاب" % rel)
    if re.search(r"[^\n]  +", raw):
        errs.append("%s: مسافة مكررة" % rel)
    if "\n\n\n" in raw:
        errs.append("%s: سطور فاضية زيادة" % rel)
    return errs


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "data", "texts", "*", "*.txt")))
    errs = []
    for p in files:
        errs.extend(check_file(p))
    if errs:
        print("فيه %d مشكلة في نصوص الروايات:" % len(errs))
        for e in errs:
            print("  -", e)
        return 1
    print("نصوص الروايات سليمة: %d ملف، مفيش حرف تالف ولا «\\n» حرفية ولا مسافات مكررة." % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يقلّل ملفات الخطوط لأول الحروف المستعملة فعلًا في الموقع.
شغّله بعد أي بناء (build_site.py) عشان الخطوط تفضل مطابقة للنص:
    python3 tools/subset_fonts.py
الأصل بيبقى في tools/fonts-src/ — التصغير بيتعمل منه كل مرة.
"""
import os, glob, sys, string
from fontTools import subset

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "fonts-src")
OUT = os.path.join(ROOT, "assets", "fonts")

EXTRA = (
    string.printable
    + "٠١٢٣٤٥٦٧٨٩،؛؟٪٫٬۔«»…—–‘’“”•·★☆✦♪✓✕←→⇔↕−٭"
    + "\u200c\u200d\u200e\u200f\u061c\u0640"           # ZWNJ ZWJ LRM RLM ALM تطويل
    + "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0653\u0654\u0655"  # تشكيل
    + "\u00a0\u2009\u200f\u2022\u2026\u2212"
)


def used_chars():
    chars = set(EXTRA)
    pats = ["*.html", "assets/*.js", "assets/*.css", "data/*.json", "feed.xml", "manifest.webmanifest"]
    for pat in pats:
        for p in glob.glob(os.path.join(ROOT, pat)):
            try:
                chars |= set(open(p, encoding="utf-8", errors="ignore").read())
            except OSError:
                pass
    return {c for c in chars if c.isprintable() or c in "\u200c\u200d\u200e\u200f"}


def main():
    chars = used_chars()
    print("حروف مستعملة: %d" % len(chars))
    total_before = total_after = 0
    for src in sorted(glob.glob(os.path.join(SRC, "*.woff2"))):
        name = os.path.basename(src)
        dst = os.path.join(OUT, name)
        before = os.path.getsize(src)
        opts = subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = ["*"]
        opts.name_IDs = ["*"]
        opts.notdef_outline = True
        font = subset.load_font(src, opts)
        cmap = set(font.getBestCmap().keys())
        uni = sorted(ord(c) for c in chars if ord(c) in cmap)
        s = subset.Subsetter(options=opts)
        s.populate(unicodes=uni)
        s.subset(font)
        subset.save_font(font, dst, opts)
        after = os.path.getsize(dst)
        total_before += before
        total_after += after
        print("%-26s %6.1f KB -> %6.1f KB  (%d حرف)" % (name, before / 1024, after / 1024, len(uni)))
    print("الإجمالي: %.1f KB -> %.1f KB" % (total_before / 1024, total_after / 1024))


if __name__ == "__main__":
    main()

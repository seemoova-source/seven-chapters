# -*- coding: utf-8 -*-
"""يعمل نسخ صغيرة من أغلفة الروايات عشان الصفحة تفتح أسرع على الموبايل.

    python3 tools/make_thumbs.py
"""
import json, os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "covers", "thumbs")
SIZES = (320, 480)


def main():
    os.makedirs(OUT, exist_ok=True)
    data = json.load(open(os.path.join(ROOT, "data", "novels.json"), encoding="utf-8"))
    made = 0
    for n in data["novels"]:
        c = n.get("cover") or ""
        stem = os.path.splitext(c)[0]
        src = None
        for cand in (stem + ".webp", stem + ".png", stem + ".jpg", c):
            if cand and os.path.exists(os.path.join(ROOT, cand)):
                src = os.path.join(ROOT, cand)
                break
        if not src:
            continue
        im = Image.open(src).convert("RGB")
        for w in SIZES:
            dst = os.path.join(OUT, "%s-%d.webp" % (n["slug"], w))
            if os.path.exists(dst):
                continue
            h = round(im.height * w / im.width)
            im.resize((w, h), Image.LANCZOS).save(dst, "WEBP", quality=80, method=6)
            made += 1
    print("صور صغيرة اتعملت:", made, "| المجلد:", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يستخرج كلمات كل رواية المميزة (الموضوع) من نصها نفسه ويكتبها في data/topics.json.

الفكرة: القارئ ممكن يفتكر «رواية عن مركب وصياد» ومش فاكر الاسم. الكلمات دي
بتتحسب من نص الرواية (tf × ندرتها بين الروايات)، فبتبقى كلمات الموضوع مش
كلمات عامة زي «قال» و«كان».

    python3 tools/make_topics.py            # يكتب data/topics.json
    python3 tools/make_topics.py --show 5   # يطبع كلمات أول ٥ روايات للمراجعة
"""
import argparse
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "topics.json")

STOP = set("""
من في على إلى عن مع هذا هذه ذلك تلك التي الذي الذين اللذين كان كانت يكون تكون
يكونوا كانوا كل بعض غير بين قبل بعد حتى أو ثم لكن إذا لو لم لن ما لا إن أن
أنه أنها إنه إنها هو هي هم هن أنا أنت أنتم نحن كنا كنت كانوا قد لقد كما كذلك
هناك هنا أي أية أيضا أيضا جدا فقط ليس ليست شيئا شيء أشياء واحد واحدة اثنين
اليوم أمس غدا الآن بعدين حين وقت مرة مرات قال قالت قالوا يقول تقول يقولون
كانت يكن أكون تكونون نفس نفسها نفسه نفسي عليه عليها عليهم إليه إليها إليهم
منه منها منهم فيه فيها فيهم له لها لهم به بها بهم منهما عليهما معه معها
عند عندما عندما حيث بينما لأن كي لكي سوف سوى إلا إالا ولا ولم ولو وكان
بعد قبل فوق تحت أمام خلف حول دون بدون ضد نحو خلال عبر حتى لك لكنه لكنها
يا أيها أيها لهذا لهذه بذلك بذلك وهناك وكانت وأيضا كذلك هناك هنالك
ثم هناك بعض جميع معظم أكثر أقل كثير قليل جدا ربما لعله لعل كأن كأنه
""".split())

WORD_RE = re.compile(r"[\u0621-\u064A\u0660-\u0669]{3,}")


def norm(w):
    w = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", w)
    w = re.sub(r"[أإآٱ]", "ا", w)
    return w.replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")


def tokens(text):
    text = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", text)
    for raw in WORD_RE.findall(text):
        n = norm(raw)
        if len(n) < 4 or n in STOP:
            continue
        yield n, raw


def novel_text(novel):
    parts = []
    for c in novel.get("chapters", []):
        p = os.path.join(ROOT, c["file"])
        if os.path.exists(p):
            parts.append(open(p, encoding="utf-8").read())
    for key in ("closing", "lesson"):
        if novel.get(key):
            p = os.path.join(ROOT, novel[key]["file"])
            if os.path.exists(p):
                parts.append(open(p, encoding="utf-8").read())
    return "\n".join(parts)


def build(novels, keep=12, max_df=12, min_tf=4):
    counts = {}
    chapdf = {}
    display = {}
    for n in novels:
        text = novel_text(n)
        c = {}
        seen = {}
        for w, raw in tokens(text):
            c[w] = c.get(w, 0) + 1
            d = display.setdefault(w, {})
            d[raw] = d.get(raw, 0) + 1
        counts[n["slug"]] = c
        for ch in n.get("chapters", []):
            fp = os.path.join(ROOT, ch["file"])
            if not os.path.exists(fp):
                continue
            for w, _ in tokens(open(fp, encoding="utf-8").read()):
                seen[w] = seen.get(w, 0) + 1
        chapdf[n["slug"]] = seen
    df = {}
    for slug, c in counts.items():
        for w in c:
            df[w] = df.get(w, 0) + 1
    N = max(len(counts), 1)
    out = {}
    for n in novels:
        slug = n["slug"]
        scored = []
        for w, tf in counts[slug].items():
            d = df.get(w, 1)
            if tf < min_tf or d > max_df:
                continue
            if chapdf[slug].get(w, 0) < 2:
                continue
            score = tf * math.log(1 + N / d)
            scored.append((score, tf, w))
        scored.sort(reverse=True)
        words = []
        stems = []
        for _, _, w in scored[:keep]:
            stem = w[2:] if w.startswith("ال") else w
            stem = stem[:4]
            if any(stem == s2 or stem.startswith(s2) or s2.startswith(stem) for s2 in stems):
                continue
            stems.append(stem)
            spellings = display.get(w) or {}
            best = max(spellings, key=spellings.get) if spellings else w
            words.append(best)
            if len(words) >= keep:
                break
        out[slug] = words
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", type=int, default=0)
    args = ap.parse_args()
    data = json.load(open(os.path.join(ROOT, "data", "novels.json"), encoding="utf-8"))
    novels = data["novels"]
    topics = build(novels)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(topics, f, ensure_ascii=False, indent=0)
    filled = sum(1 for v in topics.values() if v)
    print("كتبت %s — %d رواية، %d منها عندها كلمات" % (OUT, len(topics), filled))
    if args.show:
        titles = {n["slug"]: n["title"] for n in novels}
        for slug in list(topics)[: args.show]:
            print(" -", titles.get(slug), ":", " ".join(topics[slug]))


if __name__ == "__main__":
    main()

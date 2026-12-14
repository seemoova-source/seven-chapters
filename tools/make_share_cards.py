#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني كارت مشاركة (صورة) لكل رواية: الغلاف + اقتباس حقيقي من نصها + اسم الكاتب.

    python3 tools/make_share_cards.py            # الكل
    python3 tools/make_share_cards.py --slug 19-arabiya
    python3 tools/make_share_cards.py --pick     # يطبع الاقتباس المختار فقط

الاقتباس بيتاخد حرفيًا من نص الرواية (أول جملة في «الدرس المستفاد»، وإلا أقوى جملة
في الفصل الأول). مفيش أي صياغة من عندنا.
"""
import argparse, glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "novels.json")
CARDS = os.path.join(ROOT, "assets", "share")
TMP = os.path.join(ROOT, ".cards")

MINL, MAXL = 55, 165


def sentences(text):
    out, buf = [], ""
    for ch in text:
        buf += ch
        if ch in ".؟!":
            out.append(buf.strip())
            buf = ""
    if buf.strip():
        out.append(buf.strip())
    return out


def _texts(novel):
    slug = novel["slug"]
    lesson = os.path.join(ROOT, "data", "texts", slug, "lesson.txt")
    chs = sorted(glob.glob(os.path.join(ROOT, "data", "texts", slug, "ch*.txt")))
    lesson_lines = open(lesson, encoding="utf-8").read().split("\n") if os.path.exists(lesson) else []
    chap_lines = []
    for f in chs:
        chap_lines += open(f, encoding="utf-8").read().split("\n")
    return lesson_lines, chap_lines


def _good(s):
    s = s.strip()
    if not (35 <= len(s) <= 200):
        return False
    if not s.endswith((".", "؟", "!")):
        return False
    if any(ch in s for ch in "«»\"–—:"):
        return False
    return True


MARKERS = ("لكن", "لأن", "لأنّ", "حين", "ليس", "ليست", "إذا", "كل ", "لا ", "بين", "قبل أن", "بعد أن")


def pick_quote(novel):
    """جملة واحدة حرفية من الرواية، مناسبة للكارت: من «الدرس المستفاد» أولًا."""
    lesson_lines, chap_lines = _texts(novel)
    for pool, lo, hi in ((lesson_lines, 35, 200), (chap_lines, 55, 150)):
        best = None
        for line in pool:
            for s in sentences(line.strip()):
                s = s.strip()
                if not _good(s) or not (lo <= len(s) <= hi):
                    continue
                score = sum(1 for m in MARKERS if m in s)
                cand = (score, -abs(len(s) - 105), s)
                if best is None or cand[:2] > best[:2]:
                    best = cand
        if best:
            return best[2]
    for pool in (lesson_lines, chap_lines):
        for line in pool:
            for s in sentences(line.strip()):
                if 30 <= len(s) <= 235:
                    return s.strip()
    return ""


def card_html(novel, quote):
    fsize = 62 if len(quote) <= 95 else 56 if len(quote) <= 125 else 50 if len(quote) <= 160 else 44
    webp = os.path.join(ROOT, novel["cover"])
    png = os.path.join(ROOT, novel["cover"].replace(".webp", ".png"))
    src = webp if os.path.exists(webp) else png
    cover = os.path.relpath(src, TMP)
    tpl = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<link rel="stylesheet" href="../assets/fonts.css">
<style>
  @page { size: 1080px 1350px; margin: 0 }
  *{margin:0;padding:0;box-sizing:border-box}
  html,body{width:1080px;height:1350px}
  body{background:#0a0908;position:relative;overflow:hidden;font-family:'Amiri',serif;color:#f1e7d2}
  .paper{position:absolute;inset:0;
    background:
      radial-gradient(circle at 74% 14%,rgba(201,164,76,.17),transparent 48%),
      radial-gradient(circle at 8% 96%,rgba(201,164,76,.10),transparent 44%),
      repeating-linear-gradient(0deg,rgba(255,255,255,.013) 0 1px,transparent 1px 3px)}
  .frame{position:absolute;inset:40px;border:1px solid rgba(201,164,76,.45)}
  .frame:after{content:'';position:absolute;inset:8px;border:1px solid rgba(201,164,76,.15)}
  .wrap{position:absolute;inset:40px;padding:54px 60px;display:grid;
        grid-template-rows:auto 1fr auto;gap:18px}
  .top{display:flex;align-items:center;gap:18px;color:#c9a44c;
       font-family:'Cairo',sans-serif;font-size:19px;letter-spacing:.22em}
  .top i{flex:1;height:1px;background:linear-gradient(90deg,transparent,rgba(201,164,76,.55),transparent)}
  .body{display:grid;grid-template-columns:1fr 420px;align-items:center;gap:46px;min-height:0}
  .q{font-size:__FONT__px;line-height:1.62;color:#f8eedb;text-align:right}
  .q .mark{display:block;font-size:76px;color:#c9a44c;opacity:.5;line-height:.4;margin-bottom:18px}
  .cover{width:420px;filter:drop-shadow(0 28px 48px rgba(0,0,0,.75))}
  .cover img{width:100%;display:block;border:1px solid rgba(201,164,76,.38)}
  .foot{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;
        padding-top:24px;border-top:1px solid rgba(201,164,76,.2)}
  .who{font-family:'Aref Ruqaa',serif;font-size:44px;color:#e9d094;line-height:1.2}
  .meta{font-family:'Cairo',sans-serif;font-size:17px;color:#9d8c6e;text-align:left;line-height:1.7}
  .meta b{display:block;font-family:'Amiri',serif;font-weight:700;font-size:28px;color:#f1e7d2;margin-bottom:4px}
</style></head><body>
  <div class="paper"></div><div class="frame"></div>
  <div class="wrap">
    <div class="top"><span>روايات حمدي خالد</span><i></i><span>__GENRE__</span></div>
    <div class="body">
      <div class="q"><span class="mark">❝</span>__QUOTE__</div>
      <div class="cover"><img src="__COVER__" alt=""></div>
    </div>
    <div class="foot">
      <div class="who">حمدي خالد</div>
      <div class="meta"><b>__TITLE__</b>رواية قصيرة &middot; seven-chapters</div>
    </div>
  </div>
</body></html>"""
    return (tpl.replace("__FONT__", str(fsize))
               .replace("__GENRE__", _gn(novel.get("genre")))
               .replace("__QUOTE__", quote)
               .replace("__COVER__", cover)
               .replace("__TITLE__", novel["title"]))


def _gn(g):
    g = (g or "").strip()
    if not g:
        return ""
    return g if g.startswith("رواية") else "رواية " + g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug")
    ap.add_argument("--pick", action="store_true")
    args = ap.parse_args()
    data = json.load(open(DATA, encoding="utf-8"))
    novels = [n for n in data["novels"] if not args.slug or n["slug"] == args.slug]
    if args.pick:
        for n in novels:
            print(n["slug"], "|", pick_quote(n))
        return 0
    os.makedirs(CARDS, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    jobs = []
    for n in novels:
        q = n.get("quote") or pick_quote(n)
        n["quote"] = q
        p = os.path.join(TMP, n["slug"] + ".html")
        open(p, "w", encoding="utf-8").write(card_html(n, q))
        jobs.append({"html": p, "out": os.path.join(CARDS, n["slug"] + ".jpg")})
    json.dump(data, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(DATA, "a").write("\n")
    js = os.path.join(TMP, "run.js")
    open(js, "w", encoding="utf-8").write("""
const puppeteer=require('puppeteer-core');
const jobs=JSON.parse(process.argv[2]);
(async()=>{
  const b=await puppeteer.launch({executablePath:'/usr/bin/google-chrome',
    args:['--no-sandbox','--disable-dev-shm-usage','--font-render-hinting=none','--hide-scrollbars'],headless:'new'});
  const p=await b.newPage();
  await p.setViewport({width:1080,height:1350,deviceScaleFactor:2});
  for(const j of jobs){
    await p.goto('file://'+j.html,{waitUntil:'networkidle0'});
    await p.evaluate(()=>document.fonts.ready);
    await new Promise(r=>setTimeout(r,350));
    await p.screenshot({path:j.out,type:'jpeg',quality:86});
  }
  await b.close(); console.log('ok');
})();
""")
    env = dict(os.environ, NODE_PATH="/downloads/_vid/node_modules")
    r = subprocess.run(["node", js, json.dumps(jobs)], cwd=TMP, capture_output=True, text=True, env=env)
    print((r.stdout or r.stderr).strip()[-400:])
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

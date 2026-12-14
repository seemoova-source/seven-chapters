# -*- coding: utf-8 -*-
"""يحدد محافظة كل رواية من أسماء الأماكن اللي جوّه نصها (مش تخمين من برّه النص)."""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "novels.json")

GAZ = {
 "القاهرة": ["القاهرة","مدينة نصر","المعادي","حلوان","مصر الجديدة","الزمالك","العباسية","السيدة زينب","الدرب الأحمر","بولاق","المقطم","الوايلي","حدائق القبة","عين شمس","الزيتون","المطرية"],
 "الجيزة": ["الجيزة","الدقي","المهندسين","الهرم","إمبابة","امبابة","أوسيم","البدرشين","الحوامدية","العياط","أطفيح","الشيخ زايد","٦ أكتوبر","6 أكتوبر","نزلة السمان","كرداسة","منشأة القناطر"],
 "الإسكندرية": ["الإسكندرية","اسكندرية","العجمي","سيدي جابر","محرم بك","كليوباترا","المكس","الدخيلة","أبو قير","سموحة","سيدي بشر","العصافرة","الأنفوشي","كرموز","غيط العنب"],
 "الدقهلية": ["المنصورة","دكرنس","ميت غمر","طلخا","بلقاس","شربين","تمي الأمديد","نبروه","منية النصر","بني عبيد"],
 "البحيرة": ["دمنهور","كفر الدوار","إيتاي البارود","رشيد","إدكو","أبو حمص","كوم حمادة","المحمودية","الدلنجات","حوش عيسى","وادي النطرون","شبراخيت"],
 "الشرقية": ["الزقازيق","بلبيس","فاقوس","أبو حماد","منيا القمح","ههيا","مشتول","ديرب نجم","أولاد صقر","أبو كبير","كفر صقر","الإبراهيمية","صان الحجر"],
 "الغربية": ["طنطا","المحلة الكبرى","كفر الزيات","زفتى","السنطة","بسيون","سمنود","قطور"],
 "المنوفية": ["شبين الكوم","منوف","أشمون","الباجور","قويسنا","بركة السبع","سرس الليان"],
 "القليوبية": ["بنها","شبرا الخيمة","قليوب","القناطر الخيرية","الخانكة","كفر شكر","طوخ"],
 "كفر الشيخ": ["كفر الشيخ","دسوق","مطوبس","سيدي سالم","قلين","بيلا","الحامول","بلطيم","سيدي غازي"],
 "دمياط": ["دمياط","فارسكور","كفر سعد","رأس البر","عزبة البرج","الزرقا","كفر البطيخ"],
 "بورسعيد": ["بورسعيد","بور فؤاد"],
 "الإسماعيلية": ["الإسماعيلية","الاسماعيلية","فايد","القنطرة","التل الكبير","أبو صوير","القصاصين"],
 "السويس": ["السويس","عتاقة","أدبية"],
 "شمال سيناء": ["العريش","بئر العبد","الشيخ زويد","رفح","رمانة"],
 "جنوب سيناء": ["شرم الشيخ","نويبع","سانت كاترين","أبو زنيمة","رأس سدر","أبو رديس"],
 "بني سويف": ["بني سويف","الواسطى","إهناسيا","سمسطا","الفشن"],
 "الفيوم": ["الفيوم","سنورس","إطسا","طامية","أبشواي","يوسف الصديق"],
 "المنيا": ["المنيا","ملوي","بني مزار","مغاغة","سمالوط","أبو قرقاص","مطاي","دير مواس","بني حسن"],
 "أسيوط": ["أسيوط","أبنوب","أبو تيج","ديروط","القوصية","منفلوط","ساحل سليم","البداري","صدفا","الغنايم"],
 "سوهاج": ["سوهاج","طهطا","جرجا","أخميم","البلينا","المراغة","المنشاة","جهينة","ساقلته","العسيرات"],
 "قنا": ["قنا","نجع حمادي","قفط","دشنا","قوص","أبو تشت","فرشوط","نقادة"],
 "الأقصر": ["الأقصر","الاقصر","إسنا","أرمنت","الطود","البياضية","الزينية","القرنة"],
 "أسوان": ["أسوان","اسوان","كوم أمبو","إدفو","دراو","نصر النوبة","أبو سمبل","السباعية","كلابشة"],
 "البحر الأحمر": ["الغردقة","سفاجا","مرسى علم","رأس غارب","حلايب","شلاتين","برنيس"],
 "الوادي الجديد": ["الخارجة","الداخلة","الفرافرة","موط"],
 "مطروح": ["مرسى مطروح","مطروح","العلمين","الضبعة","سيوة","السلوم","النجيلة","سيدي براني","فوكة"],
}

def scan(slug):
    d = os.path.join(ROOT, "data", "texts", slug)
    if not os.path.isdir(d):
        return {}
    txt = ""
    for f in sorted(os.listdir(d)):
        if f.endswith(".txt"):
            txt += open(os.path.join(d, f), encoding="utf-8").read() + "\n"
    hits = {}
    for gov, names in GAZ.items():
        n = 0
        for name in names:
            n += len(re.findall(r"(?<![\u0621-\u064A])" + re.escape(name) + r"(?![\u0621-\u064A])", txt))
        if n:
            hits[gov] = n
    return hits

def main():
    data = json.load(open(DATA, encoding="utf-8"))
    rows = []
    for n in data["novels"]:
        ranked = sorted(scan(n["slug"]).items(), key=lambda kv: -kv[1])
        _mp = os.path.join(ROOT, "data", "places_manual.json")
        _man = json.load(open(_mp, encoding="utf-8")) if os.path.exists(_mp) else {}
        _auth = {k for k in _man if not k.startswith("_")} | set(_man.get("_authoritative", []))
        if n["slug"] in _auth and _man.get(n["slug"]):
            n["place"] = _man[n["slug"]]
            n["place_hits"] = dict(ranked).get(n["place"], 0)
        elif ranked and ranked[0][1] >= 3:
            n["place"] = ranked[0][0]; n["place_hits"] = ranked[0][1]
        else:
            n.pop("place", None); n.pop("place_hits", None)
        rows.append((n["slug"], n["title"], ranked[:3]))
    json.dump(data, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(DATA, "a", encoding="utf-8").write("\n")
    placed = 0
    per = {}
    for slug, title, top in rows:
        if top and top[0][1] >= 3: placed += 1
        for gov, c in top:
            per.setdefault(gov, []).append({"slug": slug, "title": title, "hits": c})
        print("%-12s %-30s %s" % (slug, title, " | ".join("%s:%d" % t for t in top) or "—"))
    for gov in per:
        per[gov].sort(key=lambda x: -x["hits"])
    # محافظات متحددة من أجواء النص (data/places_manual.json)
    man_path = os.path.join(ROOT, "data", "places_manual.json")
    manual = {}
    if os.path.exists(man_path):
        manual = {k: v for k, v in json.load(open(man_path, encoding="utf-8")).items() if not k.startswith("_")}
    # إشارة ضعيفة (أقل من ٣) في رواية ليها مكان متحدد من الأجواء تسيب المكان للأجواء
    # + روايات معلّمة "_authoritative": مكانها اليدوي بيغلب أي إشارة في النص
    # كل مكان مكتوب بالإيد في places_manual.json بيغلب أي إشارة في النص
    auth = set(manual) | set(json.load(open(man_path, encoding="utf-8")).get("_authoritative", [])) if os.path.exists(man_path) else set()
    for gov in list(per):
        per[gov] = [it for it in per[gov]
                    if not (it["slug"] in manual and it.get("hits", 0) < 3)
                    and not (it["slug"] in auth and manual.get(it["slug"]) != gov)]
        if not per[gov]:
            del per[gov]
    titles = {n["slug"]: n["title"] for n in data["novels"]}
    mapped = {it["slug"] for g in per.values() for it in g}
    for slug, gov in manual.items():
        if slug in mapped or slug not in titles:
            continue
        per.setdefault(gov, []).append({"slug": slug, "title": titles[slug], "hits": 0, "by": "أجواء"})
    for gov in per:
        per[gov].sort(key=lambda x: (x["hits"] == 0, -x["hits"], x["title"]))
    mapped = {it["slug"] for g in per.values() for it in g}
    opens = [{"slug": slug, "title": title} for slug, title, _ in rows if slug not in mapped]
    out = {"by_gov": per, "open": opens, "novels_total": len(rows), "novels_placed": len(mapped)}
    json.dump(out, open(os.path.join(ROOT, "data", "places.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("\nاتحدد مكانها: %d من %d | محافظات فيها روايات: %d" % (out["novels_placed"], len(rows), len(per)))

if __name__ == "__main__":
    main()

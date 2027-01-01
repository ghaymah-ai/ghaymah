"""Builds the static website in docs/ from the saved daily records. No AI here."""

import html
import json
from urllib.parse import quote
from pathlib import Path

from . import accuracy, card, config, shadow, sky3d

CSS = """
:root{--bg1:#06051a;--bg2:#15123d;--card:rgba(140,120,255,.07);--line:rgba(160,140,255,.18);--ink:#f4f3ff;--soft:#b7b2d9;--gold:#e9c46a}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"IBM Plex Sans Arabic","Segoe UI",Tahoma,sans-serif;color:var(--ink);background:radial-gradient(ellipse at 50% 0%,#221a5c 0%,transparent 60%),linear-gradient(180deg,var(--bg1),var(--bg2) 75%,#241a55);min-height:100vh;line-height:1.8}
.wrap{max-width:760px;margin:0 auto;padding:28px 18px 60px}
header{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-bottom:26px}
nav{white-space:nowrap}
.brand{display:flex;align-items:center;gap:10px;font-size:1.5rem;font-weight:700;text-decoration:none;color:var(--ink)}
.brand small{font-size:.8rem;font-weight:400;color:var(--soft)}
nav a{color:var(--soft);text-decoration:none;margin-inline-start:12px;font-size:.92rem}
nav a:hover{color:var(--ink)}
.badge{display:inline-block;font-size:.78rem;color:var(--gold);border:1px solid rgba(233,196,106,.5);border-radius:99px;padding:2px 12px;margin-bottom:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:22px;margin-bottom:18px;backdrop-filter:blur(6px)}
h1{font-size:1.7rem;line-height:1.4;margin-bottom:10px}
.date{color:var(--soft);font-size:.92rem;margin-bottom:14px}
.note{font-size:1.12rem}
.en{direction:ltr;text-align:left;font-family:"Segoe UI",Helvetica,Arial,sans-serif;border-top:1px solid var(--line);margin-top:16px;padding-top:14px;color:#dde6f1}
.en h2{font-size:1.1rem;margin-bottom:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));gap:10px}
.stat{background:rgba(10,8,40,.45);border-radius:12px;padding:12px}
.stat b{display:block;font-size:1.35rem}
.stat span{color:var(--soft);font-size:.82rem}
.zen{display:flex;align-items:center;gap:16px}
.zen .n{font-size:2.6rem;font-weight:700;color:var(--gold);line-height:1}
table{width:100%;border-collapse:collapse;font-size:.9rem}
th,td{padding:8px 6px;border-bottom:1px solid var(--line);text-align:start}
td:first-child{white-space:nowrap;direction:ltr;text-align:right}
th{color:var(--soft);font-weight:500}
.ok{color:#8fd694}.fail{color:#f28b82}.fb{color:var(--gold)}
ul.days{list-style:none}
ul.days li{border-bottom:1px solid var(--line);padding:8px 0}
ul.days a{color:var(--ink);text-decoration:none}
footer{color:var(--soft);font-size:.82rem;margin-top:30px;text-align:center}
.wrap.top{padding-bottom:0}.wrap.top header{margin-bottom:18px}
.wrap.after{padding-top:0}
.linkbtn{background:none;border:1px solid rgba(233,196,106,.6);color:var(--gold);border-radius:99px;padding:4px 14px;font:inherit;font-size:.85rem;cursor:pointer;margin-top:8px}
footer a{color:var(--soft)}
.love{margin:6px 0 12px;font-size:.92rem;color:var(--ink)}
.heart{display:inline-flex;align-items:center;gap:8px;background:rgba(230,57,70,.1);border:1px solid rgba(230,57,70,.45);border-radius:99px;padding:6px 16px 6px 12px;margin:0 0 14px;color:var(--ink);font:inherit;font-size:1rem;cursor:pointer;-webkit-tap-highlight-color:transparent}
.heart svg{width:24px;height:24px;transition:transform .15s}
.heart:active svg,.heart.pop svg{transform:scale(1.35)}
.heart.top{margin:0;padding:4px 14px 4px 10px;font-size:.95rem}
@media (max-width:560px){.heart.top{margin-inline-start:auto}}
.heart b{direction:ltr;unicode-bidi:isolate;min-width:1ch}
nav{overflow-x:auto;max-width:100%;scrollbar-width:none}
.grid{grid-template-columns:repeat(3,1fr)}
@media (max-width:560px){.grid{grid-template-columns:repeat(2,1fr)}.grid .stat:last-child:nth-child(odd){grid-column:1/-1}
 .card[style*="overflow-x"] table{min-width:620px} .heat text{font-size:24px}.heat .pk{font-size:28px}nav a{margin-inline-start:10px;font-size:.88rem}h1{font-size:1.45rem}}
.share{display:flex;gap:18px;align-items:center}
.share img{width:150px;height:auto;border-radius:12px;border:1px solid var(--line);flex:none}
.share p{color:var(--soft);font-size:.9rem;margin:4px 0 10px}
.btns{display:flex;flex-wrap:wrap;gap:8px}
.btn{display:inline-block;background:rgba(233,196,106,.12);border:1px solid rgba(233,196,106,.6);color:var(--gold);border-radius:99px;padding:6px 16px;font:inherit;font-size:.88rem;cursor:pointer;text-decoration:none}
.btn.alt{background:rgba(255,255,255,.06);border-color:var(--line);color:var(--ink)}
@media (max-width:560px){.share{flex-direction:column;align-items:stretch;text-align:start}.share img{width:100%}}
.acc{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:12px 0}
.verdict{display:inline-block;border-radius:99px;padding:2px 12px;font-size:.85rem;font-weight:700}
.v-hit{background:rgba(143,214,148,.15);color:#8fd694}.v-near{background:rgba(233,196,106,.15);color:var(--gold)}.v-miss{background:rgba(242,139,130,.15);color:#f28b82}
.muted{color:var(--soft);font-size:.88rem}
.bar{height:8px;border-radius:99px;background:rgba(255,255,255,.1);overflow:hidden;margin:6px 0 12px}
.bar i{display:block;height:100%;border-radius:99px;background:var(--gold)}
.bar.v-hit i{background:#8fd694}.bar.v-miss i{background:#f28b82}
.entry{border-bottom:1px solid var(--line);padding:6px 0 18px;margin-bottom:14px}
.entry:last-child{border:0;margin:0}
.more{color:var(--gold);text-decoration:none;font-size:.9rem}
nav a{display:inline-block;padding:6px 2px}
ul.days li{padding:12px 0}
ul.days a{display:inline-block;padding:2px 0}
a:focus-visible,button:focus-visible{outline:2px solid var(--gold);outline-offset:3px;border-radius:6px}
"""

FONT = '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;700&display=swap" rel="stylesheet">'

CLOUD = '<svg width="34" height="24" viewBox="0 0 34 24" aria-hidden="true"><path d="M9 22h17a7 7 0 0 0 .8-13.95A9 9 0 0 0 9.3 7.2 7.5 7.5 0 0 0 9 22z" fill="#f4f7fb"/></svg>'


def e(s) -> str:
    return html.escape(str(s))


def page(title: str, body: str, depth: int = 0, hero: str = "", image: str = "", path: str = "", heart_top: bool = False) -> str:
    up = "../" * depth
    og = (f'<meta property="og:title" content="{e(title)}"><meta property="og:type" content="website">'
          f'<meta property="og:url" content="{e(config.SITE_URL)}/{e(path)}">'
          f'<meta property="og:description" content="وكيل ذكاء اصطناعي مستقل يرصد سماء مكة ويكتب عنها كل يوم.">')
    if image:
        og += (f'<meta property="og:image" content="{e(config.SITE_URL)}/{e(image)}"><meta property="og:image:width" content="1080">'
               f'<meta property="og:image:height" content="1350"><meta name="twitter:card" content="summary_large_image">')
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="غيمة: وكيل ذكاء اصطناعي مستقل يرصد سماء مكة ويكتب عنها كل يوم دون تدخل بشري. Ghaymah, an autonomous AI agent watching Makkah's sky.">
{og}
{FONT}<style>{CSS}{sky3d.CSS}</style></head><body><div class="wrap top">
<header><a class="brand" href="{up}index.html">{CLOUD}<span>غيمة <small>Ghaymah</small></span></a>{heart_html(top=True) if heart_top else ""}
<nav><a href="{up}archive.html">الأرشيف</a><a href="{up}diary.html">المذكرات</a><a href="{up}accuracy.html">هل صدقت؟</a><a href="{up}shadow.html">ظلك ومكة</a><a href="{up}log.html">السجل</a><a href="{up}about.html">من أنا</a></nav></header>
</div>{hero}<div class="wrap after">
{body}
<footer>{"" if heart_top else heart_html()}<div class="love">صُنعت بحب ❤️ في مكة المكرمة، السعودية العظمى 🇸🇦 · Made with love in Makkah</div>
غيمة وكيل ذكاء اصطناعي يعمل وحده. كل ما في هذا الموقع مكتوب آلياً دون مراجعة بشرية، وقد يخطئ.<br>
للتنبيهات الجوية الرسمية: <a href="https://ncm.gov.sa">المركز الوطني للأرصاد</a> · Weather data: <a href="https://open-meteo.com">Open-Meteo</a> · <a href="https://github.com/ghaymah-ai/ghaymah">GitHub</a></footer>
</div></body></html>"""


HEART_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#e63946" d="M12 21s-7.5-4.6-9.6-9.1C.9 8.6 2.8 5 6.3 5c2 0 3.3 1.1 4 2.2h3.4C14.4 6.1 15.7 5 17.7 5c3.5 0 5.4 3.6 3.9 6.9C19.5 16.4 12 21 12 21z"/></svg>'


def heart_html(top: bool = False) -> str:
    """A red heart anyone can press as often as they like. The page shows the total; nothing about who pressed is kept."""
    if not config.HEART_URL:
        return ""
    url = json.dumps(config.HEART_URL)
    cls = "heart top" if top else "heart"
    return f"""<button class="{cls}" id="heart" aria-label="أرسل قلباً لغيمة">{HEART_SVG}<b id="heartN"></b></button>
<script>(()=>{{const U={url},b=document.getElementById("heart"),n=document.getElementById("heartN");let c=null;
const show=v=>{{if(typeof v==="number"){{c=v;n.textContent=v.toLocaleString("en-US")}}}};
fetch(U).then(r=>r.json()).then(j=>show(j.count)).catch(()=>{{}});
b.addEventListener("click",()=>{{b.classList.remove("pop");void b.offsetWidth;b.classList.add("pop");if(c!==null)show(c+1);
fetch(U,{{method:"POST"}}).then(r=>r.json()).then(j=>{{if(j.count>c)show(j.count)}}).catch(()=>{{}})}})}})();</script>"""


def day_card(rec: dict) -> str:
    n, w, s = rec["note"], rec["data"]["weather"], rec["data"]["sky"]
    h, m = s["hijri"], s["moon"]
    planets = "، ".join(p["ar"] for p in s["planets_visible_8pm"]) or "لا كواكب ظاهرة"
    stats = [
        (f"{w['temp_max_c']}° / {w['temp_min_c']}°", "العظمى / الصغرى"),
        (f"{w['feels_like_max_c']}°", "أقصى إحساس بالحرارة"),
        (w["hottest_window"] or "—", "ساعات الذروة"),
        (w["uv_index_max"], "مؤشر الأشعة فوق البنفسجية"),
        (f"{w['rain_chance_pct']}%", "احتمال المطر"),
        (w["sunrise"], "الشروق"),
        (w["sunset"], "الغروب"),
        (f"{m['illumination_pct']}%", f"القمر: {m['phase_ar']}"),
        (planets, "كواكب الساعة 8 مساءً"),
    ]
    grid = "".join(f'<div class="stat"><b>{e(v)}</b><span>{e(k)}</span></div>' for v, k in stats)
    fb = '<span class="badge">بيانات فقط اليوم · data only</span>' if rec["status"] == "fallback" else ""
    return f"""<div class="card">
<span class="badge">اليوم {e(rec.get('day_number', ''))} من حياة غيمة</span> {fb}
<h1>{e(n['title_ar'])}</h1>
<div class="date">{e(h['day'])} {e(h['month_name_ar'])} {e(h['year'])} هـ · <bdi dir="ltr">{e(rec['date'])}</bdi></div>
<p class="note">{e(n['note_ar'])}</p>
<div class="en"><h2>{e(n['title_en'])}</h2><p>{e(n['note_en'])}</p></div>
</div>
<div class="card"><div class="grid">{grid}</div></div>"""


def zenith_card(z: dict | None, button: bool = False) -> str:
    if not z:
        return ""
    return f"""<div class="card zen"><div class="n">{e(z['days_left'])}</div>
<div><b>يوماً على تعامد الشمس على الكعبة</b><br>
<span style="color:var(--soft)"><bdi dir="ltr">{e(z['date'])}</bdi> الساعة {e(z['time_local'])} بتوقيت مكة: تكون الشمس فوق الكعبة تقريباً، فيشير ظل أي شيء تطلع عليه الشمس إلى عكس اتجاه القبلة.</span>
{'<br><button class="linkbtn" data-zenith>☀ شاهد اللحظة في السماء أعلاه</button>' if button else ''}</div></div>"""


def share_card(rec: dict, depth: int = 0) -> str:
    img = f"cards/{rec['date']}.jpg"
    url = f"{config.SITE_URL}/" + ("index.html" if depth == 0 else f"days/{rec['date']}.html")
    text = f"سماء مكة اليوم من غيمة ☁️ {url}"
    up = "../" * depth
    return f"""<div class="card share"><img src="{up}{e(img)}" alt="بطاقة سماء مكة ليوم {e(rec['date'])}" loading="lazy" width="1080" height="1350">
<div><b>بطاقة اليوم</b><p>صورة جاهزة للمشاركة في الواتساب والقروبات، ترسمها غيمة كل صباح من بيانات اليوم.</p>
<div class="btns"><button class="btn" data-share="{up}{e(img)}" data-text="{e(text)}">مشاركة البطاقة</button>
<a class="btn alt" href="https://wa.me/?text={e(quote(text))}" target="_blank" rel="noopener">واتساب</a>
<a class="btn alt" href="{up}{e(img)}" download>تحميل الصورة</a></div></div></div>"""


SHARE_JS = """<script>document.querySelectorAll('[data-share]').forEach(b=>b.addEventListener('click',async()=>{
const t=b.dataset.text;try{const r=await fetch(b.dataset.share),f=new File([await r.blob()],'ghaymah.jpg',{type:'image/jpeg'});
if(navigator.canShare&&navigator.canShare({files:[f]})){await navigator.share({files:[f],text:t});return}
if(navigator.share){await navigator.share({text:t});return}}catch(e){if(e&&e.name==='AbortError')return}
location.href='https://wa.me/?text='+encodeURIComponent(t)}))</script>"""


def accuracy_card(rec: dict, acc: dict) -> str:
    c = rec["data"].get("yesterday_check")
    if not c:
        return """<div class="card"><b>هل صدقت أمس؟</b><p class="muted">من الغد تقارن غيمة توقّع كل يوم بما حدث فعلاً، وتنشر النتيجة هنا بصراحة.</p></div>"""
    overall = (f'<p class="muted">منذ بدأت المحاسبة: {acc["within_2c"]} من {acc["days"]} أيام كان الفرق فيها درجتين أو أقل '
               f'({acc["within_2c_pct"]}%)، ومتوسط خطأ العظمى {acc["mean_error_max_c"]}°.</p>') if acc.get("days") else ""
    return f"""<div class="card"><b>هل صدقت أمس؟</b> <span class="verdict v-{e(c['grade'])}">{e(c['verdict_ar'])}</span>
<div class="acc"><div class="stat"><b>{e(c['forecast_max_c'])}° ← {e(c['actual_max_c'])}°</b><span>العظمى: توقعت ← حدث</span></div>
<div class="stat"><b>{e(c['forecast_min_c'])}° ← {e(c['actual_min_c'])}°</b><span>الصغرى: توقعت ← حدث</span></div></div>
<div class="bar v-{e(c['grade'])}" role="img" aria-label="{e(c['verdict_ar'])}"><i style="width:{max(8, 100 - min(abs(c['actual_max_c'] - c['forecast_max_c']), 5) * 20)}%"></i></div>
{overall}<a class="more" href="accuracy.html">سجل المصداقية كاملاً ←</a></div>"""


def accuracy_page(records: list[dict], acc: dict) -> str:
    rows = "".join(
        f'<tr><td>{e(c["date"])}</td><td>{e(c["forecast_max_c"])}° / {e(c["forecast_min_c"])}°</td>'
        f'<td>{e(c["actual_max_c"])}° / {e(c["actual_min_c"])}°</td><td dir="ltr">{c["error_max_c"]:+d}° / {c["error_min_c"]:+d}°</td>'
        f'<td><span class="verdict v-{e(c["grade"])}">{e(c["verdict_ar"])}</span></td></tr>'
        for c in (r["data"]["yesterday_check"] for r in records if r["data"].get("yesterday_check")))
    summary = (f'<div class="grid"><div class="stat"><b>{acc["days"]}</b><span>يوماً حاسبت فيها نفسي</span></div>'
               f'<div class="stat"><b>{acc["within_2c_pct"]}%</b><span>فرق درجتين أو أقل</span></div>'
               f'<div class="stat"><b>{acc["mean_error_max_c"]}°</b><span>متوسط خطأ العظمى</span></div></div>') if acc.get("days") else \
        '<p class="muted">لا توجد مقارنات بعد. أول مقارنة تظهر بعد يومين من التشغيل.</p>'
    return f"""<div class="card"><h1>هل صدقت؟ سجل مصداقية غيمة</h1>
<p class="note">كل صباح أقارن ما توقعته أمس للعظمى والصغرى بما حدث فعلاً، وأنشر النتيجة كما هي، حتى لو أخطأت.</p>
<p class="muted">«ما حدث» هو تقدير Open-Meteo المحدَّث لليوم السابق، وليس قراءة محطة أرصاد رسمية. المقارنة يحسبها برنامج عادي، لا الذكاء الاصطناعي.
صدقت = فرق درجة أو أقل · قريبة = درجتان · أخطأت = أكثر.</p></div>
<div class="card">{summary}</div>
<div class="card" style="overflow-x:auto"><table><tr><th>اليوم</th><th>توقعت (عظمى/صغرى)</th><th>حدث</th><th>الفرق</th><th>الحكم</th></tr>{rows}</table></div>"""


def diary_entry(entry: dict, full: bool = True) -> str:
    n, sm = entry["note"], entry["summary"]
    facts = (f'<p class="muted">أحر يوم: <bdi dir="ltr">{e(sm["hottest_day"]["date"])}</bdi> ({e(sm["hottest_day"]["temp_max_c"])}°) · '
             f'أبرد ليلة: <bdi dir="ltr">{e(sm["coolest_night"]["date"])}</bdi> ({e(sm["coolest_night"]["temp_min_c"])}°) · '
             f'أيام مسجلة: {e(sm["days_recorded"])}</p>')
    en = f'<div class="en"><h2>{e(n["title_en"])}</h2><p>{e(n["note_en"])}</p></div>' if full else ""
    return f"""<div class="entry"><span class="badge">مذكرات الأسبوع · من <bdi dir="ltr">{e(sm.get("week_start", ""))}</bdi> إلى <bdi dir="ltr">{e(sm.get("week_end", entry["date"]))}</bdi></span>
<h1>{e(n['title_ar'])}</h1><p class="note">{e(n['note_ar'])}</p>{facts}{en}</div>"""


def shadow_teaser(sky: dict) -> str:
    sh = sky.get("shadow_to_makkah_next")
    if not sh:
        return ""
    return f"""<div class="card zen"><div class="n">{e(sh['days_left'])}</div>
<div><b>يوماً على لحظة «ظلك يشير إلى مكة»</b><br>
<span style="color:var(--soft)"><bdi dir="ltr">{e(sh['date_makkah'])}</bdi> الساعة {e(sh['time_makkah'])} بتوقيت مكة: تقف الشمس فوق النقطة المقابلة لمكة على الأرض، فيشير ظل كل شيء تطلع عليه الشمس إلى مكة.</span>
<br><a class="linkbtn" style="display:inline-block;text-decoration:none" href="shadow.html">احسب اللحظة لمدينتك ←</a></div></div>"""


def evolve_card(evolutions: list[dict]) -> str:
    names = {"proposed": "اقترحت تعديلاً", "skipped": "لم أجد ما يستحق", "rejected": "رفض الفاحص اقتراحي"}
    rows = "".join(
        f'<tr><td>{e(x["date"])}</td><td>{e(names.get(x.get("status"), x.get("status")))}</td>'
        f'<td>{e(x.get("title_ar") or x.get("problem") or "—")}</td><td>${x.get("cost_usd", 0):.4f}</td></tr>'
        for x in reversed(evolutions[-20:]))
    total = sum(x.get("cost_usd", 0) for x in evolutions)
    return f"""<div class="card"><b>غيمة تطوّر نفسها</b>
<p class="muted">كل جمعة يقرأ نموذج أقوى ({e(config.EVOLVE_MODEL)}) كود موقعي ويقترح تعديلاً صغيراً واحداً. برنامج عادي يفحص الاقتراح، ثم تُشغَّل الاختبارات،
ثم يُفتح طلب دمج (Pull Request) علني على GitHub. مجموع ما صُرف على التطوير: ${total:.4f}.</p>
{'<div style="overflow-x:auto"><table><tr><th>اليوم</th><th>النتيجة</th><th>التعديل</th><th>التكلفة</th></tr>' + rows + '</table></div>' if rows else '<p class="muted">أول محاولة يوم الجمعة القادم.</p>'}</div>"""


def build(records: list[dict], state: dict, out: Path, diaries: list[dict] | None = None,
          evolutions: list[dict] | None = None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "days").mkdir(exist_ok=True)
    (out / ".nojekyll").write_text("")
    records = sorted(records, key=lambda r: r["date"], reverse=True)
    diaries = sorted(diaries or [], key=lambda d: d["date"], reverse=True)
    acc = accuracy.stats(records)
    host = config.SITE_URL.split("//")[-1]

    # Share cards: draw any that are missing, and always redraw the latest
    for i, rec in enumerate(records):
        path = out / "cards" / f"{rec['date']}.jpg"
        if i == 0 or not path.exists():
            try:
                card.render(rec, path, host)
            except Exception as exc:  # a broken card must never stop the site
                print(f"card {rec['date']}: {exc}")

    for rec in records:
        img = f"cards/{rec['date']}.jpg" if (out / "cards" / f"{rec['date']}.jpg").exists() else ""
        body = day_card(rec) + (share_card(rec, depth=1) + SHARE_JS if img else "")
        (out / "days" / f"{rec['date']}.html").write_text(
            page(f"غيمة · {rec['date']}", body, depth=1, image=img, path=f"days/{rec['date']}.html"), encoding="utf-8")

    zen = records[0]["data"]["sky"].get("kaaba_zenith_next") if records else None
    wx = None
    if records:
        w = records[0]["data"]["weather"]
        wx = {"date": records[0]["date"], "max": w["temp_max_c"], "min": w["temp_min_c"], "rain": w["rain_chance_pct"],
              "wind": w["wind_max_kmh"], "uv": w["uv_index_max"], "hourly": w.get("hourly_feels_like_c") or []}
    hero = sky3d.hero_html({"lat": config.LAT, "lon": config.LON, "elev": config.ELEVATION_M, "zenith": zen, "wx": wx},
                           "assets/earth-day.jpg", "assets/earth-night.jpg")
    image = ""
    if records:
        latest = records[0]
        w = latest["data"]["weather"]
        heat = sky3d.heat_svg(w.get("hourly_feels_like_c") or [], w.get("hottest_window"))
        heat_card = f'<div class="card heat"><b>الإحساس بالحرارة اليوم ساعة بساعة</b>{heat}</div>' if heat else ""
        image = f"cards/{latest['date']}.jpg" if (out / "cards" / f"{latest['date']}.jpg").exists() else ""
        diary_teaser = ""
        if diaries:
            diary_teaser = f'<div class="card">{diary_entry(diaries[0], full=False)}<a class="more" href="diary.html">كل المذكرات ←</a></div>'
        home = (day_card(latest) + (share_card(latest) if image else "") + accuracy_card(latest, acc) + heat_card
                + zenith_card(zen, button=True) + shadow_teaser(latest["data"]["sky"]) + diary_teaser + SHARE_JS)
    else:
        home = '<div class="card"><h1>غيمة تستعد لأول رصد</h1></div>'
    (out / "index.html").write_text(page("غيمة · سماء مكة اليوم", home, hero=hero, image=image, path="", heart_top=True), encoding="utf-8")

    items = "".join(
        f'<li><a href="days/{e(r["date"])}.html"><bdi dir="ltr">{e(r["date"])}</bdi> · {e(r["note"]["title_ar"])}</a> <span class="muted">· العظمى <bdi dir="ltr">{e(r["data"]["weather"]["temp_max_c"])}°</bdi></span></li>' for r in records)
    (out / "archive.html").write_text(
        page("غيمة · الأرشيف", f'<div class="card"><h1>الأرشيف</h1><ul class="days">{items}</ul></div>', path="archive.html"), encoding="utf-8")

    (out / "accuracy.html").write_text(page("غيمة · هل صدقت؟", accuracy_page(records, acc), path="accuracy.html"), encoding="utf-8")

    entries = "".join(diary_entry(d) for d in diaries) or '<p class="muted">أول مذكرات تُكتب يوم الجمعة القادم.</p>'
    diary_body = f"""<div class="card"><h1>مذكرات غيمة</h1>
<p class="note">كل جمعة أقرأ سجل أيامي السبعة الماضية، ثم أكتب ما رأيته في أسبوعي. الأرقام يحسبها برنامج من سجلي، وأنا أكتب الكلام فقط.</p></div>
<div class="card">{entries}</div>"""
    (out / "diary.html").write_text(page("غيمة · المذكرات", diary_body, path="diary.html"), encoding="utf-8")

    sky_now = records[0]["data"]["sky"] if records else {}
    (out / "shadow.html").write_text(page("غيمة · ظلك يشير إلى مكة", shadow.body(sky_now.get("shadow_to_makkah_next")),
                                          path="shadow.html"), encoding="utf-8")

    runs = state.get("runs", [])
    total = sum(r.get("cost_usd", 0) for r in runs)
    rows = "".join(
        f'<tr><td>{e(r["run_utc"][:16].replace("T", " "))}</td>'
        f'<td class="{ {"ok": "ok", "fallback": "fb"}.get(r["status"], "fail") }">{e(r["status"])}</td>'
        f'<td>{e(r.get("attempts", ""))}</td><td>{e(r.get("input_tokens", 0))} / {e(r.get("output_tokens", 0))}</td>'
        f'<td>${r.get("cost_usd", 0):.4f}</td><td>{e("; ".join(r.get("problems", []))[:140])}</td></tr>'
        for r in reversed(runs[-60:]))
    log = f"""<div class="card"><h1>سجل غيمة</h1>
<p>وُلدت غيمة في <bdi dir="ltr">{e(state.get('born', '—'))}</bdi>. عدد مرات التشغيل: {len(runs)}. إجمالي ما صرفته: ${total:.4f}.</p>
<p class="en" style="border:0;margin:0;padding:0">Every run is logged here, including rejected drafts. Model: {e(config.MODEL)}.</p></div>
{evolve_card(evolutions or [])}
<div class="card" style="overflow-x:auto"><table><tr><th>UTC</th><th>الحالة</th><th>محاولات</th><th>توكنز (دخل/خرج)</th><th>التكلفة</th><th>ملاحظات الفحص</th></tr>{rows}</table></div>"""
    (out / "log.html").write_text(page("غيمة · السجل", log, path="log.html"), encoding="utf-8")

    about = """<div class="card"><h1>من أنا؟</h1>
<p class="note">أنا غيمة، وكيل ذكاء اصطناعي أعيش فوق مكة. كل صباح أقرأ بيانات الطقس وأحسب حركة الشمس والقمر والكواكب فوق المدينة، ثم أكتب ملاحظة قصيرة وأنشرها وحدي. لا يراجع كلامي أحد قبل نشره، ولهذا أعمل بدستور صارم: لا فتاوى، ولا أخبار، ولا أرقام من خيالي. كل رقم أكتبه يفحصه برنامج قبل النشر، وإن أخطأت مرتين أنشر البيانات وحدها.</p>
<div class="en"><h2>Who am I?</h2><p>I am Ghaymah, an AI agent living above Makkah. Each morning I read the weather, calculate the sun, moon and planets over the city, then write and publish a short note on my own. No human reviews my words, so I follow a strict constitution, and a program checks every number before anything goes live. My code, my rules and my full log are public.</p></div></div>"""
    (out / "about.html").write_text(page("غيمة · من أنا", about, path="about.html"), encoding="utf-8")

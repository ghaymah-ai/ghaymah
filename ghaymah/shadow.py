"""'Your shadow points to Makkah': a page that works out, in the visitor's browser, when shadows point to Makkah.

1. Twice a year the sun stands over the point on Earth opposite Makkah. At that moment the shadow of anything
   the sun shines on points toward Makkah, everywhere the sun is up.
2. On many days, in many cities, the sun passes the direction exactly opposite Makkah, so for a minute
   your shadow points to Makkah. The page finds that minute for the chosen city and date.

Fixed code, no AI. The visitor's location never leaves their browser.
"""

import html
import json

from .sky3d import ASTRO_URL

CITIES = [
    ("الرياض", 24.71, 46.68, "Asia/Riyadh"), ("جدة", 21.54, 39.17, "Asia/Riyadh"), ("المدينة المنورة", 24.47, 39.61, "Asia/Riyadh"),
    ("الدمام", 26.43, 50.10, "Asia/Riyadh"), ("أبها", 18.22, 42.51, "Asia/Riyadh"), ("تبوك", 28.38, 36.57, "Asia/Riyadh"),
    ("الطائف", 21.27, 40.42, "Asia/Riyadh"), ("دبي", 25.20, 55.27, "Asia/Dubai"), ("الكويت", 29.38, 47.98, "Asia/Kuwait"),
    ("الدوحة", 25.29, 51.53, "Asia/Qatar"), ("المنامة", 26.23, 50.59, "Asia/Bahrain"), ("مسقط", 23.59, 58.38, "Asia/Muscat"),
    ("القاهرة", 30.04, 31.24, "Africa/Cairo"), ("عمّان", 31.95, 35.93, "Asia/Amman"), ("إسطنبول", 41.01, 28.98, "Europe/Istanbul"),
    ("الرباط", 34.02, -6.84, "Africa/Casablanca"), ("لندن", 51.51, -0.13, "Europe/London"), ("نيويورك", 40.71, -74.01, "America/New_York"),
    ("لوس أنجلوس", 34.05, -118.24, "America/Los_Angeles"), ("ساو باولو", -23.55, -46.63, "America/Sao_Paulo"),
    ("جاكرتا", -6.20, 106.85, "Asia/Jakarta"), ("كوالالمبور", 3.14, 101.69, "Asia/Kuala_Lumpur"), ("سيدني", -33.87, 151.21, "Australia/Sydney"),
    ("أوكلاند", -36.85, 174.76, "Pacific/Auckland"), ("هونولولو", 21.31, -157.86, "Pacific/Honolulu"),
]

CSS = """<style>
.sh-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:10px 0}
.sh-row select,.sh-row input{background:rgba(255,255,255,.08);color:#fff;border:1px solid var(--line);border-radius:8px;padding:6px 10px;font:inherit;font-size:.9rem;color-scheme:dark}
.sh-big{font-size:2rem;font-weight:700;color:var(--gold);direction:ltr;unicode-bidi:isolate}
.sh-list{list-style:none;margin:8px 0}.sh-list li{padding:6px 0;border-bottom:1px solid var(--line)}
.compass{display:flex;gap:18px;align-items:center;flex-wrap:wrap}
.compass svg{width:190px;height:190px;flex:none}
.key i{display:inline-block;width:14px;height:4px;border-radius:2px;vertical-align:middle;margin-inline-end:6px}
</style>"""

JS = r"""
const A = window.Astronomy, MK = { lat: 21.4225, lon: 39.8262 }, D = Math.PI / 180, CITIES = __CITIES__;
const $ = id => document.getElementById(id);
const sel = $("city"), dIn = $("day");
CITIES.forEach((c, i) => sel.add(new Option(c[0], i)));
let place = { name: CITIES[0][0], lat: CITIES[0][1], lon: CITIES[0][2], tz: CITIES[0][3] };

function bearing(lat1, lon1, lat2, lon2) {
  const p1 = lat1 * D, p2 = lat2 * D, dl = (lon2 - lon1) * D;
  const y = Math.sin(dl) * Math.cos(p2), x = Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl);
  return (Math.atan2(y, x) / D + 360) % 360;
}
function distKm(lat1, lon1, lat2, lon2) {
  const a = Math.sin((lat2 - lat1) * D / 2) ** 2 + Math.cos(lat1 * D) * Math.cos(lat2 * D) * Math.sin((lon2 - lon1) * D / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(a));
}
function sun(date, lat, lon) {
  const o = new A.Observer(lat, lon, 0), eq = A.Equator("Sun", date, o, true, true);
  return A.Horizon(date, o, eq.ra, eq.dec, "normal");
}
const wrap = a => ((a + 540) % 360) - 180;
const fmt = (d, tz, opts) => new Intl.DateTimeFormat("ar-SA-u-nu-latn-ca-gregory", Object.assign({ timeZone: tz }, opts)).format(d);
const fTime = (d, tz) => fmt(d, tz, { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
const fDay = (d, tz) => fmt(d, tz, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
function tzOffsetMs(tz, date) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: tz, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" }).formatToParts(date).map(x => [x.type, x.value]));
  return Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute, +p.second) - Math.floor(date.getTime() / 1000) * 1000;
}
function localMidnight(iso, tz) { const [y, m, d] = iso.split("-").map(Number), guess = new Date(Date.UTC(y, m - 1, d)); return new Date(guess.getTime() - tzOffsetMs(tz, guess)); }
function todayIn(tz) { const n = new Date(), o = tzOffsetMs(tz, n); return new Date(n.getTime() + o).toISOString().slice(0, 10); }

// ---- 1. The twice-a-year moment: sun over the point opposite Makkah ----
function antipodeMoments(from, count) {
  const o = new A.Observer(-MK.lat, MK.lon - 180, 0), out = [];
  let t = A.MakeTime(new Date(from.getTime() - 2 * 864e5)), prev = null, prev2 = null;
  for (let i = 0; i < 800 && out.length < count; i++) {
    const ev = A.SearchHourAngle("Sun", o, 0, t, +1), cur = { time: ev.time.date, alt: ev.hor.altitude };
    if (prev && prev2 && prev.alt > 89 && prev.alt >= prev2.alt && prev.alt >= cur.alt && prev.time >= from) out.push(prev);
    prev2 = prev; prev = cur; t = ev.time.AddDays(0.5);
  }
  return out;
}

// ---- 2. Today in your city: when does the sun sit opposite / toward Makkah? ----
function crossings(start, minutes, step, lat, lon, target) {
  // coarse scan, then bisection on each sign change of (sun azimuth - target)
  const f = t => { const h = sun(t, lat, lon); return { d: wrap(h.azimuth - target), alt: h.altitude }; };
  const hits = [];
  let lt = null, lv = null;
  for (let m = 0; m <= minutes; m += step) {
    const t = new Date(start.getTime() + m * 60000), v = f(t);
    if (lv && Math.abs(v.d) < 60 && Math.abs(lv.d) < 60 && Math.sign(v.d) !== Math.sign(lv.d) && (v.alt > 0 || lv.alt > 0)) {
      let a = lt, b = t, fa = lv;
      for (let k = 0; k < 14; k++) { const mid = new Date((a.getTime() + b.getTime()) / 2), fm = f(mid); if (Math.sign(fm.d) === Math.sign(fa.d)) { a = mid; fa = fm; } else b = mid; }
      const when = new Date((a.getTime() + b.getTime()) / 2), alt = sun(when, lat, lon).altitude;
      if (alt > 2) hits.push({ when, alt });
    }
    lt = t; lv = v;
  }
  return hits;
}
function nextDay(start, lat, lon, target) {
  for (let k = 1; k <= 366; k++) { const c = crossings(new Date(start.getTime() + k * 864e5), 1440, 20, lat, lon, target); if (c.length) return c[0]; }
  return null;
}

function compass(qibla, shadowAz) {
  const pt = (az, r) => [100 + r * Math.sin(az * D), 100 - r * Math.cos(az * D)];
  const [qx, qy] = pt(qibla, 78), arrow = (az, col, w) => { const [x, y] = pt(az, 78); return `<line x1="100" y1="100" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="${col}" stroke-width="${w}" stroke-linecap="round"/>`; };
  return `<svg viewBox="0 0 200 200" role="img" aria-label="بوصلة اتجاه مكة والظل"><circle cx="100" cy="100" r="88" fill="rgba(10,8,40,.5)" stroke="rgba(160,140,255,.35)"/>
  ${["N", "E", "S", "W"].map((k, i) => { const [x, y] = pt(i * 90, 96); return `<text x="${x}" y="${y + 4}" fill="#b7b2d9" font-size="11" text-anchor="middle">${k}</text>`; }).join("")}
  ${shadowAz == null ? "" : arrow(shadowAz, "#b388ff", 5)}${arrow(qibla, "#e9c46a", 3)}
  <circle cx="${qx.toFixed(1)}" cy="${qy.toFixed(1)}" r="6" fill="#e9c46a"/><circle cx="100" cy="100" r="5" fill="#fff"/></svg>`;
}

function render() {
  const { lat, lon, tz, name } = place, qibla = bearing(lat, lon, MK.lat, MK.lon), km = distKm(lat, lon, MK.lat, MK.lon);
  const iso = dIn.value || todayIn(tz), start = localMidnight(iso, tz);

  // big moment
  const ms = antipodeMoments(new Date(), 2), big = ms[0];
  if (big) {
    const h = sun(big.time, lat, lon), days = Math.ceil((big.time - Date.now()) / 864e5);
    const seen = CITIES.filter(c => sun(big.time, c[1], c[2]).altitude > 3).map(c => c[0]);
    $("bigWhen").innerHTML = `<div class="sh-big">${days}</div> يوماً · ${fDay(big.time, "Asia/Riyadh")} الساعة <b>${fTime(big.time, "Asia/Riyadh")}</b> بتوقيت مكة`;
    $("bigYou").innerHTML = h.altitude > 0
      ? `في ${name}: الساعة <b>${fTime(big.time, tz)}</b> (${fDay(big.time, tz)}) تكون الشمس ظاهرة عندك على ارتفاع ${h.altitude.toFixed(0)}°، فيشير ظلك إلى مكة. ☀️`
      : `في ${name}: تكون الشمس تحت الأفق في تلك اللحظة (الساعة ${fTime(big.time, tz)} عندك)، فلا تُرى اللحظة من مدينتك.`;
    $("bigSeen").textContent = seen.length ? "من المدن التي تُرى منها اللحظة: " + seen.join("، ") + "." : "";
    $("bigNext").textContent = ms[1] ? `وبعدها: ${fDay(ms[1].time, "Asia/Riyadh")} الساعة ${fTime(ms[1].time, "Asia/Riyadh")} بتوقيت مكة.` : "";
  }

  // daily moments
  $("qibla").textContent = qibla.toFixed(1) + "°";
  $("dist").textContent = Math.round(km).toLocaleString("en-US") + " كم";
  const out = $("daily");
  if (km < 20) { out.innerHTML = "<li>أنت في مكة نفسها، فالظل لا يشير إليها بل حولها. جرّب مدينة أخرى.</li>"; $("comp").innerHTML = compass(qibla, null); return; }
  const tB = (qibla + 180) % 360, toward = crossings(start, 1440, 10, lat, lon, tB), facing = crossings(start, 1440, 10, lat, lon, qibla);
  const li = [];
  toward.forEach(x => li.push(`<li>☀️ <b>${fTime(x.when, tz)}</b>: ظلك يشير إلى مكة، والشمس خلفك على ارتفاع ${x.alt.toFixed(0)}°.</li>`));
  facing.forEach(x => li.push(`<li>🌞 <b>${fTime(x.when, tz)}</b>: الشمس في اتجاه مكة تماماً، فإذا استقبلت الشمس استقبلت مكة، وظلك خلفك (ارتفاع الشمس ${x.alt.toFixed(0)}°).</li>`));
  if (!toward.length) {
    const n = nextDay(start, lat, lon, tB);
    li.push(n ? `<li>☀️ أقرب يوم يشير فيه ظلك إلى مكة في ${name}: <b>${fDay(n.when, tz)}</b> قرابة الساعة <b>${fTime(n.when, tz)}</b>.</li>`
              : `<li>☀️ من ${name} لا تقف الشمس خلفك في اتجاه مكة خلال السنة القادمة، لأن الشمس لا تمر هنا في الجهة المقابلة لمكة وهي فوق الأفق. لكن لحظة المرتين في السنة أعلاه قد تصلك.</li>`);
  }
  if (!facing.length) {
    const n = nextDay(start, lat, lon, qibla);
    li.push(n ? `<li>🌞 أقرب يوم تكون فيه الشمس في اتجاه مكة تماماً من ${name}: <b>${fDay(n.when, tz)}</b> قرابة الساعة <b>${fTime(n.when, tz)}</b>.</li>`
              : `<li>🌞 من ${name} لا تمر الشمس في اتجاه مكة تماماً خلال السنة القادمة.</li>`);
  }
  out.innerHTML = li.join("");
  const now = sun(new Date(), lat, lon);
  $("comp").innerHTML = compass(qibla, now.altitude > 0 ? (now.azimuth + 180) % 360 : null);
  $("nowTxt").textContent = now.altitude > 0 ? `ظلك الآن يتجه ${((now.azimuth + 180) % 360).toFixed(0)}° واتجاه مكة ${qibla.toFixed(0)}°.` : "الشمس الآن تحت الأفق عندك، فلا ظل.";
}

sel.onchange = () => { const c = CITIES[+sel.value]; place = { name: c[0], lat: c[1], lon: c[2], tz: c[3] }; dIn.value = todayIn(place.tz); render(); };
dIn.onchange = render;
$("geo").onclick = () => {
  if (!navigator.geolocation) return;
  navigator.geolocation.getCurrentPosition(p => {
    place = { name: "موقعك", lat: p.coords.latitude, lon: p.coords.longitude, tz: Intl.DateTimeFormat().resolvedOptions().timeZone };
    dIn.value = todayIn(place.tz); render();
  }, () => { $("geo").textContent = "تعذّر تحديد الموقع"; });
};
dIn.value = todayIn(place.tz);
render();
"""


def body(next_moment: dict | None) -> str:
    static = ""
    if next_moment:
        static = (f'<p class="muted">اللحظة القادمة: <bdi dir="ltr">{html.escape(next_moment["date_makkah"])}</bdi> '
                  f'الساعة {html.escape(next_moment["time_makkah"])} بتوقيت مكة.</p>')
    cities = json.dumps(CITIES, ensure_ascii=False)
    return f"""{CSS}<div class="card"><h1>ظلك يشير إلى مكة</h1>
<p class="note">مرتين في السنة تقف الشمس فوق الكعبة تماماً، فيشير الظل إلى عكس اتجاهها. ومرتين أخريين تقف الشمس فوق النقطة المقابلة لمكة على الطرف الآخر من الأرض، في المحيط الهادئ. في تلك اللحظة، يشير ظل كل شيء تطلع عليه الشمس إلى مكة.</p>
{static}</div>
<div class="card"><b>اختر مدينتك</b>
<div class="sh-row"><select id="city" aria-label="المدينة"></select><button class="btn alt" id="geo">📍 استخدم موقعي</button><input type="date" id="day" aria-label="التاريخ"></div>
<p class="muted">يُحسب كل شيء في متصفحك، ولا يُرسل موقعك إلى أي مكان.</p></div>
<div class="card"><b>اللحظة الكبرى: الشمس فوق النقطة المقابلة لمكة</b>
<div id="bigWhen" style="margin:8px 0">يُحسب…</div><p id="bigYou"></p><p class="muted" id="bigSeen"></p><p class="muted" id="bigNext"></p></div>
<div class="card"><b>في مدينتك: متى يشير ظلك إلى مكة؟</b>
<p class="muted">اتجاه مكة من هنا: <b id="qibla">—</b> من الشمال · المسافة: <b id="dist">—</b></p>
<ul class="sh-list" id="daily"></ul>
<div class="compass"><div id="comp"></div><div><p id="nowTxt"></p>
<p class="key muted"><i style="background:#e9c46a"></i>اتجاه مكة<br><i style="background:#b388ff"></i>اتجاه ظلك الآن</p></div></div></div>
<div class="card"><p class="muted">حساب هندسي تقريبي للتعلّم والمتعة، يعتمد على موقع الشمس وحده. ليس مرجعاً لتحديد القبلة للصلاة.</p></div>
<script src="{ASTRO_URL}"></script>
<script>{JS.replace("__CITIES__", cities)}</script>"""

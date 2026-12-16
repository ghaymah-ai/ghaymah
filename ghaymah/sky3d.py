"""The interactive Earth centred on Makkah (three.js + Astronomy Engine). Fixed code: Ghaymah never edits this.

A globe with the real day and night, the point where the sun is overhead and its track for the day,
and qibla arcs from cities around the world converging on Makkah.
Everything is calculated in the visitor's browser. If WebGL or JavaScript is missing, the hero hides.
"""

import json

THREE_URL = "https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.module.js"
ASTRO_URL = "https://cdn.jsdelivr.net/npm/astronomy-engine@2.1.19/astronomy.browser.min.js"

CSS = """
.hero{display:flex;flex-direction:column;height:min(84vh,760px);min-height:520px;margin:0 0 22px;background:#06051a;border-top:1px solid rgba(140,120,255,.18);border-bottom:1px solid rgba(140,120,255,.18)}
.stage{position:relative;flex:1;min-height:0;overflow:hidden;touch-action:none}
.hero canvas{display:block;width:100%;height:100%;cursor:grab}
.hero canvas:active{cursor:grabbing}
.hero .lbl{position:absolute;transform:translate(-50%,-150%);font-size:.8rem;color:rgba(255,255,255,.82);text-shadow:0 0 6px rgba(0,0,0,.9);pointer-events:none;white-space:nowrap}
.hero .lbl b{color:#fff;margin-inline-start:4px}
.hero .lbl.cmp{color:#7fe3ee;font-size:.72rem;transform:translate(-50%,-50%);opacity:.8}
.hero .lbl.home{color:#e9c46a;font-weight:700;font-size:.95rem;transform:translate(-50%,-120%)}
.hero .lbl.city{font-size:.68rem;color:#9fe9f0;opacity:.7;transform:translate(-50%,-170%)}
.clock{position:absolute;top:18px;left:24px;direction:ltr;text-align:left;pointer-events:none}
.clock .t{font-size:2.6rem;font-weight:300;letter-spacing:1px;line-height:1;color:#fff}
.clock .dt{direction:rtl;text-align:left;font-size:.82rem;color:rgba(255,255,255,.62);margin-top:6px}
.big{position:absolute;left:50%;bottom:22px;transform:translateX(-50%);text-align:center;pointer-events:none;width:94%}
.big .n{direction:ltr;unicode-bidi:isolate;font-size:clamp(2.6rem,7vw,4.6rem);font-weight:700;line-height:1;color:#fff;text-shadow:0 0 30px rgba(150,120,255,.55)}
.big .s{font-size:1.05rem;color:rgba(255,255,255,.85);margin-top:6px}
.chips{display:flex;flex-wrap:wrap;justify-content:center;gap:6px 22px;margin-top:12px;font-size:.95rem;color:rgba(255,255,255,.85)}
.chips span b{margin-inline-start:4px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-inline-end:7px;vertical-align:middle;box-shadow:0 0 8px currentColor}
.legend{position:absolute;left:24px;top:104px;display:flex;flex-direction:column;align-items:flex-start;gap:5px;font-size:.72rem;color:rgba(255,255,255,.6);pointer-events:none}
.hint{position:absolute;bottom:18px;left:24px;font-size:.75rem;color:rgba(255,255,255,.55);pointer-events:none}
.overhead{position:absolute;top:18px;left:50%;transform:translateX(-50%);color:#e9c46a;font-weight:700;background:rgba(6,5,26,.6);border:1px solid rgba(233,196,106,.5);padding:5px 16px;border-radius:99px;pointer-events:none;display:none}
.hud{padding:12px 18px 14px;background:#0a0922;border-top:1px solid rgba(140,120,255,.15);display:flex;flex-direction:column;gap:8px}
.hud .row{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.hud input[type=range]{flex:1;min-width:200px;accent-color:#e9c46a;direction:ltr}
.hud input[type=date]{background:rgba(255,255,255,.08);color:#fff;border:1px solid rgba(255,255,255,.15);border-radius:8px;padding:4px 8px;font:inherit;font-size:.85rem;color-scheme:dark}
.hud button{background:rgba(255,255,255,.08);color:#fff;border:1px solid rgba(255,255,255,.15);border-radius:99px;padding:5px 14px;font:inherit;font-size:.85rem;cursor:pointer}
.hud button:hover{background:rgba(255,255,255,.18)}
.hud button.gold{border-color:rgba(233,196,106,.7);color:#e9c46a}
.wx{position:absolute;top:16px;right:20px;text-align:right;pointer-events:none;background:rgba(6,5,26,.45);border:1px solid rgba(160,140,255,.22);border-radius:16px;padding:10px 14px;backdrop-filter:blur(4px);min-width:120px}
.wx .t{direction:ltr;text-align:right;font-size:2.4rem;font-weight:700;line-height:1;color:#fff}
.wx .l{font-size:.78rem;color:rgba(255,255,255,.7);margin-top:4px}
.wx .r{display:flex;flex-direction:column;gap:2px;margin-top:8px;font-size:.82rem;color:rgba(255,255,255,.88)}
.wx .r b{direction:ltr;unicode-bidi:isolate}
.wx .hi{color:#f4a261}.wx .lo{color:#8ecae6}
@media (max-width:700px){.wx{top:12px;right:12px;padding:8px 11px;min-width:0;max-width:47vw}.clock .dt{max-width:44vw;text-align:right;direction:rtl}.wx .t{font-size:1.9rem}.wx .r{font-size:.74rem}.clock{top:14px;left:14px}.overhead{top:auto;bottom:150px;font-size:.85rem}.clock .t{font-size:1.8rem}.legend,.hint{display:none}.chips{font-size:.82rem;gap:4px 14px}.big{bottom:12px}}
.no3d .hero{display:none}
.heat svg{width:100%;height:auto;display:block}
"""

LEGEND = [("#ffcf6b", "الشمس العمودية"), ("#e9c46a", "مكة"), ("#7fe3ee", "اتجاه القبلة"), ("#b388ff", "الليل والنهار")]

# Arcs from cities around the world to Makkah (the qibla direction is the start of each arc)
CITIES = [
    ("جاكرتا", -6.2, 106.85), ("إسطنبول", 41.01, 28.98), ("القاهرة", 30.04, 31.24), ("لندن", 51.51, -0.13),
    ("نيويورك", 40.71, -74.01), ("لاغوس", 6.52, 3.38), ("كراتشي", 24.86, 67.01), ("دكا", 23.81, 90.41),
    ("كوالالمبور", 3.14, 101.69), ("موسكو", 55.76, 37.62), ("طشقند", 41.30, 69.24), ("جوهانسبرغ", -26.20, 28.05),
    ("تورنتو", 43.65, -79.38), ("سيدني", -33.87, 151.21), ("الرباط", 34.02, -6.84), ("باريس", 48.86, 2.35),
    ("بكين", 39.90, 116.40), ("داكار", 14.72, -17.47), ("ساو باولو", -23.55, -46.63), ("الخرطوم", 15.50, 32.56),
]


def hero_html(cfg: dict, day_url: str, night_url: str) -> str:
    cfg = dict(cfg, cities=CITIES, day=day_url, night=night_url)
    legend = "".join(f'<span><i class="dot" style="background:{c};color:{c}"></i>{t}</span>' for c, t in LEGEND)
    return f"""<section class="hero" id="hero" aria-label="الأرض ومكة الآن، تفاعلية">
<div class="stage" id="stage"><canvas id="sky"></canvas><div id="labels"></div>
<div class="clock"><div class="t" id="clk">--:--</div><div class="dt" id="dt"></div></div>
<div class="wx" id="wx" hidden><div class="t" id="wxT">--</div><div class="l" id="wxL"></div><div class="r" id="wxR"></div></div>
<div class="hint" id="hint">اسحب لتدوير الأرض · Drag to spin the Earth</div>
<div class="overhead" id="overhead">☀ الشمس عمودية فوق مكة الآن تقريباً</div>
<div class="big"><div class="n" id="bigN">--</div><div class="s" id="bigS"></div><div class="chips" id="chips"></div></div>
<div class="legend">{legend}</div></div>
<div class="hud">
 <div class="row"><input type="range" id="t" min="0" max="1439" step="1" aria-label="الوقت"></div>
 <div class="row">
  <button id="now">الآن</button><button id="play">▶ تشغيل اليوم</button>
  <button id="zen" class="gold">☀ لحظة التعامد</button><button id="home">◎ مكة</button>
  <input type="date" id="d" aria-label="التاريخ">
 </div>
</div></section>
<script>window.GHAYMAH={json.dumps(cfg, ensure_ascii=False)};</script>
<script src="{ASTRO_URL}"></script>
<script type="module">{JS.replace("__THREE__", THREE_URL)}</script>"""


JS = r"""
import * as THREE from "__THREE__";
const A = window.Astronomy, G = window.GHAYMAH;
const hero = document.getElementById("hero"), canvas = document.getElementById("sky"), labels = document.getElementById("labels");
let renderer;
try { if (!A) throw new Error("astronomy"); renderer = new THREE.WebGLRenderer({ canvas, antialias: true }); }
catch (e) { document.documentElement.classList.add("no3d"); throw e; }
const mobile = matchMedia("(max-width: 700px)").matches, still = matchMedia("(prefers-reduced-motion: reduce)").matches;
renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 2));
renderer.setClearColor(0x06051a);
const $ = id => document.getElementById(id);
const D2R = Math.PI / 180, OFFSET_MS = 3 * 3600e3, EARTH_KM = 6371;
const obs = new A.Observer(G.lat, G.lon, G.elev), geo = new A.Observer(0, 0, 0);

// lat/lon -> point on the unit sphere, matching three.js sphere UVs (equirectangular maps)
const ll = (lat, lon, r = 1) => new THREE.Vector3(Math.cos(lat * D2R) * Math.cos(lon * D2R) * r, Math.sin(lat * D2R) * r, -Math.cos(lat * D2R) * Math.sin(lon * D2R) * r);
const MAKKAH = ll(G.lat, G.lon);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(mobile ? 50 : 36, 1, 0.01, 200);
const add = o => (scene.add(o), o);

const GLOW = (() => {
  const c = document.createElement("canvas"); c.width = c.height = 64; const g = c.getContext("2d");
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(.2, "rgba(255,255,255,.8)"); gr.addColorStop(.5, "rgba(255,255,255,.2)"); gr.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c);
})();
function glow(color, size, opacity = 1) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: GLOW, color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false }));
  s.scale.setScalar(size); return add(s);
}
const pointsMat = (color, size, opacity) => new THREE.PointsMaterial({ map: GLOW, color, size, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false });

// ---------- stars ----------
let seed = 5; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const sp = [];
for (let i = 0; i < (mobile ? 900 : 1800); i++) { const u = rnd() * 2 - 1, t = rnd() * 6.2832, r = 40 + rnd() * 40; sp.push(Math.sqrt(1 - u * u) * Math.cos(t) * r, u * r, Math.sqrt(1 - u * u) * Math.sin(t) * r); }
add(new THREE.Points(new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(sp, 3)), pointsMat(0xdcd6ff, .35, .85)));

// ---------- Earth with real day / night ----------
const loader = new THREE.TextureLoader();
const tex = url => { const t = loader.load(url, () => (need = true)); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
const earthMat = new THREE.ShaderMaterial({
  uniforms: { dayMap: { value: tex(G.day) }, nightMap: { value: tex(G.night) }, sunDir: { value: new THREE.Vector3(1, 0, 0) } },
  vertexShader: `varying vec2 vUv; varying vec3 vN; varying vec3 vView;
    void main(){ vUv = uv; vec4 wp = modelMatrix*vec4(position,1.0); vN = normalize(mat3(modelMatrix)*normal); vView = cameraPosition - wp.xyz; gl_Position = projectionMatrix*viewMatrix*wp; }`,
  fragmentShader: `uniform sampler2D dayMap; uniform sampler2D nightMap; uniform vec3 sunDir;
    varying vec2 vUv; varying vec3 vN; varying vec3 vView;
    void main(){
      vec3 n = normalize(vN); float d = dot(n, sunDir);
      float k = smoothstep(-0.10, 0.16, d);
      vec3 day = texture2D(dayMap, vUv).rgb * (0.30 + 0.95 * max(d, 0.0));
      vec3 night = texture2D(nightMap, vUv).rgb * vec3(1.25, 1.1, 0.95) + vec3(0.006, 0.006, 0.02);
      vec3 col = mix(night, day, k);
      col += vec3(1.0, 0.45, 0.18) * 0.13 * exp(-pow(d / 0.05, 2.0));
      float f = pow(1.0 - max(dot(n, normalize(vView)), 0.0), 3.0);
      col += vec3(0.42, 0.38, 1.0) * f * 0.3;
      gl_FragColor = vec4(col, 1.0);
      #include <colorspace_fragment>
    }`
});
add(new THREE.Mesh(new THREE.SphereGeometry(1, 96, 64), earthMat));
add(new THREE.Mesh(new THREE.SphereGeometry(1.09, 64, 48), new THREE.ShaderMaterial({
  side: THREE.BackSide, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false,
  vertexShader: "varying vec3 vN; varying vec3 vView; void main(){ vec4 wp = modelMatrix*vec4(position,1.0); vN = normalize(mat3(modelMatrix)*normal); vView = normalize(cameraPosition - wp.xyz); gl_Position = projectionMatrix*viewMatrix*wp; }",
  fragmentShader: "varying vec3 vN; varying vec3 vView; void main(){ float i = pow(max(0.0, 0.62 + dot(vN, vView)), 5.0); gl_FragColor = vec4(vec3(0.45,0.38,1.0)*i*1.2, i); }"
})));

// ---------- Makkah: beam, glow and pulsing rings ----------
const up = MAKKAH.clone(), q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), up);
const beamMat = new THREE.ShaderMaterial({
  transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
  vertexShader: "varying float vH; void main(){ vH = uv.y; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }",
  fragmentShader: "varying float vH; void main(){ gl_FragColor = vec4(1.0, 0.82, 0.45, (1.0 - vH) * 0.85); }"
});
const beam = add(new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.012, 0.32, 16, 1, true), beamMat));
beam.quaternion.copy(q); beam.position.copy(up.clone().multiplyScalar(1.16));
const home = glow(0xffd27a, .09, 1); home.position.copy(up.clone().multiplyScalar(1.004));
glow(0xffb347, .26, .45).position.copy(up.clone().multiplyScalar(1.004));
const rings = [0, 1, 2].map(i => {
  const m = add(new THREE.Mesh(new THREE.RingGeometry(.96, 1, 64), new THREE.MeshBasicMaterial({ color: 0xe9c46a, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })));
  m.quaternion.copy(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), up)); m.position.copy(up.clone().multiplyScalar(1.003)); m.phase = i / 3; return m;
});

// ---------- qibla arcs from world cities, with light pulses travelling to Makkah ----------
const arcs = [], pulsePos = [];
for (const [name, la, lo] of G.cities) {
  const a = ll(la, lo), ang = a.angleTo(MAKKAH), h = .04 + .22 * ang / Math.PI, pts = [];
  for (let i = 0; i <= 80; i++) {
    const t = i / 80, s = Math.sin(ang);
    const v = a.clone().multiplyScalar(Math.sin((1 - t) * ang) / s).add(MAKKAH.clone().multiplyScalar(Math.sin(t * ang) / s));
    pts.push(v.normalize().multiplyScalar(1 + h * Math.sin(Math.PI * t)));
  }
  const line = add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0x7fe3ee, transparent: true, opacity: .32, blending: THREE.AdditiveBlending, depthWrite: false })));
  const dot = glow(0x7fe3ee, .035, .9); dot.position.copy(a.clone().multiplyScalar(1.003));
  arcs.push({ name, pts, a, line, off: rnd(), speed: .08 + rnd() * .06 });
}
const pulses = add(new THREE.Points(new THREE.BufferGeometry(), pointsMat(0xbff6fb, .05, 1)));

// ---------- the point where the sun is overhead, and its track for the day ----------
const subSun = glow(0xffcf6b, .16, 1), subHalo = glow(0xff9f43, .5, .35);
const track = add(new THREE.Points(new THREE.BufferGeometry(), pointsMat(0xffcf6b, .03, .85)));
const sunRay = add(new THREE.Line(new THREE.BufferGeometry(), new THREE.LineDashedMaterial({ color: 0xffcf6b, dashSize: .03, gapSize: .025, transparent: true, opacity: .6, blending: THREE.AdditiveBlending, depthWrite: false })));

// ---------- labels ----------
const lbl = {};
function label(key, cls = "", text = "") { const el = document.createElement("div"); el.className = "lbl " + cls; el.innerHTML = text; labels.appendChild(el); lbl[key] = el; return el; }
label("makkah", "home", "مكة"); label("sun", "", "");
arcs.forEach((c, i) => label("c" + i, "city", c.name));
function place(key, vec, show) {
  const el = lbl[key];
  const facing = vec.clone().normalize().dot(camera.position.clone().normalize()) > .18;
  if (!show || !facing) { el.style.display = "none"; return; }
  const v = vec.clone().project(camera);
  if (v.z > 1 || Math.abs(v.x) > 1.05 || Math.abs(v.y) > 1.05) { el.style.display = "none"; return; }
  el.style.display = "block"; el.style.left = ((v.x + 1) / 2 * canvas.clientWidth) + "px"; el.style.top = ((1 - v.y) / 2 * canvas.clientHeight) + "px";
}

// ---------- camera orbit: centred on Makkah, drag to spin, gentle sway when idle ----------
const HOME = { lat: 8, lon: G.lon + 16 };
let camLat = HOME.lat, camLon = HOME.lon, dist = mobile ? 4.5 : 4.5, drag = null, lastTouch = -1e9, fly = null;
canvas.addEventListener("pointerdown", e => { $("hint").style.display = "none"; fly = null; drag = { x: e.clientX, y: e.clientY, lat: camLat, lon: camLon }; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener("pointermove", e => {
  if (!drag) return; const k = 160 / canvas.clientHeight;
  camLon = drag.lon - (e.clientX - drag.x) * k; camLat = Math.max(-80, Math.min(80, drag.lat + (e.clientY - drag.y) * k)); lastTouch = performance.now();
});
const end = () => { drag = null; lastTouch = performance.now(); };
canvas.addEventListener("pointerup", end); canvas.addEventListener("pointercancel", end);
canvas.addEventListener("wheel", e => { e.preventDefault(); dist = Math.max(1.8, Math.min(7, dist + e.deltaY * .002)); lastTouch = performance.now(); }, { passive: false });
const goHome = () => { fly = { lat: HOME.lat, lon: HOME.lon }; lastTouch = performance.now(); };
$("home").onclick = goHome;

// ---------- time ----------
const tIn = $("t"), dIn = $("d"), playBtn = $("play");
let when = new Date(), playing = false, dayKey = "", need = true;
const stop = () => { playing = false; playBtn.textContent = "▶ تشغيل اليوم"; };
function syncInputs() { const l = new Date(when.getTime() + OFFSET_MS); dIn.value = l.toISOString().slice(0, 10); tIn.value = l.getUTCHours() * 60 + l.getUTCMinutes(); }
function fromInputs() { const [y, m, d] = dIn.value.split("-").map(Number); when = new Date(Date.UTC(y, m - 1, d) - OFFSET_MS + Number(tIn.value) * 60000); }
tIn.addEventListener("input", () => { stop(); fromInputs(); });
dIn.addEventListener("change", fromInputs);
$("now").onclick = () => { stop(); when = new Date(); syncInputs(); };
playBtn.onclick = () => { playing = !playing; playBtn.textContent = playing ? "❚❚ إيقاف" : "▶ تشغيل اليوم"; };
$("zen").onclick = () => {
  if (!G.zenith) return; stop();
  const [h, mi] = G.zenith.time_local.split(":").map(Number);
  dIn.value = G.zenith.date; tIn.value = h * 60 + mi; fromInputs(); goHome();
  hero.scrollIntoView({ behavior: "smooth", block: "start" });
};
document.querySelectorAll("[data-zenith]").forEach(b => b.addEventListener("click", () => $("zen").click()));

function subsolar(date) {
  const eq = A.Equator("Sun", date, geo, true, true);
  let lon = (eq.ra - A.SiderealTime(date)) * 15; lon = ((lon + 540) % 360) - 180;
  return { lat: eq.dec, lon };
}
const TZ = "Asia/Riyadh";
const fT = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: TZ });
const fG = new Intl.DateTimeFormat("ar-SA-u-ca-gregory-nu-latn", { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: TZ });
const fH = new Intl.DateTimeFormat("ar-SA-u-ca-islamic-umalqura-nu-latn", { day: "numeric", month: "long", year: "numeric", timeZone: TZ });
const num = (n, d = 1) => n.toLocaleString("en-US", { maximumFractionDigits: d });
let sunPos = new THREE.Vector3();

function update() {
  const l = new Date(when.getTime() + OFFSET_MS), key = l.toISOString().slice(0, 10);
  if (key !== dayKey) {
    dayKey = key; const start = Date.UTC(l.getUTCFullYear(), l.getUTCMonth(), l.getUTCDate()) - OFFSET_MS, tp = [];
    for (let i = 0; i < 24 * 60; i += 6) { const s = subsolar(new Date(start + i * 60000)); tp.push(ll(s.lat, s.lon, 1.006)); }
    track.geometry.setFromPoints(tp);
  }
  const ss = subsolar(when), sd = ll(ss.lat, ss.lon);
  earthMat.uniforms.sunDir.value.copy(sd);
  sunPos = sd.clone().multiplyScalar(1.008);
  subSun.position.copy(sunPos); subHalo.position.copy(sunPos);
  const ang = sd.angleTo(MAKKAH), km = ang * EARTH_KM;
  sunRay.geometry.setFromPoints([sunPos, MAKKAH.clone().multiplyScalar(1.008)]); sunRay.computeLineDistances(); sunRay.visible = km > 150;

  const hz = (() => { const eq = A.Equator("Sun", when, obs, true, true); return A.Horizon(when, obs, eq.ra, eq.dec, "normal"); })();
  const illum = A.Illumination("Moon", when).phase_fraction * 100;
  lbl.sun.innerHTML = km < 150 ? "" : "الشمس عمودية هنا";
  $("clk").textContent = fT.format(when);
  $("dt").textContent = fG.format(when) + " · " + fH.format(when);
  $("bigN").textContent = num(hz.altitude) + "°";
  $("bigS").textContent = hz.altitude > 0 ? "ارتفاع الشمس فوق مكة" : "الشمس تحت أفق مكة · ليل";
  const len = hz.altitude > .3 ? 3 / Math.tan(hz.altitude * D2R) : null;
  const chips = [
    `<span><i class="dot" style="background:#ffcf6b;color:#ffcf6b"></i>الشمس عمودية على بُعد:<b>${km < 25 ? "مكة نفسها" : Math.round(km).toLocaleString("en-US") + " كم"}</b></span>`,
    `<span><i class="dot" style="background:#b388ff;color:#b388ff"></i>ظل عمود 3 م:<b>${len === null ? "لا ظل" : len < .05 ? "يكاد يختفي" : num(len, 2) + " م"}</b></span>`,
    `<span><i class="dot" style="background:#cfd8ff;color:#cfd8ff"></i>إضاءة القمر:<b>${Math.round(illum)}%</b></span>`,
  ];
  $("chips").innerHTML = chips.join("");
  $("overhead").style.display = hz.altitude > 85 ? "block" : "none";
  weather(key, l.getUTCHours());
}

// ---------- today's weather over the globe (from Ghaymah's morning record) ----------
function weather(key, hour) {
  const w = G.wx; if (!w) return;
  $("wx").hidden = false;
  const hv = key === w.date && w.hourly ? w.hourly[hour] : undefined, has = typeof hv === "number";
  $("wxT").textContent = (has ? hv : w.max) + "°";
  $("wxL").innerHTML = has ? `الإحساس بالحرارة <bdi dir="ltr">${String(hour).padStart(2, "0")}:00</bdi>` : `عظمى يوم <bdi dir="ltr">${w.date}</bdi>`;
  $("wxR").innerHTML = `<span>العظمى <b class="hi">${w.max}°</b> · الصغرى <b class="lo">${w.min}°</b></span>` +
    `<span>المطر <b>${w.rain}%</b> · الرياح <b>${w.wind}</b> كم/س</span>` +
    `<span>الأشعة فوق البنفسجية <b>${w.uv}</b></span>`;
}

function resize() { const w = canvas.clientWidth, h = canvas.clientHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.setViewOffset(w, h, 0, h * (mobile ? .11 : .09), w, h); camera.updateProjectionMatrix(); }
addEventListener("resize", resize);
let visible = true; new IntersectionObserver(e => { visible = e[0].isIntersecting; }).observe(hero);

let last = performance.now(), lastKey = -1, clock = 0;
function frame(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now;
  if (visible && !document.hidden) {
    clock += dt;
    if (playing) {
      when = new Date(when.getTime() + 8 * 60000);
      const l = new Date(when.getTime() + OFFSET_MS); if (l.getUTCHours() === 0 && l.getUTCMinutes() < 8) when = new Date(when.getTime() - 864e5);
      syncInputs();
    }
    if (when.getTime() !== lastKey) { update(); lastKey = when.getTime(); }
    if (fly) { camLat += (fly.lat - camLat) * .08; camLon += (fly.lon - camLon) * .08; if (Math.abs(fly.lat - camLat) + Math.abs(fly.lon - camLon) < .05) fly = null; }
    else if (!drag && !still && now - lastTouch > 6000) { camLon += (HOME.lon + Math.sin(clock * .12) * 10 - camLon) * .01; camLat += (HOME.lat - camLat) * .01; }

    camera.position.copy(ll(camLat, camLon, dist)); camera.lookAt(0, 0, 0);
    rings.forEach(r => { const p = (clock * .45 + r.phase) % 1; r.scale.setScalar(.02 + p * .16); r.material.opacity = (1 - p) * .8; });
    // pulses travel along each arc toward Makkah
    const pp = [];
    arcs.forEach(c => { for (let j = 0; j < 3; j++) { const t = (clock * c.speed + c.off - j * .012) % 1; pp.push(c.pts[Math.floor(t * 80)]); } });
    pulses.geometry.setFromPoints(pp);

    renderer.render(scene, camera);
    place("makkah", MAKKAH.clone().multiplyScalar(1.33), true);
    place("sun", sunPos, true);
    arcs.forEach((c, i) => place("c" + i, c.a, !mobile));
  }
  requestAnimationFrame(frame);
}
syncInputs(); resize(); requestAnimationFrame(frame);
window.__ghaymahSky = { set: iso => { stop(); when = new Date(iso); syncInputs(); }, cam: (la, lo, d) => { fly = null; camLat = la; camLon = lo; if (d) dist = d; lastTouch = performance.now(); }, zen: () => $("zen").click() };
"""


def heat_svg(hourly: list, window: str | None) -> str:
    """Small SVG curve of today's 'feels like' temperature, hour by hour."""
    if not hourly:
        return ""
    w, h, pad = 720, 170, 28
    lo, hi = min(hourly) - 1, max(hourly) + 1
    xs = [pad + i * (w - 2 * pad) / (len(hourly) - 1) for i in range(len(hourly))]
    ys = [h - pad - (v - lo) / (hi - lo) * (h - 2 * pad) for v in hourly]
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    area = f"{xs[0]:.1f},{h - pad} " + pts + f" {xs[-1]:.1f},{h - pad}"
    band = ""
    if window:
        a, b = (int(t[:2]) for t in window.split("-"))
        x0, x1 = xs[min(a, len(xs) - 1)], xs[min(b, len(xs) - 1)]
        band = f'<rect x="{x0:.1f}" y="{pad - 6}" width="{x1 - x0:.1f}" height="{h - 2 * pad + 6}" fill="#e9c46a" opacity=".13" rx="6"/>'
    ticks = "".join(
        f'<text x="{xs[i]:.1f}" y="{h - 8}" fill="#b9c7da" font-size="11" text-anchor="middle">{i:02d}</text>' for i in range(0, len(xs), 3))
    imax = hourly.index(max(hourly))
    peak = f'<circle cx="{xs[imax]:.1f}" cy="{ys[imax]:.1f}" r="4" fill="#e9c46a"/><text x="{xs[imax]:.1f}" y="{ys[imax] - 10:.1f}" class="pk" fill="#fff" font-size="13" text-anchor="middle">{max(hourly)}°</text>'
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="منحنى الإحساس بالحرارة خلال اليوم" style="direction:ltr">'
            f'<defs><linearGradient id="hg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e76f51" stop-opacity=".55"/><stop offset="1" stop-color="#e76f51" stop-opacity="0"/></linearGradient></defs>'
            f'{band}<polygon points="{area}" fill="url(#hg)"/><polyline points="{pts}" fill="none" stroke="#f4a261" stroke-width="2.5" stroke-linejoin="round"/>{peak}{ticks}</svg>')

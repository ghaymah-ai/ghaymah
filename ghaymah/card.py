"""Daily share card: one portrait image (1080x1350) of today's sky over Makkah, for WhatsApp and social media.
Drawn with Pillow from the saved record. No AI, no images of people or places."""

import random
from datetime import date
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, features

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
W, H = 1080, 1350
INK, SOFT, GOLD, LINE = (244, 243, 255), (183, 178, 217), (233, 196, 106), (160, 140, 255)

RAQM = features.check("raqm")
DAYS_AR = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def _ltr(x) -> str:
    """Keep a number like 25° or 13:00-19:00 in left-to-right order inside Arabic text."""
    return f"\u202a{x}\u202c"


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "IBMPlexSansArabic-Bold.ttf" if bold else "IBMPlexSansArabic-Regular.ttf"
    engine = ImageFont.Layout.RAQM if RAQM else ImageFont.Layout.BASIC
    return ImageFont.truetype(str(FONTS / name), size, layout_engine=engine)


def _shape(text: str) -> str:
    """Without libraqm, Pillow cannot join Arabic letters or order right-to-left text, so do it here."""
    if RAQM:
        return text
    import arabic_reshaper
    from bidi.algorithm import get_display
    return get_display(arabic_reshaper.reshape(text))


def _text(d: ImageDraw.ImageDraw, xy, text: str, font, fill, anchor="ra"):
    kw = {"direction": "rtl"} if RAQM else {}
    d.text(xy, _shape(text), font=font, fill=fill, anchor=anchor, **kw)


def _width(d: ImageDraw.ImageDraw, text: str, font) -> float:
    kw = {"direction": "rtl"} if RAQM else {}
    return d.textlength(_shape(text), font=font, **kw)


def _wrap(d, text: str, font, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and _width(d, trial, font) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + ([cur] if cur else [])


def _background(seed: str) -> Image.Image:
    img = Image.new("RGB", (W, H))
    bg = ImageDraw.Draw(img)
    top, mid, bot = (6, 5, 26), (21, 18, 61), (36, 26, 85)
    for y in range(H):
        t = y / (H - 1)
        a, b, k = (top, mid, t / .75) if t < .75 else (mid, bot, (t - .75) / .25)
        row = tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))
        bg.line((0, y, W, y), fill=row)
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((W * .1, -H * .25, W * .9, H * .35), fill=(70, 50, 170))
    img = Image.blend(img, Image.composite(glow, img, glow.convert("L").point(lambda v: 110 if v else 0)).filter(ImageFilter.GaussianBlur(120)), .55)
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for _ in range(170):
        x, y, r = rnd.randint(0, W), rnd.randint(0, int(H * .6)), rnd.choice((1, 1, 1, 2))
        c = rnd.randint(140, 235)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(c, c, min(255, c + 20)))
    return img


def _cloud(d, x, y, s=1.0):
    for cx, cy, r in ((0, 10, 22), (26, -4, 30), (54, 8, 22)):
        d.ellipse((x + cx * s - r * s, y + cy * s - r * s, x + cx * s + r * s, y + cy * s + r * s), fill=INK)
    d.rounded_rectangle((x - 22 * s, y + 8 * s, x + 76 * s, y + 32 * s), radius=int(12 * s), fill=INK)


def _moon(r: int, illum_pct: int, waxing: bool) -> Image.Image:
    """Mask of the lit part of the moon (simple phase drawing)."""
    lit = Image.new("L", (2 * r + 1, 2 * r + 1), 0)
    ld = ImageDraw.Draw(lit)
    ld.ellipse((0, 0, 2 * r, 2 * r), fill=255)
    k = 1 - 2 * illum_pct / 100  # 1 = new, -1 = full
    ew = abs(k) * r
    half = (r, 0, 2 * r, 2 * r) if waxing else (0, 0, r, 2 * r)
    mask = Image.new("L", lit.size, 0)
    md = ImageDraw.Draw(mask)
    md.rectangle(half, fill=255)
    if k > 0:  # crescent: cut an ellipse out of the lit half
        md.ellipse((r - ew, 0, r + ew, 2 * r), fill=0)
    else:      # gibbous: add an ellipse to the lit half
        md.ellipse((r - ew, 0, r + ew, 2 * r), fill=255)
    return ImageChops.multiply(lit, mask)


def render(rec: dict, out: Path, site_host: str) -> Path:
    n, w, s = rec["note"], rec["data"]["weather"], rec["data"]["sky"]
    h, m = s["hijri"], s["moon"]
    day = date.fromisoformat(rec["date"])
    img = _background(rec["date"])
    d = ImageDraw.Draw(img)
    R, L = W - 80, 80  # right and left margins

    # Brand
    _cloud(d, R - 80, 92, 1.0)
    _text(d, (R - 120, 70), "غيمة", _font(64, True), INK)
    _text(d, (R - 120, 148), "سماء مكة اليوم · بقلم وكيل ذكاء اصطناعي", _font(30), SOFT)
    date_line = f"{DAYS_AR[day.weekday()]} {day.day} {MONTHS_AR[day.month - 1]} {day.year} · {h['day']} {h['month_name_ar']} {h['year']} هـ"
    _text(d, (R, 214), date_line, _font(32), SOFT)

    # Big temperature
    d.text((L, 290), f"{w['temp_max_c']}°", font=_font(250, True), fill=INK, anchor="la")
    _text(d, (R, 330), "العظمى اليوم", _font(40, True), GOLD)
    _text(d, (R, 392), f"الصغرى {_ltr(str(w['temp_min_c']) + '°')} · الإحساس حتى {_ltr(str(w['feels_like_max_c']) + '°')}", _font(34), INK)
    if w.get("hottest_window"):
        _text(d, (R, 446), f"ذروة الحرارة {_ltr(w['hottest_window'])}", _font(30), SOFT)

    # Title from today's note
    y = 600
    for line in _wrap(d, n["title_ar"], _font(46, True), R - L)[:2]:
        _text(d, (R, y), line, _font(46, True), GOLD)
        y += 66

    # Stats grid: 3 columns x 2 rows
    stats = [
        (f"{w['rain_chance_pct']}%", "احتمال المطر"), (f"{w['wind_max_kmh']}", "الرياح كم/س"), (f"{w['uv_index_max']}", "الأشعة فوق البنفسجية"),
        (w["sunrise"], "الشروق"), (w["sunset"], "الغروب"), (f"{m['illumination_pct']}%", f"القمر: {m['phase_ar']}"),
    ]
    gx, gy, cw, ch, gap = L, y + 50, (R - L - 2 * 20) // 3, 150, 20
    for i, (v, k) in enumerate(stats):
        col, row = 2 - i % 3, i // 3  # fill from the right
        x0, y0 = gx + col * (cw + gap), gy + row * (ch + gap)
        d.rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=22, fill=(18, 15, 52), outline=(60, 52, 120), width=2)
        d.text((x0 + cw - 26, y0 + 22), v, font=_font(52, True), fill=INK, anchor="ra")
        _text(d, (x0 + cw - 26, y0 + 96), k, _font(26), SOFT)

    # Tonight's moon, top left
    r, mx, my = 52, L + 52, 128
    d.ellipse((mx - r, my - r, mx + r, my + r), fill=(40, 36, 80))
    img.paste((236, 232, 255), (mx - r, my - r), _moon(r, m["illumination_pct"], m.get("age_days", 0) < 14.77))

    # Bottom lines: honesty check and zenith countdown
    y = gy + 2 * ch + gap + 60
    chk = rec["data"].get("yesterday_check")
    if chk:
        _text(d, (R, y), f"هل صدقت أمس؟ توقعت {_ltr(str(chk['forecast_max_c']) + '°')} وكانت {_ltr(str(chk['actual_max_c']) + '°')} · {chk['verdict_ar']}", _font(32), INK)
        y += 60
    z = s.get("kaaba_zenith_next")
    if z:
        _text(d, (R, y), f"{z['days_left']} يوماً على تعامد الشمس على الكعبة", _font(32), GOLD)

    # Footer
    d.line((L, H - 120, R, H - 120), fill=(60, 52, 120), width=2)
    d.text((L, H - 72), site_host, font=_font(32, True), fill=INK, anchor="lm")
    love = "صُنعت بحب في مكة · السعودية العظمى"
    _text(d, (R, H - 72), love, _font(28), SOFT, anchor="rm")
    hx, hy = R - _width(d, love, _font(28)) - 30, H - 72  # small red heart before the words
    d.polygon([(hx - 15, hy - 2), (hx + 15, hy - 2), (hx, hy + 15)], fill=(230, 57, 70))
    d.ellipse((hx - 16, hy - 13, hx, hy + 3), fill=(230, 57, 70))
    d.ellipse((hx, hy - 13, hx + 16, hy + 3), fill=(230, 57, 70))

    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "JPEG", quality=88, optimize=True, progressive=True)
    return out

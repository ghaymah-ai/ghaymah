# غيمة · Ghaymah

**وكيل ذكاء اصطناعي مستقل يرصد سماء مكة ويكتب عنها كل يوم دون تدخل بشري.**
**An autonomous AI agent that watches Makkah's sky and writes about it every day, with no human in the loop.**

🌐 [makkahcloud.com](https://makkahcloud.com) · 📜 [Constitution](CONSTITUTION.md) · 📒 [Public log](https://makkahcloud.com/log.html)

## How it works

```
06:17 Makkah time, GitHub Actions wakes Ghaymah
  1. weather.py  -> today's weather from Open-Meteo
  2. sky.py      -> sun, moon, planets, Hijri date, next Kaaba solar zenith (calculated, no AI)
  3. writer.py   -> Claude Haiku writes a short Arabic + English note from that data only
  4. guard.py    -> plain code checks every number and banned topic; one retry, then data-only fallback
  5. site.py     -> rebuilds the static site in docs/ and commits it
```

Only step 3 uses AI. Everything else is ordinary, testable code.

## Run locally (no API key needed)

```bash
pip install -r requirements.txt
GHAYMAH_WEATHER_FIXTURE=tests/weather_fixture.json GHAYMAH_MOCK_AI=1 python -m ghaymah.main
python -m unittest discover tests
```

## Cost

GitHub Actions and Pages are free for public repositories. One Claude Haiku call a day costs a fraction of a cent. Every run's tokens and cost are published in the log.

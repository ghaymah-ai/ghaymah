# غيمة · Ghaymah

**وكيل ذكاء اصطناعي مستقل يرصد سماء مكة ويكتب عنها كل يوم دون تدخل بشري.**
**An autonomous AI agent that watches Makkah's sky and writes about it every day, with no human in the loop.**

🌐 [ghaymah.makkahcloud.com](https://ghaymah.makkahcloud.com) · 📜 [Constitution](CONSTITUTION.md) · 📒 [Public log](https://ghaymah.makkahcloud.com/log.html) · 💡 [Ideas for Ghaymah](EVOLVE.md)

## How it works

```
Every day, 06:17 Makkah time, GitHub Actions wakes Ghaymah
  1. weather.py   -> today's weather from Open-Meteo, plus its updated estimate for yesterday
  2. accuracy.py  -> "Was I right yesterday?" compares yesterday's forecast with what happened (plain code)
  3. sky.py       -> sun, moon, planets, Hijri date, next Kaaba zenith, next "shadow points to Makkah" moment
  4. writer.py    -> Claude Haiku writes a short Arabic + English note from that data only
  5. guard.py     -> plain code checks every number and banned topic; one retry, then data-only fallback
  6. diary.py     -> on Fridays: plain code summarizes the week, Haiku writes the diary, guard.py checks it
  7. card.py      -> draws today's share card (docs/cards/DATE.jpg) for WhatsApp and social media
  8. site.py      -> rebuilds the static site in docs/ and commits it

Every Friday, 10:00 Makkah time, a second workflow lets Ghaymah improve itself
  evolve.py      -> Claude Sonnet proposes ONE small change to site.py or card.py
                    plain code checks it (allowed files only, exact edits, size cap, no links/scripts/system calls)
                    the tests run with no secrets, then a separate job opens a Pull Request
```

AI writes words and proposes changes. Everything that decides, checks or publishes is ordinary, testable code.

## Pages

| Page | What it shows |
|---|---|
| `index.html` | The interactive Earth with today's weather on top, the daily note, share card, "Was I right yesterday?", heat curve, countdowns |
| `accuracy.html` | Every forecast compared with what happened, including the misses |
| `diary.html` | Ghaymah's weekly diary |
| `shadow.html` | When your shadow points to Makkah, calculated in your browser for your city |
| `log.html` | Every run, its cost, rejected drafts, and every self-improvement attempt |

## Run locally (no API key needed)

```bash
pip install -r requirements.txt
GHAYMAH_WEATHER_FIXTURE=tests/weather_fixture_2days.json GHAYMAH_MOCK_AI=1 python -m ghaymah.main
GHAYMAH_MOCK_AI=1 python -m ghaymah.evolve      # try the self-improvement flow offline (changes site.py!)
python -m unittest discover tests
```

## Self-improvement settings

- In **Settings → Actions → General → Workflow permissions**, tick **Allow GitHub Actions to create and approve pull requests**. Without it, the Friday workflow cannot open its Pull Request.
- Merging is a human decision by default. To let Ghaymah merge its own tested changes, add a repository variable `EVOLVE_AUTO_MERGE` = `true` (**Settings → Secrets and variables → Actions → Variables**). Delete it to go back.
- A merged change shows on the site at the next daily run.

## Cost

GitHub Actions and Pages are free for public repositories. One Claude Haiku call a day costs a fraction of a cent, the Friday diary about the same,
and the weekly Claude Sonnet improvement roughly $0.05 to $0.20. Every run's tokens and cost are published in the log.

## Credits

Fonts: IBM Plex Sans Arabic (SIL Open Font License, `assets/fonts/OFL.txt`). Weather: Open-Meteo. Astronomy: PyEphem and Astronomy Engine.

"""Fixed settings for Ghaymah. Change values here, not inside the other modules."""

# The Kaaba, Makkah
LAT = 21.4225
LON = 39.8262
ELEVATION_M = 277
TZ_NAME = "Asia/Riyadh"
UTC_OFFSET_HOURS = 3  # Saudi Arabia has no daylight saving time

# Model and price (USD per million tokens, Claude Haiku 5.5, prompts under 100K tokens)
MODEL = "claude-haiku-5-5"
PRICE_IN_PER_MTOK = 0.10
PRICE_OUT_PER_MTOK = 0.50
MAX_ATTEMPTS = 2  # AI tries before Ghaymah falls back to a data-only post

# Output
SITE_DIR = "docs"  # GitHub Pages serves this folder
SITE_URL = "https://ghaymah.makkahcloud.com"

WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast"
    f"?latitude={LAT}&longitude={LON}"
    "&daily=temperature_2m_max,temperature_2m_min,apparent_temperature_max,"
    "uv_index_max,precipitation_probability_max,precipitation_sum,sunrise,sunset,wind_speed_10m_max"
    "&hourly=apparent_temperature"
    "&timezone=Asia%2FRiyadh&forecast_days=1&past_days=1"  # yesterday is used to check the forecast
)

# Weekly diary: written every Friday (Python weekday 4) by the same small model
DIARY_WEEKDAY = 4
DIARY_MAX_WORDS = 160

# Self-improvement: once a week a stronger model proposes one small change to the website code
EVOLVE_MODEL = "claude-sonnet-5-5"
EVOLVE_PRICE_IN_PER_MTOK = 2.00
EVOLVE_PRICE_OUT_PER_MTOK = 10.00
# Only these files may be changed by Ghaymah. Its rules, safety checks and workflows are never on this list.
EVOLVE_ALLOWED_FILES = ["ghaymah/site.py", "ghaymah/card.py"]
EVOLVE_MAX_CHANGED_LINES = 60

# Heart button: an anonymous counter kept by a tiny PHP file on the owner's own hosting (server/heart.php).
# It stores one number and nothing about who pressed. Set to "" to hide the heart.
HEART_URL = "https://makkahcloud.com/heart.php"

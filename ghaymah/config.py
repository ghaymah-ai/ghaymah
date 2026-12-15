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
SITE_URL = "https://makkahcloud.com"

WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast"
    f"?latitude={LAT}&longitude={LON}"
    "&daily=temperature_2m_max,temperature_2m_min,apparent_temperature_max,"
    "uv_index_max,precipitation_probability_max,sunrise,sunset,wind_speed_10m_max"
    "&hourly=apparent_temperature"
    "&timezone=Asia%2FRiyadh&forecast_days=1"
)

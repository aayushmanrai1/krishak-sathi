"""DEMO price generator. Standard library only.

These prices are INVENTED for demonstrations. They are stored with source 'demo_seed' and the API
warns whenever they are present. They start from the real Kalimati prices of 2083-08-04 and wander
up and down for the 32 days before it. Remove them with:  python -m app.scripts.seed_demo_prices --remove

Dates: only days 1-29 of each Nepali month are used, because every month has at least 29 days.
(Nepali month lengths vary, and this project has no calendar converter yet.)
"""
import math
import random

DEMO_SOURCE = "demo_seed"

# Oldest first. 29 days of Kartik (month 7) + 3 days of Mangsir (month 8), ending the day before the real data.
DEMO_DATES = [f"2083-07-{d:02d}" for d in range(1, 30)] + [f"2083-08-{d:02d}" for d in range(1, 4)]

# (item name in Nepali, crop group, unit, today's min, today's max)  -- based on the real page of 2083-08-04
DEMO_ITEMS = [
    ("गोलभेडा ठूलो(नेपाली)", "tomato", "kg", 60, 70),
    ("गोलभेडा सानो(लोकल)", "tomato", "kg", 10, 20),
    ("गोलभेडा सानो(टनेल)", "tomato", "kg", 35, 55),
    ("गोलभेडा सानो(तराई)", "tomato", "kg", 35, 50),
    ("आलु रातो(लाम्चो)", "potato", "kg", 45, 50),
    ("रातो आलु(गोलो)", "potato", "kg", 45, 50),
    ("आलु रातो(भारतीय)", "potato", "kg", 30, 35),
    ("आलु सेतो", "potato", "kg", 28, 35),
    ("काउली स्थानिय", "cauliflower", "kg", 25, 35),
    ("काउली तराई", "cauliflower", "kg", 20, 30),
    ("बन्दा(लोकल)", "cabbage", "kg", 20, 30),
    ("हरियो सिमी (डेमो)", "green_beans", "kg", 60, 80),
]


def make_series(base_min: float, base_max: float, n: int, seed: str, amplitude: float = 0.14) -> list[tuple[float, float, float]]:
    """n days of (min, max, avg), oldest first, ending close to the given base prices."""
    rng = random.Random(seed)
    phase = rng.uniform(0, 2 * math.pi)
    drift = rng.uniform(-0.12, 0.12)  # how far off the start is from today's price
    rows = []
    for i in range(n):
        progress = i / (n - 1) if n > 1 else 1.0
        wave = amplitude * math.sin(1.5 * 2 * math.pi * progress + phase) * (0.35 + 0.65 * (1 - progress))
        factor = 1 + wave + drift * (1 - progress) + rng.uniform(-0.03, 0.03)
        low = max(1, round(base_min * factor))
        high = max(low, round(base_max * factor))
        rows.append((float(low), float(high), round((low + high) / 2, 1)))
    return rows


def build_demo_rows() -> list[dict]:
    """Every demo price as a dict ready to save."""
    rows = []
    for name, crop, unit, lo, hi in DEMO_ITEMS:
        series = make_series(lo, hi, len(DEMO_DATES), seed=f"krishak-demo-{name}")
        for date_bs, (pmin, pmax, pavg) in zip(DEMO_DATES, series):
            rows.append(
                {"name_ne": name, "crop_group": crop, "unit": unit, "price_min": pmin, "price_max": pmax,
                 "price_avg": pavg, "price_date_bs": date_bs}
            )
    return rows

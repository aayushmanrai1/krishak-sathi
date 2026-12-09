"""Settings read from environment variables or the 1_backend_server/.env file (never commit .env)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # MongoDB Atlas connection string (or mongodb://localhost:27017 for a local database)
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "krishak_sathi"

    # Secret used to sign login tokens. Must be a long random text (32+ characters). Keep private.
    jwt_secret: str = ""
    # How long a login stays valid, in minutes (default 7 days).
    access_token_minutes: int = 10080

    # Where the collector reads prices from (public Kalimati page)
    kalimati_url: str = "https://kalimatimarket.gov.np"
    collector_contact: str = ""  # your email, sent in the User-Agent so Kalimati can reach you

    # Prices older than this are flagged as stale in the API
    stale_after_hours: int = 48
    # Read today's Kalimati prices automatically every N hours while the server runs (0 = off, the default,
    # so tests never touch the internet). start_krishak.sh and phone_test.sh turn it on with 6.
    price_collect_every_hours: float = 0
    # The Kalimati price agent (app/kalimati/agent.py, Proposed 3 Dec 2026): checks every hour in the morning until
    # today's list is in, then every 6 hours, and fills days missed while the backend was off. When true it replaces
    # PRICE_COLLECT_EVERY_HOURS. Default false, so tests never touch the internet.
    price_agent: bool = False

    # Folder of the Flutter web build to serve at "/" next to the API (empty = off, the default). phone_test.sh sets it
    # for the https phone link, so the app and the API share one address and the phone accepts one certificate.
    serve_web_dir: str = ""

    # Farming zones for the Guide (metres above sea level). Defaults follow the Koshi Province Agriculture Diary 2083
    # (printed page 101); confirm with your agriculture office. Below TERAI_MAX = Terai/besi, below MID_MAX = mid-hills.
    zone_terai_max_m: int = 800
    zone_mid_max_m: int = 1800
    # Height of a farm from its location (free Open-Meteo service, no key). The location is rounded to about 1 km
    # before it is sent. Set to false to switch the lookup off (farmers then choose their zone).
    elevation_lookup: bool = True
    elevation_url: str = "https://api.open-meteo.com/v1/elevation"

    # How one-time codes for PHONE numbers are delivered (see app/notify.py):
    # "console" (written to the backend log, for development), "sparrow" or "aakash" (SMS, NOT yet tried).
    otp_delivery: str = "console"
    sms_token: str = ""
    sms_sender: str = ""
    sms_url: str = ""  # optional: replaces the SMS provider's default address
    # Email codes use SMTP. Leave smtp_host empty to write codes to the backend log instead.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_from_name: str = "Krishak Sathi"  # the sender name people see in their inbox
    # Ask for an emailed code at every login, after the right password (2-step login). Off since 3 Dec 2026 at the
    # student's request (it annoyed users); the code is still needed at sign-up, forgot password and change number.
    login_email_code: bool = False

    # Comma-separated browser origins allowed to call the API (only needed for a web admin page)
    cors_origins: str = ""

    # Your own OSRM road-distance server. Empty = the free public demo server (light use only), see app/routing.py.
    osrm_url: str = ""

    # Calls inside the app (Proposed, 3-4 Dec 2026; app/call_rules.py). Empty = no outside helpers: calls then usually
    # connect only when both phones are on the same Wi-Fi. Comma-separated STUN addresses (e.g. stun:stun.example.org:3478)
    # help phones on different networks find each other; a TURN relay server (address, user name, password) is needed
    # for most mobile-data calls. None is set up yet.
    call_stun_urls: str = ""
    call_turn_url: str = ""
    call_turn_username: str = ""
    call_turn_password: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()

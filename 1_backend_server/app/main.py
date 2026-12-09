"""Krishak Sathi API (FastAPI). Start with:  uvicorn app.main:app --reload"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import ensure_indexes, get_client, get_db
from app.extras_indexes import ensure_extras_indexes
from app.order_indexes import ensure_order_indexes
from app.routers import admin, auth, complaints, crop_problems, extras, guidance, input_orders, map_view, offers, otp as otp_routes, listings, nearby, notifications, orders, payments, photos, price_dashboard, price_picks, prices, ratings, scan, shops
from app.routers import messages  # messages on an order (Proposed, 3 Dec 2026)
from app.routers import calls  # calls inside the app (Proposed, 3-4 Dec 2026)
from app.routers import avatars  # profile pictures (Proposed, 4 Dec 2026)

log = logging.getLogger("krishak_sathi")
VERSION = "0.1.0"


class UTF8JSONResponse(JSONResponse):
    """Declare UTF-8 so browsers show Nepali (Devanagari) text correctly."""

    media_type = "application/json; charset=utf-8"


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ensure_indexes(get_db())
    except Exception as error:  # the server should still start; /health/db will show the problem
        log.warning("Could not prepare database indexes: %s", error)
    try:
        ensure_order_indexes(get_db())
    except Exception as error:
        log.warning("Could not prepare order/payment indexes: %s", error)
    try:
        ensure_extras_indexes(get_db())
    except Exception as error:
        log.warning("Could not prepare crop-report/guide/input-shop indexes: %s", error)
    collector = None
    hours = get_settings().price_collect_every_hours
    if get_settings().price_agent:  # the agent replaces the old loop; never both (no double requests)
        collector = asyncio.create_task(_run_price_agent_forever())
    elif hours > 0:
        collector = asyncio.create_task(_collect_prices_forever(hours))
    yield
    if collector is not None:
        collector.cancel()


async def _collect_prices_forever(hours: float) -> None:
    """Reads today's Kalimati price list soon after start-up and then every [hours] hours (one request each
    time). Turned on by PRICE_COLLECT_EVERY_HOURS (start_krishak.sh and phone_test.sh set 6). Added 25 Nov 2026.
    A failure only writes a warning; the old prices stay."""
    from app.kalimati import collector

    await asyncio.sleep(20)
    while True:
        try:
            saved = await asyncio.to_thread(collector.run)
            log.info("Price collector: %d Kalimati prices saved", saved)
        except Exception as error:
            log.warning("Price collector could not read Kalimati today (old prices stay): %s: %s", type(error).__name__, error)
        await asyncio.sleep(hours * 3600)


async def _run_price_agent_forever() -> None:
    """The Kalimati price agent (app/kalimati/agent.py), turned on by PRICE_AGENT=true. Added 3 Dec 2026 (Proposed).
    Each turn makes one visit (plus missed days, 20 s apart) and says how long to wait. A failure only writes a warning;
    the old prices stay."""
    from app.kalimati import agent

    await asyncio.sleep(20)
    while True:
        wait = 30 * 60.0
        try:
            wait = await asyncio.to_thread(agent.run_one_turn)
        except Exception as error:
            log.warning("Price agent turn failed (old prices stay): %s: %s", type(error).__name__, error)
        log.info("Price agent: next visit in %.0f minutes", wait / 60)
        await asyncio.sleep(wait)


app = FastAPI(
    title="Krishak Sathi API",
    version=VERSION,
    lifespan=lifespan,
    default_response_class=UTF8JSONResponse,
)

origins = [o.strip() for o in get_settings().cors_origins.split(",") if o.strip()]
if origins:
    app.add_middleware(
        CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"], allow_headers=["*"]
    )

app.include_router(auth.router)
app.include_router(otp_routes.router)
app.include_router(admin.router)
app.include_router(listings.router)
app.include_router(photos.router)
app.include_router(notifications.router)
app.include_router(scan.router)
app.include_router(orders.router)
app.include_router(offers.router)  # price offers / bargaining (Proposed, 3 Dec 2026)
app.include_router(complaints.router)  # reports about a person or listing (Proposed, 3 Dec 2026)
app.include_router(messages.router)  # messages on an order, ready-made or typed (Proposed, 3 Dec 2026)
app.include_router(calls.router)  # calls inside the app, WebRTC set-up only (Proposed, 3-4 Dec 2026)
app.include_router(avatars.router)  # profile pictures: ready-made or own photo (Proposed, 4 Dec 2026)
app.include_router(shops.router)
app.include_router(nearby.router)
app.include_router(payments.router)
app.include_router(ratings.router)
app.include_router(prices.router)
app.include_router(price_dashboard.router)
app.include_router(price_picks.router)  # own main crops on the price dashboard (Proposed, 3 Dec 2026)
app.include_router(extras.router)
app.include_router(input_orders.router)
app.include_router(guidance.router)
app.include_router(crop_problems.router)
app.include_router(map_view.router)


@app.middleware("http")
async def safe_headers(request, call_next):
    """Browsers must not guess file types or keep private answers (login, profile, codes) in their cache."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "krishak-sathi-api", "version": VERSION}


@app.get("/health/db", tags=["health"])
def health_db():
    try:
        get_client().admin.command("ping")
    except Exception as error:
        raise HTTPException(status_code=503, detail=f"Database not reachable: {type(error).__name__}")
    return {"status": "ok", "database": "reachable"}


# The phone test link over https (phone_test.sh): the same server also hands out the Flutter web app, so the page and
# the API have one address. Added last, so every /api and /health route above wins over a file of the same name.
if get_settings().serve_web_dir:
    from pathlib import Path

    from fastapi.staticfiles import StaticFiles

    class _FreshFiles(StaticFiles):
        # Phones kept an old copy of the app after a rebuild (26 Nov 2026); "no-cache" makes the browser ask every
        # time whether the file changed (a quick "not modified" answer when it did not).
        async def get_response(self, path, scope):
            response = await super().get_response(path, scope)
            response.headers["Cache-Control"] = "no-cache"
            return response

    _web = Path(get_settings().serve_web_dir)
    if (_web / "index.html").is_file():
        app.mount("/", _FreshFiles(directory=_web, html=True), name="web")
    else:
        logging.getLogger(__name__).warning("SERVE_WEB_DIR has no index.html: %s (run flutter build web)", _web)

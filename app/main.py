"""ScoreStreamLive application entrypoint."""

import logging
import time
import uuid
from contextlib import asynccontextmanager

import socketio
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.auth import router as auth_router
from app.api.billing_webhooks import router as billing_webhooks_router
from app.api.billing_management import router as billing_management_router
from app.api.clubs import router as clubs_router
from app.api.club_admin import router as club_admin_router
from app.api.club_branding import router as club_branding_router
from app.api.control import router as control_router
from app.api.entitlements import router as entitlements_router
from app.api.game_clock import router as game_clock_router
from app.api.futsal_clock import router as futsal_clock_router
from app.api.bowling import router as bowling_router
from app.web.bowling_b02 import router as bowling_b02_router
from app.api.futsal_rules import router as futsal_rules_router
from app.api.game_lifecycle import router as game_lifecycle_router
from app.api.game_sponsors import router as game_sponsors_router
from app.api.game_sponsor_presentation import router as game_sponsor_presentation_router
from app.api.sponsor_reports import router as sponsor_reports_router
from app.api.game_intro import router as game_intro_router
from app.api.broadcast_artwork import router as broadcast_artwork_router
from app.api.game_thank_you import router as game_thank_you_router
from app.api.game_advertisement import router as game_advertisement_router
from app.api.game_broadcast_presentation import router as game_broadcast_presentation_router
from app.api.game_announcements import router as game_announcements_router
from app.api.game_halftime_slideshow import router as game_halftime_slideshow_router
from app.api.games import router as games_router
from app.api.invitations import router as invitations_router
from app.api.players import router as players_router
from app.api.public_summary import router as public_summary_router
from app.api.scoring_events import router as scoring_events_router
from app.api.support import router as support_router
from app.api.sponsors import router as sponsors_router
from app.api.public_signup import router as public_signup_router
from app.api.public_checkout import router as public_checkout_router
from app.api.team_logos import router as team_logos_router
from app.api.teams import router as teams_router
from app.auth.security import enforce_production_security_settings
from app.config import settings
from app.database import check_database_connection, engine, get_safe_database_url
from app.logging_config import configure_logging, reset_request_id, set_request_id
from app.services.team_logo_storage import ensure_storage_dir
from app.services.club_branding_storage import ensure_storage_dir as ensure_club_branding_storage_dir
from app.services.sponsor_artwork_storage import ensure_storage_dir as ensure_sponsor_artwork_storage_dir
from app.services.game_intro_artwork_storage import ensure_storage_dir as ensure_game_intro_storage_dir
from app.sockets import sio
from app.web.auth import router as auth_web_router
from app.web.account import router as account_web_router
from app.web.billing import router as billing_web_router
from app.web.branding import router as branding_web_router
from app.web.sponsors import router as sponsors_web_router
from app.web.activation import router as activation_web_router
from app.web.account_activation import router as account_activation_web_router
from app.web.password_recovery import router as password_recovery_web_router
from app.web.games import router as games_web_router
from app.web.sport_routes_m21ga import router as sport_routes_m21ga_router
from app.web.futsal_clock import router as futsal_clock_web_router
from app.web.futsal_controls import router as futsal_controls_web_router
from app.web.futsal_overlay import router as futsal_overlay_web_router
from app.web.game_setup import router as game_setup_web_router
from app.web.game_detail import router as game_detail_web_router
from app.web.stream import router as stream_web_router
from app.web.scoreboard import router as scoreboard_web_router
from app.web.teams import router as teams_web_router
from app.web.signup import router as signup_web_router
from app.web.checkout import router as checkout_web_router

configure_logging(settings.LOG_LEVEL)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger = logging.getLogger("app")
    enforce_production_security_settings()
    logger.info(
        "CONFIG DIAGNOSTIC — env=%s host=%s port=%s name=%s user=%s password_set=%s url=%s",
        settings.APP_ENV,
        settings.DB_HOST,
        settings.DB_PORT,
        settings.DB_NAME,
        settings.DB_USER,
        bool(settings.DB_PASSWORD and settings.DB_PASSWORD != "change-me"),
        get_safe_database_url(),
        extra={"event": "config.diagnostic"},
    )
    logger.info(
        "Application startup — env=%s version=%s release=%s",
        settings.APP_ENV,
        settings.APP_VERSION,
        settings.APP_RELEASE,
        extra={
            "event": "application.startup",
            "environment": settings.APP_ENV,
            "version": settings.APP_VERSION,
            "release": settings.APP_RELEASE,
        },
    )

    logo_dir = ensure_storage_dir()
    logger.info(
        "Team logo storage ready — path=%s max_bytes=%s",
        logo_dir,
        settings.TEAM_LOGO_MAX_BYTES,
        extra={"event": "team_logo.storage.ready"},
    )

    branding_dir = ensure_club_branding_storage_dir()
    logger.info(
        "Club branding storage ready — path=%s max_bytes=%s",
        branding_dir,
        settings.CLUB_BRANDING_MAX_BYTES,
        extra={"event": "club_branding.storage.ready"},
    )

    intro_dir = ensure_game_intro_storage_dir()
    logger.info("Game intro storage ready — path=%s max_bytes=%s", intro_dir, settings.GAME_INTRO_MAX_BYTES, extra={"event":"game_intro.storage.ready"})

    sponsor_dir = ensure_sponsor_artwork_storage_dir()
    logger.info("Sponsor artwork storage ready — path=%s max_bytes=%s", sponsor_dir, settings.SPONSOR_ARTWORK_MAX_BYTES, extra={"event":"sponsor_artwork.storage.ready"})

    db_ready = await check_database_connection()
    if db_ready:
        logger.info(
            "Database connection established",
            extra={"event": "database.connection.success"},
        )
    else:
        logger.warning(
            "Database is not ready at startup; application will continue",
            extra={"event": "database.startup.not_ready"},
        )

    yield

    await engine.dispose()
    logger.info(
        "Application shutdown",
        extra={"event": "application.shutdown"},
    )


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth_router)
app.include_router(billing_webhooks_router)
app.include_router(billing_management_router)
app.include_router(clubs_router)
app.include_router(club_admin_router)
app.include_router(club_branding_router)
app.include_router(game_lifecycle_router)
app.include_router(game_sponsors_router)
app.include_router(game_sponsor_presentation_router)
app.include_router(sponsor_reports_router)
app.include_router(game_intro_router)
app.include_router(broadcast_artwork_router)
app.include_router(game_thank_you_router)
app.include_router(game_advertisement_router)
app.include_router(game_broadcast_presentation_router)
app.include_router(game_announcements_router)
app.include_router(game_halftime_slideshow_router)
app.include_router(game_clock_router)
app.include_router(futsal_clock_router)
app.include_router(bowling_router)
from app.web.bowling_b03 import router as bowling_b03_router
app.include_router(bowling_b02_router)
app.include_router(bowling_b03_router)
from app.web.bowling_tournaments import router as bowling_tournaments_router
app.include_router(bowling_tournaments_router)
app.include_router(futsal_rules_router)
app.include_router(scoring_events_router)
app.include_router(games_router)
app.include_router(invitations_router)
app.include_router(players_router)
app.include_router(public_summary_router)
app.include_router(teams_router)
app.include_router(team_logos_router)
app.include_router(control_router)
app.include_router(entitlements_router)
app.include_router(support_router)
app.include_router(sponsors_router)
app.include_router(public_signup_router)
app.include_router(public_checkout_router)
app.include_router(auth_web_router)
app.include_router(account_web_router)
app.include_router(billing_web_router)
app.include_router(branding_web_router)
app.include_router(sponsors_web_router)
app.include_router(activation_web_router)
app.include_router(account_activation_web_router)
app.include_router(password_recovery_web_router)
app.include_router(games_web_router)
app.include_router(sport_routes_m21ga_router)
app.include_router(futsal_clock_web_router)
app.include_router(futsal_controls_web_router)
app.include_router(futsal_overlay_web_router)
app.include_router(game_setup_web_router)
app.include_router(game_detail_web_router)
app.include_router(stream_web_router)
app.include_router(scoreboard_web_router)
app.include_router(teams_web_router)
app.include_router(signup_web_router)
app.include_router(checkout_web_router)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())
    context_token = set_request_id(request_id)
    start_time = time.perf_counter()
    logger = logging.getLogger("app")

    try:
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start_time) * 1000

        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-Request-ID"] = request_id
        response.headers["X-ScoreStreamLive-Release"] = settings.APP_RELEASE

        logger.info(
            "HTTP request",
            extra={
                "event": "http.request",
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
                "release": settings.APP_RELEASE,
            },
        )
        return response
    except Exception:
        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.exception(
            "Unhandled HTTP request exception",
            extra={
                "event": "http.request.exception",
                "method": request.method,
                "path": request.url.path,
                "duration_ms": round(duration_ms, 2),
                "release": settings.APP_RELEASE,
            },
        )
        raise
    finally:
        reset_request_id(context_token)


@app.get("/client")
async def client_page():
    return FileResponse("static/technical-client.html")


@app.api_route("/", methods=["GET", "HEAD"])
async def root():
    return FileResponse("static/index.html")


@app.api_route("/health/live", methods=["GET", "HEAD"])
async def health_live():
    return {"status": "ok"}


@app.api_route("/health/ready", methods=["GET", "HEAD"])
async def health_ready():
    db_ready = await check_database_connection()
    if db_ready:
        return {"status": "ready"}

    return JSONResponse(
        status_code=503,
        content={"status": "not ready"},
    )


@app.api_route("/info", methods=["GET", "HEAD"])
async def info():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "release": settings.APP_RELEASE,
        "environment": settings.APP_ENV,
    }


if settings.APP_ENV == "production":
    sio.handlers.get("/", {}).pop("test:broadcast", None)

socket_app = socketio.ASGIApp(sio, other_asgi_app=app)

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_NAME, APP_VERSION
from app.database import create_tables
from app.routers import health, flags, configs


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────
    create_tables()
    print(f"\n✅  {APP_NAME} v{APP_VERSION} is running")
    print("📄  Docs  → http://localhost:8000/docs")
    print("❤️   Health → http://localhost:8000/health\n")
    yield
    # ── Shutdown ─────────────────────────────────────────────────
    print("\n👋  Server shutting down gracefully")


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=(
        "Self-hosted feature flag and remote configuration engine. "
        "A lightweight DIY alternative to LaunchDarkly / Firebase Remote Config."
    ),
    lifespan=lifespan,
)

# Allow all origins in development; tighten in production via env var
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(health.router)
app.include_router(flags.router)
app.include_router(configs.router)


@app.get("/", include_in_schema=False)
def root():
    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "docs": "/docs",
        "health": "/health",
    }
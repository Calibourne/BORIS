from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db.session import Base, engine

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup if using SQLite (dev mode)
    # In production, Alembic handles migrations
    if settings.database_url.startswith("sqlite"):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="BORIS Web — collaborative ethological video annotation",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers — imported here to avoid circular imports
from app.api.v1 import auth, projects, observations, events, export, analysis, media  # noqa: E402
from app.api.ws import observation as ws_observation  # noqa: E402

app.include_router(auth.router, prefix=settings.api_v1_prefix + "/auth", tags=["auth"])
app.include_router(projects.router, prefix=settings.api_v1_prefix + "/projects", tags=["projects"])
app.include_router(observations.router, prefix=settings.api_v1_prefix, tags=["observations"])
app.include_router(events.router, prefix=settings.api_v1_prefix, tags=["events"])
app.include_router(export.router, prefix=settings.api_v1_prefix + "/export", tags=["export"])
app.include_router(analysis.router, prefix=settings.api_v1_prefix + "/analysis", tags=["analysis"])
app.include_router(media.router, prefix=settings.api_v1_prefix + "/media", tags=["media"])
app.include_router(ws_observation.router, prefix="/ws", tags=["websocket"])


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "app": settings.app_name}

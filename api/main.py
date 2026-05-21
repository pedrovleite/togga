from contextlib import asynccontextmanager
from typing import AsyncGenerator

import meilisearch
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from db.connection import create_pool, close_pool
from db.redis import create_redis, close_redis
from routers import admin, admin_tc_backfill, auth, search, acordaos, processos, tribunais, descritores, relatores, payments, stats, alertas as alertas_public
from routers.pro import saved, notes, collections, alertas


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # Startup
    app.state.db = await create_pool()
    app.state.redis = await create_redis()
    app.state.meili = meilisearch.Client(
        settings.meilisearch_url,
        settings.meili_master_key or None,
    )
    yield
    # Shutdown
    await close_pool(app.state.db)
    await close_redis(app.state.redis)


app = FastAPI(
    title="Togga API",
    description="API para pesquisa de jurisprudência portuguesa",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
allowed_origins = [settings.frontend_url]
if settings.environment == "development":
    allowed_origins.append("http://localhost:3000")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(search.router, prefix="", tags=["search"])
app.include_router(acordaos.router, prefix="/acordaos", tags=["acordaos"])
app.include_router(processos.router, prefix="/processos", tags=["processos"])
app.include_router(tribunais.router, prefix="/tribunais", tags=["tribunais"])
app.include_router(descritores.router, prefix="/descritores", tags=["descritores"])
app.include_router(relatores.router, prefix="/relatores", tags=["relatores"])
app.include_router(payments.router, prefix="/payments", tags=["payments"])
app.include_router(stats.router, prefix="/stats", tags=["stats"])
app.include_router(admin.router, prefix="/admin", tags=["admin"])
app.include_router(admin_tc_backfill.router, prefix="/admin", tags=["admin"])
app.include_router(saved.router, prefix="/pro/saved", tags=["pro"])
app.include_router(notes.router, prefix="/pro/notes", tags=["pro"])
app.include_router(collections.router, prefix="/pro/collections", tags=["pro"])
app.include_router(alertas.router, prefix="/pro/alertas", tags=["pro"])
app.include_router(alertas_public.router, prefix="/alertas", tags=["alertas"])


@app.get("/")
async def root():
    return {"name": "Togga API", "version": "1.0.0"}


@app.get("/config")
async def public_config():
    """Public flags consumed by the frontend (no secrets)."""
    return {"beta_mode": settings.beta_mode}

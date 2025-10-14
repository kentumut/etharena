from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)


from .api import routers
from .config import app_settings
from .db.qdrant import initialize as initialize_db, close as close_db
from .db.pg import init_pg_db, close_pg_db

from .ai import client


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_db()
    await init_pg_db()
    yield
    close_db()
    await close_pg_db()


app = FastAPI(
    title="Synthetic Tutor",
    description="API for Synthetic Tutor",
    lifespan=lifespan,
    docs_url=None if app_settings.production else "/docs",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[app_settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in routers:
    app.include_router(router)

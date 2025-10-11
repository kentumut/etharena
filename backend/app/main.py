from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from .api import routers
from .db import initialize as initialize_db, close as close_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_db()
    yield
    close_db()


app = FastAPI(
    title="Synthetic Tutor", description="API for Synthetic Tutor", lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in routers:
    app.include_router(router)

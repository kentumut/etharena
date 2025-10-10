from fastapi import FastAPI
from contextlib import asynccontextmanager

from .api import routers


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Synthetic Tutor", description="API for Synthetic Tutor", lifespan=lifespan
)

for router in routers:
    app.include_router(router)

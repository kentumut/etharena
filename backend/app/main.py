from fastapi import FastAPI
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Synthetic Tutor", description="API for Synthetic Tutor", lifespan=lifespan
)

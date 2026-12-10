import logging
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request
from pymongo import AsyncMongoClient
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    mongodb_uri = os.environ.get("MONGODB_URI")
    if not mongodb_uri:
        raise RuntimeError("MONGODB_URI must be set before starting the API")

    app.state.mongodb_client = AsyncMongoClient(
        mongodb_uri,
        serverSelectionTimeoutMS=5000,
    )
    try:
        yield
    finally:
        await app.state.mongodb_client.close()


app = FastAPI(title="Doctor AI API", lifespan=lifespan)


@app.get("/")
@app.get("/ping-db")
async def ping_db(request: Request) -> dict[str, object]:
    try:
        await request.app.state.mongodb_client.admin.command("ping")
    except PyMongoError as exc:
        logger.exception("MongoDB ping failed")
        raise HTTPException(
            status_code=503,
            detail="MongoDB is unreachable",
        ) from exc

    return {"ok": True, "message": "Connection established"}

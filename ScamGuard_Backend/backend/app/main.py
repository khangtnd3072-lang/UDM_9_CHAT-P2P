from contextlib import asynccontextmanager

import psycopg
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import Settings
from .database import initialize_database
from .dependencies import get_connection
from .routers import clients, scans

settings = Settings()


@asynccontextmanager
async def lifespan(app):
    initialize_database(settings.database_url)
    yield


app = FastAPI(
    title="ScamGuard Backend",
    version="1.0.0",
    description="API lưu SMS, kiểm tra SMS/URL và đọc lịch sử theo từng thiết bị.",
    lifespan=lifespan,
)
app.state.settings = settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(clients.router)
app.include_router(scans.router)


@app.exception_handler(psycopg.Error)
async def database_error(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Cơ sở dữ liệu chưa sẵn sàng."})


@app.get("/health", tags=["Hệ thống"])
def health_check():
    return {"status": "ok", "service": "scamguard-backend"}


@app.get("/ready", tags=["Hệ thống"])
def readiness(conn=Depends(get_connection)):
    conn.execute("SELECT 1")
    return {"status": "ok", "database": "connected", "analyzer_mode": settings.analyzer_mode}

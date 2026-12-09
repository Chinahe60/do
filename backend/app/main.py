from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api import admin, ai, auth, books, borrows, favorites, reading, recommend
from app.core.config import DATA_DIR, settings
from app.db import Base, SessionLocal, engine
from app.seed import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with SessionLocal() as db:
        await seed_database(db)
    yield


app = FastAPI(
    title=settings.app_name,
    description="纸质借阅 + 电子阅读 + 协同过滤推荐 + AI 语义检索 + 领域智能助手",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static/uploads", StaticFiles(directory=DATA_DIR / "uploads"), name="uploads")

for module in (auth, books, borrows, favorites, reading, recommend, ai, admin):
    app.include_router(module.router, prefix=settings.api_prefix)


@app.get("/api/health", tags=["系统"])
async def health():
    return {"status": "ok", "app": settings.app_name}


if settings.admin_dist.exists():
    app.mount("/admin", StaticFiles(directory=settings.admin_dist, html=True), name="admin")

if settings.reader_dist.exists():
    app.mount("/reader", StaticFiles(directory=settings.reader_dist, html=True), name="reader")


@app.get("/", include_in_schema=False)
async def index():
    if settings.reader_dist.exists():
        return RedirectResponse("/reader/")
    return JSONResponse(
        {
            "app": settings.app_name,
            "docs": "/docs",
            "admin": "/admin/" if settings.admin_dist.exists() else "未构建（admin/dist 不存在）",
            "reader": "/reader/" if settings.reader_dist.exists() else "未构建（mobile/dist 不存在）",
        }
    )

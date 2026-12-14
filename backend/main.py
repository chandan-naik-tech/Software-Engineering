"""FastAPI entry point serving REST APIs, /uploads, and the vanilla JS frontend."""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import get_settings
from backend.db.database import SessionLocal, init_db
from backend.db.models import User
from backend.db.seed import run_seed
from backend.routes import (
    announcements,
    assistant,
    auth,
    modules,
    notes,
    papers,
    resources,
    search,
    site_settings,
    student,
)

settings = get_settings()
ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            db.close()
            run_seed()
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="VTU BCS501 Software Engineering Academic Portal API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(auth.router)
app.include_router(modules.router)
app.include_router(notes.router)
app.include_router(papers.router)
app.include_router(resources.router)
app.include_router(announcements.router)
app.include_router(student.router)
app.include_router(search.router)
app.include_router(assistant.router)
app.include_router(site_settings.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "subject": "BCS501", "university": "VTU"}


# Serve uploaded files and frontend static files
app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")
app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
app.mount("/pages", StaticFiles(directory=str(FRONTEND_DIR / "pages")), name="pages")
app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")


@app.get("/")
def serve_index():
    return FileResponse(FRONTEND_DIR / "index.html")

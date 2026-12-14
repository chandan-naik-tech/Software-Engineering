"""FastAPI entry point serving REST APIs, /uploads, and the vanilla JS frontend."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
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


def _public_origin(request: Request) -> str:
    proto = request.headers.get("x-forwarded-proto") or request.url.scheme
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host}".rstrip("/")


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml(request: Request):
    origin = _public_origin(request)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entries = [
        ("/", "1.0", "daily"),
        ("/pages/modules.html", "0.9", "daily"),
        ("/pages/modules.html?module=1", "0.8", "weekly"),
        ("/pages/modules.html?module=2", "0.8", "weekly"),
        ("/pages/modules.html?module=3", "0.8", "weekly"),
        ("/pages/modules.html?module=4", "0.8", "weekly"),
        ("/pages/modules.html?module=5", "0.8", "weekly"),
        ("/pages/papers.html", "0.9", "weekly"),
        ("/pages/resources.html", "0.8", "weekly"),
    ]
    urls_xml = "\n".join(
        f"  <url>\n"
        f"    <loc>{origin}{path}</loc>\n"
        f"    <lastmod>{today}</lastmod>\n"
        f"    <changefreq>{freq}</changefreq>\n"
        f"    <priority>{prio}</priority>\n"
        f"  </url>"
        for path, prio, freq in entries
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls_xml}\n"
        "</urlset>\n"
    )
    return Response(content=xml, media_type="application/xml")


@app.get("/robots.txt", include_in_schema=False)
def robots_txt(request: Request):
    origin = _public_origin(request)
    body = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /pages/admin.html\n"
        "Disallow: /api/\n"
        f"Sitemap: {origin}/sitemap.xml\n"
    )
    return Response(content=body, media_type="text/plain")


# Serve uploaded files and frontend static files
app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")
app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
app.mount("/pages", StaticFiles(directory=str(FRONTEND_DIR / "pages")), name="pages")
app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")


@app.get("/google9a68ea8901b88d9b.html", include_in_schema=False)
def google_verification():
    return FileResponse(FRONTEND_DIR / "google9a68ea8901b88d9b.html")


@app.get("/")
def serve_index():
    return FileResponse(FRONTEND_DIR / "index.html")

# VTU BCS501 · Software Engineering Academic Portal

A production-ready, 3D-inspired academic web portal for **Visvesvaraya Technological University (VTU) — Software Engineering (`BCS501`)**, designed for subject faculty and students.

## Highlights
- **Mocha Brown (`#5B4632`), Champagne Gold (`#F4D9A0`), & Burnt Amber (`#C8792C`)** editorial theme defined via CSS variables in `frontend/css/theme.css` (with dark & light theme toggle).
- **3D Interactive Hero**: Three.js 3D hardcover books, faceted origami polyhedra, floating Champagne Gold particle dust, extruded 3D typography, mouse parallax, plus an automatic CSS 3D hardcover book fallback for low-end/mobile devices and `prefers-reduced-motion`.
- **Modules 1–5 Workspace**: Editable module details, curated notes/PPTs/links uploaded by Admin, and in-browser PDF viewer.
- **Previous Year Question Papers**: Filter by year, session (`Dec/Jan`, `June/July`), and scheme (`2022`/`2021`/`2018`) with in-browser PDF preview and download.
- **Global Full-Text Search (`Ctrl+K`)** powered by PostgreSQL `tsvector` + GIN indexes.
- **"Ask the Notes" Smart Assistant**: Ranked syllabus & notes retrieval chat drawer with an optional `LLM_API_KEY` hook in `.env`.
- **Admin Panel**: JWT + bcrypt protected CMS where only the Admin can edit modules, upload PDFs/PPTX/DOCX/images, upload question papers & resources, post announcements, and monitor download counts. All students have open access without needing an account.

---

## Project Structure
```text
├── .env.example
├── requirements.txt
├── uploads/                  # Local file storage (notes/, papers/, resources/)
├── backend/
│   ├── main.py               # FastAPI entry point & static mounts
│   ├── config.py             # Environment config
│   ├── db/
│   │   ├── database.py       # Neon PostgreSQL + local dev engine
│   │   ├── models.py         # SQLAlchemy ORM models
│   │   ├── migrations/001_init.sql
│   │   └── seed.py           # Initial admin, 5 modules, sample data & PDFs
│   ├── routes/               # REST API endpoints
│   ├── schemas/              # Pydantic validation
│   └── services/             # Auth, Storage, Search, Exam Prep Analytics, Assistant
├── frontend/
│   ├── index.html
│   ├── pages/                # modules.html, papers.html, resources.html, auth.html, admin.html
│   ├── css/                  # theme.css, main.css, animations.css, pages.css
│   └── js/                   # hero3d.js, home.js, modules.js, papers.js, resources.js, admin.js, assistant.js
└── tests/
    └── test_api.py
```

---

## 1. Neon (Serverless PostgreSQL) Setup
1. Create a free project at [https://neon.tech](https://neon.tech).
2. Copy your **Connection String** (e.g., `postgresql://neondb_owner:...@ep-xxxx.us-east-2.aws.neon.tech/neondb?sslmode=require`).
3. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
4. Paste your Neon connection string into `DATABASE_URL` in `.env`, and set a strong `JWT_SECRET` and `ADMIN_PASSWORD`.
5. Optionally apply the SQL migration directly via Neon SQL Editor or `psql`:
   ```bash
   psql "$DATABASE_URL" -f backend/db/migrations/001_init.sql
   ```
   *(The app also runs `init_db()` on startup automatically.)*

---

## 2. Running Locally

### Quick Start (Windows)
Double-click `start_app.bat` (or run `.\start_app.bat` in PowerShell). It checks dependencies, seeds the database, starts Uvicorn, and opens `http://localhost:8000` automatically.

### Manual Start
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Seed admin user, 5 modules, sample notes, PYQs, and resources
python -m backend.db.seed

# 3. Start the FastAPI server
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```
Open **http://localhost:8000** in your browser.

> **Note:** If `DATABASE_URL` is omitted during local offline testing, the backend falls back to a local SQLite database (`bcs501_local.db`) so you can preview immediately, and switches to Neon PostgreSQL automatically once `DATABASE_URL` is set in `.env`.

### Default Seeded Admin Account (change in `.env` before production)
- **Admin Login** (`/pages/admin.html`): `ProfsgBhagwath@gmail.com` / `AITM@123` (configurable via `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env`)
- **Students**: Open access with no login required (progress, bookmarks, and recently viewed items save directly in the browser).

---

## 3. Running Automated Tests
```bash
pytest -v
```

---

## 4. Deployment Guide
### Backend on Render or Railway
1. Connect your GitHub repository to **Render** (Web Service) or **Railway**.
2. Set Build Command: `pip install -r requirements.txt`
3. Set Start Command: `python -m backend.db.seed && uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
4. Add environment variables from `.env.example` (`DATABASE_URL`, `JWT_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `CORS_ORIGINS`).
5. Mount a persistent disk to `/app/uploads` (or configure `CLOUDINARY_URL`).

### Separate Frontend on Vercel / Netlify (Optional)
Because FastAPI already serves `/frontend` directly at `/`, a single Render/Railway deployment serves both frontend and backend cleanly. If hosting `/frontend` separately on Vercel/Netlify, set `API_BASE` in `frontend/js/api.js` to your Render/Railway backend URL and include that Vercel/Netlify domain in `CORS_ORIGINS`.

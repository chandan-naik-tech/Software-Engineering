"""End-to-end API, empty initial state, admin-only upload/reflection, and permission verification."""

from pathlib import Path
import re
import sys
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import get_settings
from backend.db.seed import run_seed
from backend.main import app

settings = get_settings()
run_seed()
client = TestClient(app)


def test_frontend_pages_serve_without_removed_sections():
    for path in (
        "/",
        "/pages/modules.html",
        "/pages/papers.html",
        "/pages/resources.html",
        "/pages/admin.html",
        "/assets/logo.jpg",
        "/assets/logo-crest.jpg",
        "/js/preloader.js",
        "/css/theme.css",
        "/css/main.css",
        "/js/hero3d.js",
    ):
        resp = client.get(path)
        assert resp.status_code == 200, f"Failed page/asset {path}: {resp.status_code}"

    resp = client.get("/sitemap.xml")
    assert resp.status_code == 200
    assert "application/xml" in resp.headers["content-type"]
    assert "<urlset" in resp.text and "/pages/modules.html?module=5" in resp.text

    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    assert "Sitemap:" in robots.text and "/sitemap.xml" in robots.text

    gverify = client.get("/google9a68ea8901b88d9b.html")
    assert gverify.status_code == 200
    assert "google-site-verification: google9a68ea8901b88d9b.html" in gverify.text

    # Verify removed sections are absent from rendered HTML pages
    home_html = client.get("/").text
    assert "Questions Analyzed" not in home_html
    assert "VTU Scheme" in home_html
    assert "2022" in home_html
    assert "Anjuman Institute of Technology and Management" in home_html

    modules_html = client.get("/pages/modules.html").text
    assert "Syllabus Topics" not in modules_html
    assert "Progress Tracker" not in modules_html
    assert "module-sidebar-list" not in modules_html

    admin_html = client.get("/pages/admin.html").text
    assert "ProfsgBhagwath@gmail.com" not in admin_html

    papers_html = client.get("/pages/papers.html").text
    assert "Exam Prep Heatmap" not in papers_html

    resources_html = client.get("/pages/resources.html").text
    assert "Lab / Mini-Project" not in resources_html
    assert "Assignments" not in resources_html


def test_no_hardcoded_colors_outside_theme_css():
    hex_pattern = re.compile(r"#[0-9a-fA-F]{3,8}\b")
    css_dir = ROOT / "frontend" / "css"
    for css_file in css_dir.glob("*.css"):
        if css_file.name == "theme.css":
            continue
        content = css_file.read_text(encoding="utf-8")
        assert not hex_pattern.search(content), f"Hardcoded hex color found in {css_file.name}"
        assert "rgb(" not in content.lower() and "rgba(" not in content.lower(), (
            f"Hardcoded rgb/rgba color found in {css_file.name}"
        )


def test_initial_state_has_5_modules_and_valid_stats():
    assert client.get("/api/health").status_code == 200
    stats = client.get("/api/stats").json()
    assert stats["modules"] == 5
    assert stats["notes"] >= 0
    assert stats["papers"] >= 0
    assert stats["resources"] >= 0
    assert stats["announcements"] >= 0

    mods = client.get("/api/modules").json()
    assert len(mods) == 5


def test_no_student_registration_and_strict_admin_write_protection():
    reg = client.post(
        "/api/auth/register",
        json={"name": "Guest", "email": "guest@example.com", "password": "Password123"},
    )
    assert reg.status_code in (404, 405)

    mods = client.get("/api/modules").json()
    assert client.get("/api/admin/analytics").status_code == 401
    assert client.put(f"/api/modules/{mods[0]['id']}", json={"title": "Hacked"}).status_code == 401
    assert client.post(
        "/api/notes",
        data={"module_id": str(mods[0]["id"]), "title": "Unauthorized", "kind": "pdf"},
        files={"file": ("test.pdf", b"%PDF-1.4", "application/pdf")},
    ).status_code == 401
    assert client.post(
        "/api/papers",
        data={"title": "Unauthorized", "year": "2024", "session": "Dec/Jan"},
        files={"file": ("paper.pdf", b"%PDF-1.4", "application/pdf")},
    ).status_code == 401


def test_admin_upload_reflects_on_site_and_cleans_up():
    adm_login = client.post(
        "/api/auth/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    assert adm_login.status_code == 200
    adm_headers = {"Authorization": f"Bearer {adm_login.json()['access_token']}"}
    mods = client.get("/api/modules").json()

    # Reject disallowed file & removed resource categories (lab/assignment)
    bad_upload = client.post(
        "/api/notes",
        headers=adm_headers,
        data={"module_id": str(mods[0]["id"]), "title": "Bad", "kind": "pdf"},
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_upload.status_code == 400

    bad_cat = client.post(
        "/api/resources",
        headers=adm_headers,
        data={"title": "Lab", "category": "lab", "external_url": "https://example.com"},
    )
    assert bad_cat.status_code == 400

    # Admin uploads a note -> immediately reflected in /api/notes, /api/modules, /api/search, and PDF download
    note_resp = client.post(
        "/api/notes",
        headers=adm_headers,
        data={
            "module_id": str(mods[0]["id"]),
            "title": "Module 1 Agile Notes",
            "description": "Scrum and XP overview",
            "kind": "pdf",
        },
        files={"file": ("mod1.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")},
    )
    assert note_resp.status_code == 201
    note_id = note_resp.json()["id"]

    assert any(n["id"] == note_id for n in client.get("/api/notes").json())
    view_resp = client.get(f"/api/notes/{note_id}/file")
    assert view_resp.status_code == 200
    assert view_resp.headers.get("content-disposition") == "inline"
    assert client.get("/api/search?q=Agile").json()["total"] >= 1

    # Admin uploads a question paper -> immediately reflected in /api/papers
    paper_resp = client.post(
        "/api/papers",
        headers=adm_headers,
        data={
            "title": "BCS501 Dec 2024",
            "year": "2024",
            "session": "Dec/Jan",
            "scheme": "2022 Scheme",
        },
        files={"file": ("pyq_2024.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")},
    )
    assert paper_resp.status_code == 201
    paper_id = paper_resp.json()["id"]
    assert any(p["id"] == paper_id for p in client.get("/api/papers?year=2024").json())

    # Cleanup uploaded test items while preserving existing user data
    assert client.delete(f"/api/notes/{note_id}", headers=adm_headers).status_code == 204
    assert client.delete(f"/api/papers/{paper_id}", headers=adm_headers).status_code == 204
    assert all(n["id"] != note_id for n in client.get("/api/notes").json())
    assert all(p["id"] != paper_id for p in client.get("/api/papers").json())


def test_admin_login_with_configured_credentials_and_old_rejected():
    # Old default email must be rejected
    old = client.post(
        "/api/auth/login",
        json={"email": "faculty@vtu.ac.in", "password": "Faculty@BCS501"},
    )
    assert old.status_code == 401

    # Exact new admin email & password must succeed
    new_login = client.post(
        "/api/auth/login",
        json={"email": "ProfsgBhagwath@gmail.com", "password": "AITM@123"},
    )
    assert new_login.status_code == 200
    assert new_login.json()["user"]["role"] == "admin"


def test_admin_can_edit_all_site_text_faculty_and_module_names():
    assert client.put("/api/site-content", json={"values": {"faculty_name": "Hacked"}}).status_code == 401

    site = client.get("/api/site-content").json()
    assert "Anjuman Institute of Technology and Management" in site["faculty_department"]

    adm_login = client.post(
        "/api/auth/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    ).json()
    adm_headers = {"Authorization": f"Bearer {adm_login['access_token']}"}

    # Edit site text & faculty name
    orig_name = site["faculty_name"]
    upd = client.put(
        "/api/site-content",
        headers=adm_headers,
        json={"values": {"faculty_name": "Prof. Test Faculty"}},
    )
    assert upd.status_code == 200
    assert upd.json()["faculty_name"] == "Prof. Test Faculty"

    # Edit module title and restore
    mods = client.get("/api/modules").json()
    orig_mod_title = mods[0]["title"]
    mod_upd = client.put(
        f"/api/modules/{mods[0]['id']}",
        headers=adm_headers,
        json={"title": "Updated Software Processes"},
    )
    assert mod_upd.status_code == 200
    assert mod_upd.json()["title"] == "Updated Software Processes"

    # Restore original values
    client.put("/api/site-content", headers=adm_headers, json={"values": {"faculty_name": orig_name}})
    client.put(f"/api/modules/{mods[0]['id']}", headers=adm_headers, json={"title": orig_mod_title})


def test_smart_assistant_answers_vtu_syllabus_questions():
    resp = client.post("/api/assistant/ask", json={"question": "Explain COCOMO II and Cyclomatic Complexity"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "groq_llm"
    assert data["answer"]
    assert "COCOMO" in data["answer"] and "Cyclomatic" in data["answer"]

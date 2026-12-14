"""Admin-editable Site Content, Headings, Branding & Faculty Details routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import SiteSetting, User
from backend.schemas.schemas import SiteContentUpdate, sanitize_text
from backend.services.auth_service import require_admin

router = APIRouter(prefix="/api/site-content", tags=["Site Content CMS"])

DEFAULT_SITE_CONTENT: dict[str, str] = {
    # Navbar & Footer
    "nav_code": "BCS501 · VTU",
    "nav_brand": "Software Engineering",
    "footer_title": "Software Engineering · BCS501",
    "footer_subtitle": "Anjuman Institute of Technology and Management · VTU Open Academic Portal",

    # Hero Section
    "hero_kicker": "Visvesvaraya Technological University",
    "hero_title_line1": "Software",
    "hero_title_line2": "Engineering",
    "hero_meta_code": "BCS501 · VTU",
    "hero_meta_scheme": "5 MODULES · 2022 SCHEME",
    "hero_tagline": "Curated lecture notes, previous year VTU question papers, prescribed textbooks, and faculty resources — unified in one serene workspace.",
    "hero_cta_modules": "Explore Modules →",
    "hero_cta_papers": "Question Papers",
    "hero_cta_resources": "Resources",
    "hero_book_badge": "VTU · BCS501",
    "hero_book_title": "Software Engineering",
    "hero_book_sub": "Notes · PYQs · Resources",
    "hero_stage_caption": "Interactive 3D Academic Edition · Move cursor to tilt",

    # Stats Row
    "stat_label_modules": "Syllabus Modules",
    "stat_label_notes": "Notes, Decks & Links",
    "stat_label_papers": "Question Papers",
    "stat_value_scheme": "2022",
    "stat_label_scheme": "VTU Scheme",

    # About Course & Compendium Book
    "about_eyebrow": "About The Course",
    "about_heading": "Engineering Reliable Software Systems at Scale",
    "about_lead": "BCS501 equips VTU Computer Science & Engineering students with systematic methodologies spanning process models, requirements specification, architectural design, testing assurance, and project estimation.",
    "co1_title": "CO1 · PROCESSES",
    "co1_text": "Evaluate Waterfall, Incremental, Spiral, Scrum & XP workflows.",
    "co2_title": "CO2 · MODELING",
    "co2_text": "Draft IEEE 830 SRS documents & UML system diagrams.",
    "co3_title": "CO3 & CO4 · DESIGN & QA",
    "co3_text": "Apply MVC, Layered patterns, TDD, Black/White-box testing & CMMI.",
    "co5_title": "CO5 · ESTIMATION",
    "co5_text": "Compute COCOMO II effort, manage risks & plan legacy evolution.",
    "compendium_badge": "2022 SCHEME",
    "compendium_title": "BCS501 Course Compendium",
    "compendium_sub": "CIE 50 · SEE 50 · 4 Credits",

    # Modules Section & Page
    "home_modules_eyebrow": "Structured Curriculum",
    "home_modules_heading": "Five VTU Syllabus Modules",
    "modules_page_eyebrow": "BCS501 · Study Materials",
    "modules_page_heading": "Modules 1 to 5",
    "modules_page_lead": "Browse lecture notes, slides, and reference links uploaded by Admin for each VTU BCS501 module.",

    # Papers & Resources Pages
    "papers_page_eyebrow": "VTU Examination Archive",
    "papers_page_heading": "Previous Year Question Papers",
    "papers_page_lead": "Filter VTU BCS501 question papers by year, session, and scheme. View directly in-browser or download PDFs.",
    "resources_page_eyebrow": "Academic Library",
    "resources_page_heading": "Textbooks, Syllabus & Reference Links",
    "resources_page_lead": "Official VTU syllabus PDF, prescribed textbooks, reference books, and important portals uploaded by Admin.",

    # Announcements & Subject Faculty
    "announcements_eyebrow": "Faculty Noticeboard",
    "announcements_heading": "Latest Announcements",
    "faculty_eyebrow": "Subject Faculty & Course Coordinator",
    "faculty_initials": "AK",
    "faculty_name": "Prof. Ananya Kulkarni",
    "faculty_department": "Department of Computer Science & Engineering · Anjuman Institute of Technology and Management",
    "faculty_college": "Anjuman Institute of Technology and Management",
    "faculty_quote": "“All lecture notes, previous year VTU question papers, official syllabus documents, and reference textbooks are uploaded and maintained here as the semester progresses.”",
    "faculty_hours": "Consultation: Mon – Fri, 2:30 PM – 4:30 PM",
    "faculty_room": "CSE Block, Anjuman Institute of Technology and Management",
}


def get_merged_site_content(db: Session) -> dict[str, str]:
    merged = dict(DEFAULT_SITE_CONTENT)
    rows = db.query(SiteSetting).all()
    for r in rows:
        merged[r.key] = r.value
    return merged


@router.get("")
def get_site_content(db: Session = Depends(get_db)):
    return get_merged_site_content(db)


@router.put("")
def update_site_content(
    payload: SiteContentUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    for key, val in payload.values.items():
        clean_key = key.strip()[:120]
        if not clean_key:
            continue
        clean_val = sanitize_text(val)
        existing = db.query(SiteSetting).filter(SiteSetting.key == clean_key).first()
        if existing:
            existing.value = clean_val
        else:
            db.add(SiteSetting(key=clean_key, value=clean_val))
    db.commit()
    return get_merged_site_content(db)

"""Seed script creating only the Admin user and 5 empty VTU BCS501 module placeholders.
All notes, question papers, and resources start empty and appear as soon as Admin adds them.
"""

from backend.config import get_settings
from backend.db.database import SessionLocal, init_db
from backend.db.models import Module, SiteSetting, User
from backend.routes.site_settings import DEFAULT_SITE_CONTENT
from backend.services.auth_service import hash_password

settings = get_settings()


def run_seed() -> None:
    init_db()
    db = SessionLocal()
    try:
        # 1. Ensure Admin user matches configured ADMIN_EMAIL & ADMIN_PASSWORD
        target_email = settings.ADMIN_EMAIL.strip().lower()
        db.query(User).filter(User.email != target_email).delete()
        db.flush()

        admin = db.query(User).filter(User.email == target_email).first()
        if not admin:
            admin = User(
                name=settings.ADMIN_NAME,
                email=target_email,
                usn="ADMIN-CSE",
                password_hash=hash_password(settings.ADMIN_PASSWORD),
                role="admin",
            )
            db.add(admin)
        else:
            admin.name = settings.ADMIN_NAME
            admin.password_hash = hash_password(settings.ADMIN_PASSWORD)
            admin.role = "admin"
        db.flush()

        # 2. Seed the 5 VTU BCS501 Module placeholders if none exist
        if db.query(Module).count() == 0:
            modules_data = [
                (1, "Introduction & Software Processes", "Software Engineering Fundamentals, Process Models & Agile",
                 "Covers professional software development, software engineering ethics, prescriptive process models (Waterfall, Incremental, Integration & Configuration), and Agile software development with Scrum and XP.", 10),
                (2, "Requirements Engineering & System Modeling", "Functional/Non-Functional Requirements, IEEE SRS & UML Diagrams",
                 "Focuses on eliciting, specifying, and validating user and system requirements, authoring IEEE 830 SRS documents, and modeling systems via Context, Interaction, Structural, and Behavioral UML views.", 10),
                (3, "Architectural Design & Implementation", "Architectural Views, Patterns, OO Design & Open Source",
                 "Covers software architecture design decisions, 4+1 architectural views, architectural patterns (MVC, Layered, Repository, Client-Server, Pipe-and-Filter), Object-Oriented Design, and design patterns.", 10),
                (4, "Software Testing & Quality Management", "Verification & Validation, Testing Levels, TDD & Quality Standards",
                 "Examines software verification and validation, unit/component/system/release testing, black-box equivalence partitioning, white-box path testing, Test-Driven Development, and software quality assurance.", 10),
                (5, "Project Management & Software Evolution", "Risk Management, COCOMO II Estimation, Configuration & Legacy Evolution",
                 "Covers project planning, risk identification and mitigation, algorithmic cost modeling (COCOMO II), team management, software evolution processes, and legacy system migration.", 10),
            ]
            for num, title, sub, desc, hrs in modules_data:
                db.add(
                    Module(
                        module_number=num,
                        title=title,
                        subtitle=sub,
                        description=desc,
                        hours=hrs,
                        sort_order=num,
                    )
                )

        # 3. Seed default Site Content keys if missing (preserves Admin edits)
        for key, val in DEFAULT_SITE_CONTENT.items():
            if not db.query(SiteSetting).filter(SiteSetting.key == key).first():
                db.add(SiteSetting(key=key, value=val))

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
    print("Initialized Admin user and 5 empty VTU BCS501 modules.")

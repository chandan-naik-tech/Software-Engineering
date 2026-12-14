"""One-time utility to sync local SQLite (bcs501_local.db) + uploads/ into Neon PostgreSQL."""

import sqlite3

from backend.config import BASE_DIR
from backend.db.database import IS_POSTGRES, SessionLocal, init_db
from backend.db.models import Announcement, Module, Note, QuestionPaper, Resource, SiteSetting, StoredFile
from backend.services.storage_service import guess_content_type


def _sync_single_blob(web_path: str) -> None:
    if not web_path or not web_path.startswith("/uploads/"):
        return
    rel = web_path.removeprefix("/uploads/").lstrip("/")
    disk_path = BASE_DIR / "uploads" / rel
    if not disk_path.exists() or not disk_path.is_file():
        return

    db = SessionLocal()
    try:
        if db.query(StoredFile.web_path).filter(StoredFile.web_path == web_path).first():
            return
        data = disk_path.read_bytes()
        print(f"  Uploading blob {disk_path.name} ({len(data) / 1048576:.2f} MB)...", flush=True)
        db.add(
            StoredFile(
                web_path=web_path,
                filename=disk_path.name,
                content_type=guess_content_type(disk_path.name),
                data=data,
            )
        )
        db.commit()
    finally:
        db.close()


def sync_local_to_neon() -> None:
    if not IS_POSTGRES:
        raise RuntimeError("DATABASE_URL is not pointing to PostgreSQL/Neon in .env")

    local_db_path = BASE_DIR / "bcs501_local.db"
    if not local_db_path.exists():
        print("No bcs501_local.db found; nothing to migrate.")
        return

    init_db()
    src = sqlite3.connect(str(local_db_path))
    src.row_factory = sqlite3.Row

    try:
        # 1. Sync Module titles/subtitles/descriptions/hours & Site Settings
        mod_id_map: dict[int, int] = {}
        db = SessionLocal()
        try:
            for row in src.execute("SELECT * FROM modules ORDER BY module_number"):
                target_mod = db.query(Module).filter(Module.module_number == row["module_number"]).first()
                if target_mod:
                    target_mod.title = row["title"]
                    target_mod.subtitle = row["subtitle"]
                    target_mod.description = row["description"]
                    target_mod.hours = row["hours"]
                    mod_id_map[row["id"]] = target_mod.id

            for row in src.execute("SELECT key, value FROM site_settings"):
                s = db.query(SiteSetting).filter(SiteSetting.key == row["key"]).first()
                if s:
                    s.value = row["value"]
                else:
                    db.add(SiteSetting(key=row["key"], value=row["value"]))

            for row in src.execute("SELECT * FROM announcements ORDER BY id"):
                if not db.query(Announcement).filter(Announcement.title == row["title"]).first():
                    db.add(
                        Announcement(
                            title=row["title"],
                            body=row["body"],
                            tag=row["tag"],
                            is_pinned=bool(row["is_pinned"]),
                        )
                    )
            db.commit()
            print("Synced modules, site_settings, and announcements.", flush=True)
        finally:
            db.close()

        # 2. Sync Notes one by one
        migrated_notes = 0
        for row in src.execute("SELECT * FROM notes ORDER BY id"):
            new_mod_id = mod_id_map.get(row["module_id"])
            if not new_mod_id:
                continue
            db = SessionLocal()
            try:
                if row["file_path"]:
                    exists = db.query(Note).filter(Note.file_path == row["file_path"]).first()
                else:
                    exists = db.query(Note).filter(Note.module_id == new_mod_id, Note.title == row["title"]).first()
                if not exists:
                    db.add(
                        Note(
                            module_id=new_mod_id,
                            title=row["title"],
                            description=row["description"],
                            kind=row["kind"],
                            file_path=row["file_path"],
                            external_url=row["external_url"],
                            file_size=row["file_size"],
                            sort_order=row["sort_order"],
                            download_count=row["download_count"],
                        )
                    )
                    db.commit()
                    migrated_notes += 1
                    print(f"Synced note: {row['title']}", flush=True)
            finally:
                db.close()
            _sync_single_blob(row["file_path"])

        # 3. Sync Question Papers one by one
        migrated_papers = 0
        for row in src.execute("SELECT * FROM question_papers ORDER BY id"):
            db = SessionLocal()
            try:
                exists = db.query(QuestionPaper).filter(QuestionPaper.file_path == row["file_path"]).first() if row["file_path"] else None
                if not exists:
                    db.add(
                        QuestionPaper(
                            title=row["title"],
                            year=row["year"],
                            session=row["session"],
                            scheme=row["scheme"],
                            subject_code=row["subject_code"],
                            file_path=row["file_path"],
                            file_size=row["file_size"],
                            sort_order=row["sort_order"],
                            download_count=row["download_count"],
                        )
                    )
                    db.commit()
                    migrated_papers += 1
            finally:
                db.close()
            _sync_single_blob(row["file_path"])

        # 4. Sync Resources one by one
        migrated_res = 0
        for row in src.execute("SELECT * FROM resources ORDER BY id"):
            db = SessionLocal()
            try:
                exists = db.query(Resource).filter(Resource.title == row["title"], Resource.category == row["category"]).first()
                if not exists:
                    db.add(
                        Resource(
                            title=row["title"],
                            category=row["category"],
                            author_or_source=row["author_or_source"],
                            description=row["description"],
                            file_path=row["file_path"],
                            external_url=row["external_url"],
                            file_size=row["file_size"],
                            sort_order=row["sort_order"],
                            download_count=row["download_count"],
                        )
                    )
                    db.commit()
                    migrated_res += 1
            finally:
                db.close()
            _sync_single_blob(row["file_path"])

        print(f"Completed Neon sync: {migrated_notes} notes, {migrated_papers} papers, {migrated_res} resources.", flush=True)
    finally:
        src.close()


if __name__ == "__main__":
    sync_local_to_neon()

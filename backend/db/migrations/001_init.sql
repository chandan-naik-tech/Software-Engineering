-- ============================================================================
-- BCS501 Software Engineering (VTU) — Neon / PostgreSQL Schema Migration
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. Users (Faculty Admin & Students)
CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(120) NOT NULL,
    email           VARCHAR(180) NOT NULL UNIQUE,
    usn             VARCHAR(32),
    password_hash   VARCHAR(255) NOT NULL,
    role            VARCHAR(20) NOT NULL DEFAULT 'student' CHECK (role IN ('admin', 'student')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- 2. Modules (Module 1 to 5, editable from admin panel)
CREATE TABLE IF NOT EXISTS modules (
    id              SERIAL PRIMARY KEY,
    module_number   INTEGER NOT NULL UNIQUE,
    title           VARCHAR(200) NOT NULL,
    subtitle        VARCHAR(260) NOT NULL DEFAULT '',
    description     TEXT NOT NULL DEFAULT '',
    hours           INTEGER NOT NULL DEFAULT 8,
    sort_order      INTEGER NOT NULL DEFAULT 1,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Syllabus Topics (editable + Quick Revision key points & definitions)
CREATE TABLE IF NOT EXISTS topics (
    id              SERIAL PRIMARY KEY,
    module_id       INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    title           VARCHAR(240) NOT NULL,
    summary         TEXT NOT NULL DEFAULT '',
    key_points      TEXT NOT NULL DEFAULT '',
    definitions     TEXT NOT NULL DEFAULT '',
    diagram_key     VARCHAR(80) NOT NULL DEFAULT '',
    sort_order      INTEGER NOT NULL DEFAULT 1,
    search_tsv      TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(title, '') || ' ' || coalesce(summary, '') || ' ' || coalesce(key_points, '') || ' ' || coalesce(definitions, ''))
    ) STORED
);

CREATE INDEX IF NOT EXISTS idx_topics_module_id ON topics(module_id);
CREATE INDEX IF NOT EXISTS idx_topics_tsv ON topics USING GIN(search_tsv);

-- 4. Notes, PPTs, Reference & Video Links per Module
CREATE TABLE IF NOT EXISTS notes (
    id              SERIAL PRIMARY KEY,
    module_id       INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    title           VARCHAR(240) NOT NULL,
    description     TEXT NOT NULL DEFAULT '',
    kind            VARCHAR(32) NOT NULL DEFAULT 'pdf' CHECK (kind IN ('pdf', 'ppt', 'docx', 'image', 'link', 'video')),
    file_path       VARCHAR(500) NOT NULL DEFAULT '',
    external_url    VARCHAR(600) NOT NULL DEFAULT '',
    file_size       INTEGER NOT NULL DEFAULT 0,
    sort_order      INTEGER NOT NULL DEFAULT 1,
    download_count  INTEGER NOT NULL DEFAULT 0,
    uploaded_by     INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    search_tsv      TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, ''))
    ) STORED
);

CREATE INDEX IF NOT EXISTS idx_notes_module_id ON notes(module_id);
CREATE INDEX IF NOT EXISTS idx_notes_tsv ON notes USING GIN(search_tsv);

-- 5. Previous Year Question Papers
CREATE TABLE IF NOT EXISTS question_papers (
    id              SERIAL PRIMARY KEY,
    title           VARCHAR(240) NOT NULL,
    year            INTEGER NOT NULL,
    session         VARCHAR(40) NOT NULL, -- 'Dec/Jan' or 'June/July'
    scheme          VARCHAR(40) NOT NULL, -- e.g. '2022 Scheme', '2021 Scheme', '2018 Scheme'
    subject_code    VARCHAR(30) NOT NULL DEFAULT 'BCS501',
    file_path       VARCHAR(500) NOT NULL DEFAULT '',
    file_size       INTEGER NOT NULL DEFAULT 0,
    sort_order      INTEGER NOT NULL DEFAULT 1,
    download_count  INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    search_tsv      TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(title, '') || ' ' || coalesce(session, '') || ' ' || coalesce(scheme, '') || ' ' || coalesce(subject_code, ''))
    ) STORED
);

CREATE INDEX IF NOT EXISTS idx_papers_filters ON question_papers(year, session, scheme);
CREATE INDEX IF NOT EXISTS idx_papers_tsv ON question_papers USING GIN(search_tsv);

-- 6. Tagged Questions for Exam Prep Mode Heatmap
CREATE TABLE IF NOT EXISTS questions (
    id              SERIAL PRIMARY KEY,
    paper_id        INTEGER REFERENCES question_papers(id) ON DELETE SET NULL,
    module_id       INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    topic_name      VARCHAR(200) NOT NULL,
    question_text   TEXT NOT NULL,
    marks           INTEGER NOT NULL DEFAULT 10,
    year            INTEGER NOT NULL,
    session         VARCHAR(40) NOT NULL DEFAULT 'Dec/Jan',
    is_important    BOOLEAN NOT NULL DEFAULT FALSE,
    answer_hint     TEXT NOT NULL DEFAULT '',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    search_tsv      TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(topic_name, '') || ' ' || coalesce(question_text, '') || ' ' || coalesce(answer_hint, ''))
    ) STORED
);

CREATE INDEX IF NOT EXISTS idx_questions_module_topic ON questions(module_id, topic_name);
CREATE INDEX IF NOT EXISTS idx_questions_tsv ON questions USING GIN(search_tsv);

-- 7. Course Resources (Textbooks, Reference Books, Lab/Mini-project, Syllabus PDF, Assignments, Links)
CREATE TABLE IF NOT EXISTS resources (
    id              SERIAL PRIMARY KEY,
    title           VARCHAR(240) NOT NULL,
    category        VARCHAR(60) NOT NULL CHECK (category IN ('syllabus', 'textbook', 'reference', 'link')),
    author_or_source VARCHAR(200) NOT NULL DEFAULT '',
    description     TEXT NOT NULL DEFAULT '',
    file_path       VARCHAR(500) NOT NULL DEFAULT '',
    external_url    VARCHAR(600) NOT NULL DEFAULT '',
    file_size       INTEGER NOT NULL DEFAULT 0,
    sort_order      INTEGER NOT NULL DEFAULT 1,
    download_count  INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    search_tsv      TSVECTOR GENERATED ALWAYS AS (
        to_tsvector('english', coalesce(title, '') || ' ' || coalesce(category, '') || ' ' || coalesce(author_or_source, '') || ' ' || coalesce(description, ''))
    ) STORED
);

CREATE INDEX IF NOT EXISTS idx_resources_category ON resources(category);
CREATE INDEX IF NOT EXISTS idx_resources_tsv ON resources USING GIN(search_tsv);

-- 8. Faculty Announcements
CREATE TABLE IF NOT EXISTS announcements (
    id              SERIAL PRIMARY KEY,
    title           VARCHAR(220) NOT NULL,
    body            TEXT NOT NULL,
    tag             VARCHAR(40) NOT NULL DEFAULT 'Notice',
    is_pinned       BOOLEAN NOT NULL DEFAULT FALSE,
    created_by      INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. Student Bookmarks
CREATE TABLE IF NOT EXISTS bookmarks (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_type       VARCHAR(32) NOT NULL CHECK (item_type IN ('note', 'paper', 'resource')),
    item_id         INTEGER NOT NULL,
    title           VARCHAR(240) NOT NULL,
    url             VARCHAR(500) NOT NULL DEFAULT '',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, item_type, item_id)
);

CREATE INDEX IF NOT EXISTS idx_bookmarks_user ON bookmarks(user_id);

-- 10. Student Progress Tracking per Topic
CREATE TABLE IF NOT EXISTS progress (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    module_id       INTEGER NOT NULL REFERENCES modules(id) ON DELETE CASCADE,
    topic_id        INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    completed       BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, topic_id)
);

CREATE INDEX IF NOT EXISTS idx_progress_user_module ON progress(user_id, module_id);

-- 11. Downloads & Activity Log
CREATE TABLE IF NOT EXISTS downloads_log (
    id              SERIAL PRIMARY KEY,
    item_type       VARCHAR(32) NOT NULL CHECK (item_type IN ('note', 'paper', 'resource')),
    item_id         INTEGER NOT NULL,
    user_id         INTEGER REFERENCES users(id) ON DELETE SET NULL,
    ip_address      VARCHAR(64) NOT NULL DEFAULT '',
    downloaded_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_downloads_item ON downloads_log(item_type, item_id);

-- 12. Recently Viewed Items (powers "Continue where you left off")
CREATE TABLE IF NOT EXISTS recent_views (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    item_type       VARCHAR(32) NOT NULL CHECK (item_type IN ('module', 'note', 'paper', 'resource')),
    item_id         INTEGER NOT NULL,
    title           VARCHAR(240) NOT NULL,
    url             VARCHAR(500) NOT NULL,
    viewed_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, item_type, item_id)
);

CREATE INDEX IF NOT EXISTS idx_recent_views_user ON recent_views(user_id, viewed_at DESC);

-- 13. Editable Site Text, Branding & Faculty Info (Admin CMS)
CREATE TABLE IF NOT EXISTS site_settings (
    key             VARCHAR(120) PRIMARY KEY,
    value           TEXT NOT NULL DEFAULT '',
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 14. Persistent File Blob Storage (ensures uploaded PDFs/PPTX/DOCX work on Vercel serverless)
CREATE TABLE IF NOT EXISTS stored_files (
    web_path        VARCHAR(500) PRIMARY KEY,
    filename        VARCHAR(260) NOT NULL,
    content_type    VARCHAR(140) NOT NULL DEFAULT 'application/octet-stream',
    data            BYTEA NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

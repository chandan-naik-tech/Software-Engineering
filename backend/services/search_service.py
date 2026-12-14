"""Global full-text search across notes, topics, question papers, questions, and resources."""

from sqlalchemy import text
from sqlalchemy.orm import Session
from backend.db.database import IS_POSTGRES
from backend.db.models import Module, Note, Question, QuestionPaper, Resource, Topic


def _score_terms(haystack: str, terms: list[str]) -> float:
    lower = haystack.lower()
    score = 0.0
    for term in terms:
        if term in lower:
            score += 1.0 + lower.count(term) * 0.25
    return score


def global_search(db: Session, query: str, limit: int = 25) -> dict:
    q = query.strip()
    if not q:
        return {"query": "", "total": 0, "results": []}

    results: list[dict] = []

    if IS_POSTGRES:
        # PostgreSQL native tsvector + plainto_tsquery + ts_rank
        sql = text("""
            SELECT 'topic' AS kind, t.id, t.title, t.summary AS snippet,
                   m.module_number, '/pages/modules.html?module=' || m.module_number AS url,
                   ts_rank(t.search_tsv, plainto_tsquery('english', :q)) AS rank
            FROM topics t
            JOIN modules m ON m.id = t.module_id
            WHERE t.search_tsv @@ plainto_tsquery('english', :q)
            UNION ALL
            SELECT 'note' AS kind, n.id, n.title, n.description AS snippet,
                   m.module_number, '/pages/modules.html?module=' || m.module_number || '&note=' || n.id AS url,
                   ts_rank(n.search_tsv, plainto_tsquery('english', :q)) AS rank
            FROM notes n
            JOIN modules m ON m.id = n.module_id
            WHERE n.search_tsv @@ plainto_tsquery('english', :q)
            UNION ALL
            SELECT 'paper' AS kind, p.id, p.title, p.session || ' · ' || p.year || ' · ' || p.scheme AS snippet,
                   NULL AS module_number, '/pages/papers.html?paper=' || p.id AS url,
                   ts_rank(p.search_tsv, plainto_tsquery('english', :q)) AS rank
            FROM question_papers p
            WHERE p.search_tsv @@ plainto_tsquery('english', :q)
            UNION ALL
            SELECT 'question' AS kind, qn.id, qn.topic_name || ' (' || qn.marks || 'M · ' || qn.year || ')' AS title,
                   qn.question_text AS snippet,
                   m.module_number, '/pages/papers.html?tab=prep&module=' || m.module_number AS url,
                   ts_rank(qn.search_tsv, plainto_tsquery('english', :q)) AS rank
            FROM questions qn
            JOIN modules m ON m.id = qn.module_id
            WHERE qn.search_tsv @@ plainto_tsquery('english', :q)
            UNION ALL
            SELECT 'resource' AS kind, r.id, r.title, r.description AS snippet,
                   NULL AS module_number, '/pages/resources.html?category=' || r.category AS url,
                   ts_rank(r.search_tsv, plainto_tsquery('english', :q)) AS rank
            FROM resources r
            WHERE r.search_tsv @@ plainto_tsquery('english', :q)
            ORDER BY rank DESC
            LIMIT :lim
        """)
        rows = db.execute(sql, {"q": q, "lim": limit}).mappings().all()
        for r in rows:
            results.append(dict(r))

    # Fallback / supplement for short partial words or local SQLite mode
    if not results:
        terms = [t for t in q.lower().split() if len(t) >= 2] or [q.lower()]
        modules_by_id = {m.id: m.module_number for m in db.query(Module).all()}

        for t in db.query(Topic).all():
            text_blob = f"{t.title} {t.summary} {t.key_points} {t.definitions}"
            score = _score_terms(text_blob, terms)
            if score > 0:
                mod_num = modules_by_id.get(t.module_id, 1)
                results.append({
                    "kind": "topic",
                    "id": t.id,
                    "title": t.title,
                    "snippet": t.summary or t.key_points[:180],
                    "module_number": mod_num,
                    "url": f"/pages/modules.html?module={mod_num}",
                    "rank": score + (1.5 if q.lower() in t.title.lower() else 0),
                })

        for n in db.query(Note).all():
            score = _score_terms(f"{n.title} {n.description} {n.kind}", terms)
            if score > 0:
                mod_num = modules_by_id.get(n.module_id, 1)
                results.append({
                    "kind": "note",
                    "id": n.id,
                    "title": n.title,
                    "snippet": n.description,
                    "module_number": mod_num,
                    "url": f"/pages/modules.html?module={mod_num}&note={n.id}",
                    "rank": score + (1.5 if q.lower() in n.title.lower() else 0),
                })

        for p in db.query(QuestionPaper).all():
            score = _score_terms(f"{p.title} {p.year} {p.session} {p.scheme} {p.subject_code}", terms)
            if score > 0:
                results.append({
                    "kind": "paper",
                    "id": p.id,
                    "title": p.title,
                    "snippet": f"{p.session} · {p.year} · {p.scheme}",
                    "module_number": None,
                    "url": f"/pages/papers.html?paper={p.id}",
                    "rank": score,
                })

        for qn in db.query(Question).all():
            score = _score_terms(f"{qn.topic_name} {qn.question_text} {qn.answer_hint}", terms)
            if score > 0:
                mod_num = modules_by_id.get(qn.module_id, 1)
                results.append({
                    "kind": "question",
                    "id": qn.id,
                    "title": f"{qn.topic_name} ({qn.marks}M · {qn.year})",
                    "snippet": qn.question_text,
                    "module_number": mod_num,
                    "url": f"/pages/papers.html?tab=prep&module={mod_num}",
                    "rank": score,
                })

        for r in db.query(Resource).all():
            score = _score_terms(f"{r.title} {r.category} {r.author_or_source} {r.description}", terms)
            if score > 0:
                results.append({
                    "kind": "resource",
                    "id": r.id,
                    "title": r.title,
                    "snippet": r.description,
                    "module_number": None,
                    "url": f"/pages/resources.html?category={r.category}",
                    "rank": score,
                })

        results.sort(key=lambda x: x["rank"], reverse=True)
        results = results[:limit]

    return {"query": q, "total": len(results), "results": results}

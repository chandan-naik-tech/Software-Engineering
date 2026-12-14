"""Exam Prep Mode analytics: topic frequency heatmap, marks weightage & high-priority questions."""

from collections import defaultdict
from sqlalchemy.orm import Session
from backend.db.models import Module, Question


def build_exam_prep_analytics(db: Session) -> dict:
    modules = db.query(Module).order_by(Module.module_number).all()
    questions = db.query(Question).order_by(Question.year.desc(), Question.marks.desc()).all()

    mod_map = {m.id: m for m in modules}
    years = sorted({q.year for q in questions}, reverse=True)

    # Group by (module_id, topic_name)
    topic_stats: dict[tuple[int, str], dict] = {}
    module_totals: dict[int, dict] = {
        m.id: {
            "module_id": m.id,
            "module_number": m.module_number,
            "module_title": m.title,
            "question_count": 0,
            "total_marks": 0,
            "important_count": 0,
        }
        for m in modules
    }

    for q in questions:
        mod = mod_map.get(q.module_id)
        if not mod:
            continue
        module_totals[mod.id]["question_count"] += 1
        module_totals[mod.id]["total_marks"] += q.marks
        if q.is_important:
            module_totals[mod.id]["important_count"] += 1

        key = (mod.id, q.topic_name)
        if key not in topic_stats:
            topic_stats[key] = {
                "module_id": mod.id,
                "module_number": mod.module_number,
                "module_title": mod.title,
                "topic_name": q.topic_name,
                "appearances": 0,
                "total_marks": 0,
                "years": defaultdict(int),
                "important_hits": 0,
                "sample_questions": [],
            }
        entry = topic_stats[key]
        entry["appearances"] += 1
        entry["total_marks"] += q.marks
        entry["years"][q.year] += q.marks
        if q.is_important:
            entry["important_hits"] += 1
        entry["sample_questions"].append({
            "id": q.id,
            "question_text": q.question_text,
            "marks": q.marks,
            "year": q.year,
            "session": q.session,
            "is_important": q.is_important,
            "answer_hint": q.answer_hint,
        })

    heatmap_rows = []
    for entry in topic_stats.values():
        priority_score = entry["appearances"] * 15 + entry["total_marks"] + entry["important_hits"] * 10
        tier = "Critical" if priority_score >= 55 else ("High" if priority_score >= 35 else "Moderate")
        heatmap_rows.append({
            "module_id": entry["module_id"],
            "module_number": entry["module_number"],
            "module_title": entry["module_title"],
            "topic_name": entry["topic_name"],
            "appearances": entry["appearances"],
            "total_marks": entry["total_marks"],
            "priority_score": priority_score,
            "priority_tier": tier,
            "year_marks": {str(y): entry["years"].get(y, 0) for y in years},
            "sample_questions": entry["sample_questions"],
        })

    heatmap_rows.sort(key=lambda r: r["priority_score"], reverse=True)

    return {
        "years": years,
        "total_questions": len(questions),
        "module_summary": list(module_totals.values()),
        "heatmap": heatmap_rows,
        "top_priority_questions": [
            {
                "id": q.id,
                "module_number": mod_map[q.module_id].module_number if q.module_id in mod_map else 1,
                "topic_name": q.topic_name,
                "question_text": q.question_text,
                "marks": q.marks,
                "year": q.year,
                "session": q.session,
                "is_important": q.is_important,
                "answer_hint": q.answer_hint,
            }
            for q in questions
            if q.is_important or q.marks >= 8
        ][:15],
    }

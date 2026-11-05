import json
from app.db import query_db, execute_db

def normalize_title(text: str) -> str:
    """Normalize string for syllabus comparison."""
    if not text:
        return ""
    return ''.join(c.lower() for c in text if c.isalnum() or c.isspace()).strip()

def compare_examinations(exam_ids: list, user_id: int = None) -> dict:
    """
    Compares 2 to 4 examinations side-by-side:
    - Basic properties, conducting bodies, dates, eligibility
    - Syllabus Overlap Detection based strictly on database records
    """
    if len(exam_ids) < 2:
        return {'success': False, 'message': 'Select at least two examinations to compare.'}

    # Fetch exam details
    exams = []
    for eid in exam_ids:
        exam = query_db(
            """
            SELECT e.*, c.name as category_name
            FROM exams e
            JOIN exam_categories c ON e.category_id = c.id
            WHERE e.id = ?
            """,
            (eid,),
            one=True
        )
        if exam:
            # Fetch eligibility
            crit = query_db("SELECT * FROM eligibility_criteria WHERE exam_id = ?", (eid,), one=True)
            exam['eligibility'] = crit

            # Fetch stages
            stages = query_db("SELECT * FROM exam_stages WHERE exam_id = ? ORDER BY stage_order ASC", (eid,))
            exam['stages'] = stages

            # Fetch important dates
            dates = query_db("SELECT * FROM exam_dates WHERE exam_id = ? ORDER BY event_date ASC", (eid,))
            exam['dates'] = dates

            # Fetch subjects and topics
            subjects = query_db("SELECT * FROM exam_subjects WHERE exam_id = ?", (eid,))
            for sub in subjects:
                topics = query_db("SELECT * FROM exam_topics WHERE subject_id = ?", (sub['id'],))
                sub['topics'] = topics
            exam['subjects'] = subjects

            exams.append(exam)

    if len(exams) < 2:
        return {'success': False, 'message': 'Could not find valid records for the selected examinations.'}

    # Save comparison history if user is logged in
    if user_id:
        try:
            execute_db(
                "INSERT INTO exam_comparisons (user_id, exam_ids_json, created_at) VALUES (?, ?, datetime('now'))",
                (user_id, json.dumps(exam_ids))
            )
        except Exception:
            pass

    # --- SYLLABUS OVERLAP ENGINE ---
    # Extract subjects and topics for each exam
    exam_topic_maps = {} # exam_id -> set of normalized topic strings
    all_unique_topics = set()
    topic_to_display = {} # normalized -> raw name

    exam_subject_maps = {} # exam_id -> set of normalized subject names
    all_unique_subjects = set()
    subject_to_display = {}

    for exam in exams:
        eid = exam['id']
        exam_topic_maps[eid] = set()
        exam_subject_maps[eid] = set()

        for sub in exam['subjects']:
            norm_sub = normalize_title(sub['name'])
            exam_subject_maps[eid].add(norm_sub)
            all_unique_subjects.add(norm_sub)
            subject_to_display[norm_sub] = sub['name']

            for top in sub['topics']:
                norm_top = normalize_title(top['name'])
                exam_topic_maps[eid].add(norm_top)
                all_unique_topics.add(norm_top)
                topic_to_display[norm_top] = top['name']

    # Common across ALL selected exams
    common_topics = set.intersection(*exam_topic_maps.values()) if exam_topic_maps else set()
    common_subjects = set.intersection(*exam_subject_maps.values()) if exam_subject_maps else set()

    # Total unique count
    total_unique_topics_count = len(all_unique_topics)
    total_unique_subjects_count = len(all_unique_subjects)

    overlap_percentage = 0.0
    if total_unique_topics_count > 0:
        overlap_percentage = round((len(common_topics) / total_unique_topics_count) * 100, 1)
    elif total_unique_subjects_count > 0:
        overlap_percentage = round((len(common_subjects) / total_unique_subjects_count) * 100, 1)

    # Exam-specific topics & subjects
    exam_specific = {}
    for exam in exams:
        eid = exam['id']
        other_eids = [x['id'] for x in exams if x['id'] != eid]
        other_topics = set.union(*(exam_topic_maps[o] for o in other_eids)) if other_eids else set()
        other_subjects = set.union(*(exam_subject_maps[o] for o in other_eids)) if other_eids else set()

        unique_to_this_exam_topics = exam_topic_maps[eid] - other_topics
        unique_to_this_exam_subjects = exam_subject_maps[eid] - other_subjects

        exam_specific[eid] = {
            'exam_title': exam['title'],
            'specific_subjects': [subject_to_display[s] for s in unique_to_this_exam_subjects],
            'specific_topics': [topic_to_display[t] for t in unique_to_this_exam_topics],
            'total_topics': len(exam_topic_maps[eid]),
            'total_subjects': len(exam_subject_maps[eid])
        }

    calculation_notes = (
        f"Overlap of {overlap_percentage}% computed from {len(common_topics)} shared topics "
        f"out of {total_unique_topics_count} total unique topics recorded across the selected examinations. "
        f"Common topics span {len(common_subjects)} identical subjects."
    )

    return {
        'success': True,
        'exams': exams,
        'syllabus_analysis': {
            'overlap_percentage': overlap_percentage,
            'calculation_notes': calculation_notes,
            'common_subjects': [subject_to_display[s] for s in common_subjects],
            'common_topics': [topic_to_display[t] for t in common_topics],
            'total_unique_topics': total_unique_topics_count,
            'exam_specific': exam_specific
        }
    }

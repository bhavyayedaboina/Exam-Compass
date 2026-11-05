import math
from datetime import datetime, timedelta, date
from app.db import query_db, execute_db

def generate_personalized_study_plan(user_id: int, exam_ids: list, start_date_str: str,
                                     target_date_str: str = None, hours_per_day: float = 4.0,
                                     days_per_week: int = 6, preparation_level: str = 'Beginner') -> dict:
    """
    Generates and persists a structured, week-by-week multi-exam study plan in SQLite.
    Avoids duplicate study of common topics across examinations.
    """
    if not exam_ids:
        return {'success': False, 'message': 'Select at least one examination.'}

    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    except Exception:
        start_date = date.today()

    if target_date_str:
        try:
            target_date = datetime.strptime(target_date_str, '%Y-%m-%d').date()
            if target_date <= start_date:
                target_date = start_date + timedelta(weeks=12)
        except Exception:
            target_date = start_date + timedelta(weeks=12)
    else:
        # Check if there is an upcoming exam date
        earliest_date = query_db(
            f"""
            SELECT event_date FROM exam_dates
            WHERE exam_id IN ({','.join(['?']*len(exam_ids))})
              AND event_date >= date('now')
            ORDER BY event_date ASC LIMIT 1
            """,
            exam_ids,
            one=True
        )
        if earliest_date and earliest_date.get('event_date'):
            try:
                target_date = datetime.strptime(earliest_date['event_date'], '%Y-%m-%d').date()
            except Exception:
                target_date = start_date + timedelta(weeks=12)
        else:
            target_date = start_date + timedelta(weeks=12)

    total_days = max(14, (target_date - start_date).days)
    total_weeks = max(2, math.ceil(total_days / 7))

    # Fetch exams titles
    exam_records = query_db(
        f"SELECT title FROM exams WHERE id IN ({','.join(['?']*len(exam_ids))})",
        exam_ids
    )
    exam_titles = ", ".join([e['title'] for e in exam_records])
    plan_title = f"Combined Preparation: {exam_titles}" if len(exam_records) > 1 else f"Preparation Plan: {exam_titles}"

    # 1. Collect all topics and group common topics
    all_topics = []
    seen_topic_names = set()

    for eid in exam_ids:
        subjects = query_db("SELECT id, name FROM exam_subjects WHERE exam_id = ?", (eid,))
        for sub in subjects:
            topics = query_db("SELECT id, name, estimated_hours, difficulty FROM exam_topics WHERE subject_id = ?", (sub['id'],))
            for top in topics:
                norm_name = top['name'].strip().lower()
                if norm_name not in seen_topic_names:
                    seen_topic_names.add(norm_name)
                    all_topics.append({
                        'topic_id': top['id'],
                        'topic_name': top['name'],
                        'subject_name': sub['name'],
                        'hours': float(top['estimated_hours'] or 3.0),
                        'difficulty': top['difficulty'] or 'Medium'
                    })

    if not all_topics:
        return {'success': False, 'message': 'No syllabus topics found for the selected examinations.'}

    # Adjust hours based on preparation level
    multiplier = 1.2 if preparation_level == 'Beginner' else (1.0 if preparation_level == 'Intermediate' else 0.8)
    for t in all_topics:
        t['hours'] = round(t['hours'] * multiplier, 1)

    # 2. Archive any previous active plans for this student or mark them archived
    execute_db("UPDATE study_plans SET status = 'Archived' WHERE user_id = ? AND status = 'Active'", (user_id,))

    # 3. Create new study plan in DB
    plan_id = execute_db(
        """
        INSERT INTO study_plans (user_id, title, start_date, target_date, hours_per_day, days_per_week, preparation_level, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', datetime('now'), datetime('now'))
        """,
        (user_id, plan_title, start_date.strftime('%Y-%m-%d'), target_date.strftime('%Y-%m-%d'), hours_per_day, days_per_week, preparation_level)
    )

    # 4. Schedule topics into weeks
    weekly_capacity = hours_per_day * days_per_week
    # Reserve the final 1 to 2 weeks for full revision and mock practice
    study_weeks_count = max(1, total_weeks - 2 if total_weeks >= 6 else total_weeks - 1)

    current_week = 1
    current_day = 1
    current_week_hours = 0.0

    plan_items = []

    for top in all_topics:
        if current_week > study_weeks_count:
            # Squeeze into remaining or wrap into revision weeks
            current_week = study_weeks_count

        allocated = min(top['hours'], hours_per_day)

        item_id = execute_db(
            """
            INSERT INTO study_plan_items (plan_id, week_number, day_number, subject_name, topic_id, topic_name, allocated_hours, status, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (plan_id, current_week, current_day, top['subject_name'], top['topic_id'], top['topic_name'], allocated, f"Difficulty: {top['difficulty']}")
        )

        plan_items.append({
            'id': item_id,
            'week_number': current_week,
            'day_number': current_day,
            'subject_name': top['subject_name'],
            'topic_name': top['topic_name'],
            'allocated_hours': allocated,
            'status': 'pending'
        })

        current_day += 1
        if current_day > days_per_week:
            current_day = 1
            current_week += 1

    # Add dedicated revision items for the final weeks
    for rev_week in range(study_weeks_count + 1, total_weeks + 1):
        execute_db(
            """
            INSERT INTO study_plan_items (plan_id, week_number, day_number, subject_name, topic_id, topic_name, allocated_hours, status, notes)
            VALUES (?, ?, ?, 'Comprehensive Revision & Mock Practice', NULL, ?, ?, 'pending', 'Focus on weak areas and timed tests.')
            """,
            (plan_id, rev_week, 1, f"Week {rev_week} Intensive Syllabus Revision & Full Mock Practice", weekly_capacity)
        )

    return {
        'success': True,
        'plan_id': plan_id,
        'title': plan_title,
        'total_weeks': total_weeks,
        'total_topics': len(all_topics),
        'message': f"Study plan successfully generated across {total_weeks} weeks."
    }

def get_active_study_plan(user_id: int) -> dict:
    """Fetch the active study plan and its week-by-week schedule and progress."""
    plan = query_db(
        """
        SELECT * FROM study_plans
        WHERE user_id = ? AND status = 'Active'
        ORDER BY created_at DESC LIMIT 1
        """,
        (user_id,),
        one=True
    )
    if not plan:
        return None

    items = query_db(
        """
        SELECT * FROM study_plan_items
        WHERE plan_id = ?
        ORDER BY week_number ASC, day_number ASC
        """,
        (plan['id'],)
    )

    total_items = len(items)
    completed_items = sum(1 for it in items if it['status'] == 'completed')
    revision_items = sum(1 for it in items if it['status'] == 'revision')
    pending_items = sum(1 for it in items if it['status'] == 'pending')

    progress_pct = round((completed_items / total_items * 100), 1) if total_items > 0 else 0.0

    # Group by week
    weeks = {}
    for it in items:
        w = it['week_number']
        if w not in weeks:
            weeks[w] = []
        weeks[w].append(it)

    return {
        'plan': plan,
        'items': items,
        'weeks': weeks,
        'total_items': total_items,
        'completed_items': completed_items,
        'revision_items': revision_items,
        'pending_items': pending_items,
        'progress_pct': progress_pct
    }

def update_study_item_status(user_id: int, item_id: int, new_status: str) -> bool:
    """Update topic item status and reflect in topic_progress table."""
    if new_status not in ('pending', 'completed', 'revision'):
        return False

    item = query_db(
        """
        SELECT spi.*, sp.user_id
        FROM study_plan_items spi
        JOIN study_plans sp ON spi.plan_id = sp.id
        WHERE spi.id = ? AND sp.user_id = ?
        """,
        (item_id, user_id),
        one=True
    )
    if not item:
        return False

    execute_db("UPDATE study_plan_items SET status = ? WHERE id = ?", (new_status, item_id))

    if item['topic_id']:
        # Update topic_progress
        existing_tp = query_db(
            "SELECT id, revision_count FROM topic_progress WHERE user_id = ? AND topic_id = ?",
            (user_id, item['topic_id']),
            one=True
        )
        if existing_tp:
            rev_inc = 1 if new_status == 'revision' else 0
            execute_db(
                """
                UPDATE topic_progress
                SET status = ?, revision_count = revision_count + ?, completed_at = CASE WHEN ? = 'completed' THEN datetime('now') ELSE completed_at END
                WHERE id = ?
                """,
                (new_status, rev_inc, new_status, existing_tp['id'])
            )
        else:
            execute_db(
                """
                INSERT INTO topic_progress (user_id, topic_id, status, completed_at, revision_count)
                VALUES (?, ?, ?, CASE WHEN ? = 'completed' THEN datetime('now') ELSE NULL END, ?)
                """,
                (user_id, item['topic_id'], new_status, new_status, 1 if new_status == 'revision' else 0)
            )

    return True

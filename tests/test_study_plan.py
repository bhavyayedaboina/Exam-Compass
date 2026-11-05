import pytest
from app.db import execute_db, query_db
from app.services.study_plan_engine import generate_personalized_study_plan, get_active_study_plan, update_study_item_status

def test_study_plan_generation_and_persistence(app):
    with app.app_context():
        student = query_db("SELECT id FROM users WHERE email = 'student@test.edu'", one=True)['id']
        exam = query_db("SELECT id FROM exams LIMIT 1", one=True)['id']

        result = generate_personalized_study_plan(
            user_id=student,
            exam_ids=[exam],
            start_date_str='2026-11-05',
            target_date_str='2027-02-05',
            hours_per_day=4.0,
            days_per_week=6,
            preparation_level='Beginner'
        )

        assert result['success'] is True
        plan_id = result['plan_id']
        assert plan_id is not None

        # Verify active plan retrieval
        active = get_active_study_plan(student)
        assert active is not None
        assert active['plan']['id'] == plan_id
        assert active['total_items'] > 0
        assert active['progress_pct'] == 0.0

        # Mark first item completed
        first_item = active['items'][0]
        update_ok = update_study_item_status(student, first_item['id'], 'completed')
        assert update_ok is True

        # Re-fetch and check updated progress
        updated = get_active_study_plan(student)
        assert updated['completed_items'] == 1
        assert updated['progress_pct'] > 0.0

        # Verify topic_progress record
        tp = query_db("SELECT * FROM topic_progress WHERE user_id = ?", (student,))
        assert len(tp) > 0
        assert tp[0]['status'] == 'completed'

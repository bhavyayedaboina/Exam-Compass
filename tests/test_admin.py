import pytest
from app.db import query_db, execute_db

def test_admin_exam_crud_and_verification(admin_auth, app):
    with app.app_context():
        cat = query_db("SELECT id FROM exam_categories LIMIT 1", one=True)['id']

    # 1. Create Exam
    create_res = admin_auth.post('/admin/exams/new', data={
        'title': 'Admin Created Exam',
        'code': 'ACE-101',
        'conducting_body': 'Admin Body',
        'category_id': cat,
        'exam_level': 'National',
        'difficulty_level': 'Hard',
        'description': 'Created via admin test route'
    }, follow_redirects=True)
    assert create_res.status_code == 200

    with app.app_context():
        exam = query_db("SELECT * FROM exams WHERE title = 'Admin Created Exam'", one=True)
        assert exam is not None
        assert exam['verification_status'] == 'Pending'
        eid = exam['id']

    # 2. Verify Exam with audit reason
    verify_res = admin_auth.post(f'/admin/exams/{eid}/verify', data={
        'verification_status': 'Verified',
        'reason': 'Official gazette notification cross-referenced and verified.'
    }, follow_redirects=True)
    assert verify_res.status_code == 200

    with app.app_context():
        updated_exam = query_db("SELECT * FROM exams WHERE id = ?", (eid,), one=True)
        assert updated_exam['verification_status'] == 'Verified'

        # Verify audit history
        history = query_db("SELECT * FROM exam_update_history WHERE exam_id = ?", (eid,))
        assert len(history) > 0
        assert history[-1]['new_status'] == 'Verified'

        # Verify admin activity log
        log = query_db("SELECT * FROM admin_activity_logs WHERE action = 'verify_exam'", one=True)
        assert log is not None

def test_admin_invite_generation(admin_auth, app):
    res = admin_auth.post('/admin/invitations', data={
        'email': 'newstaff@examcompass.edu',
        'role_name': 'exam_admin'
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Invitation generated" in res.data

    with app.app_context():
        invite = query_db("SELECT * FROM admin_invitations WHERE email = 'newstaff@examcompass.edu'", one=True)
        assert invite is not None
        assert invite['role_name'] == 'exam_admin'
        assert invite['is_used'] == 0

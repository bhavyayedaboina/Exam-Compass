import pytest
from app.db import execute_db, query_db

def test_exam_search_and_discovery(client, app):
    with app.app_context():
        # Insert a test exam
        cat = query_db("SELECT id FROM exam_categories WHERE slug = 'engineering'", one=True)
        eid = execute_db(
            """
            INSERT INTO exams (title, slug, code, conducting_body, category_id, description, verification_status)
            VALUES ('GATE CS Test Exam', 'gate-cs-test', 'GATE-TEST', 'IIT Body', ?, 'Test description', 'Verified')
            """,
            (cat['id'],)
        )
        execute_db(
            """
            INSERT INTO eligibility_criteria (exam_id, min_qualification, eligible_streams, verification_status)
            VALUES (?, 'Bachelor', 'Computer Science & Engineering', 'Verified')
            """,
            (eid,)
        )

    # API Search
    res = client.get('/api/exams/search?q=GATE')
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    assert data['count'] >= 1
    assert any('GATE CS Test Exam' in e['title'] for e in data['exams'])

def test_exam_details_view(client, app):
    with app.app_context():
        exam = query_db("SELECT slug FROM exams LIMIT 1", one=True)
        slug = exam['slug']

    res = client.get(f'/exam/{slug}')
    assert res.status_code == 200
    assert b"Conducting Body" in res.data
    assert b"Syllabus" in res.data

def test_save_and_select_exam_toggles(student_auth, app):
    with app.app_context():
        exam = query_db("SELECT id FROM exams LIMIT 1", one=True)
        eid = exam['id']

    # Toggle Save
    res1 = student_auth.post(f'/api/exams/{eid}/save-toggle')
    assert res1.status_code == 200
    assert res1.get_json()['saved'] is True

    # Toggle Target
    res2 = student_auth.post(f'/api/exams/{eid}/select-toggle')
    assert res2.status_code == 200
    assert res2.get_json()['selected'] is True

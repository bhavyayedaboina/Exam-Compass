import pytest
from app.db import execute_db, query_db
from app.services.eligibility_engine import check_student_eligibility

def test_eligibility_confirmed_eligible(app):
    with app.app_context():
        student = query_db("SELECT id FROM users WHERE email = 'student@test.edu'", one=True)
        cat = query_db("SELECT id FROM exam_categories LIMIT 1", one=True)

        eid = execute_db(
            """
            INSERT INTO exams (title, slug, conducting_body, category_id, verification_status)
            VALUES ('Verified Exam 1', 'ver-exam-1', 'Agency', ?, 'Verified')
            """,
            (cat['id'],)
        )
        execute_db(
            """
            INSERT INTO eligibility_criteria (exam_id, min_age, max_age, min_qualification, eligible_streams, verification_status)
            VALUES (?, 21, 32, 'Bachelor', 'Computer Science & Engineering', 'Verified')
            """,
            (eid,)
        )

        result = check_student_eligibility(student['id'], eid)
        assert result['status'] == 'Eligible'
        assert len(result['criteria_satisfied']) >= 2
        assert len(result['criteria_failed']) == 0
        assert len(result['missing_info']) == 0

def test_eligibility_not_eligible_due_to_age(app):
    with app.app_context():
        student = query_db("SELECT id FROM users WHERE email = 'student@test.edu'", one=True)
        cat = query_db("SELECT id FROM exam_categories LIMIT 1", one=True)

        # Student born in 2000 is ~26 years old
        eid = execute_db(
            """
            INSERT INTO exams (title, slug, conducting_body, category_id, verification_status)
            VALUES ('Strict Age Exam', 'strict-age-exam', 'Agency', ?, 'Verified')
            """,
            (cat['id'],)
        )
        execute_db(
            """
            INSERT INTO eligibility_criteria (exam_id, min_age, max_age, min_qualification, eligible_streams, verification_status)
            VALUES (?, 18, 22, 'Bachelor', 'Any', 'Verified')
            """,
            (eid,)
        )

        result = check_student_eligibility(student['id'], eid)
        assert result['status'] == 'Not Eligible'
        assert len(result['criteria_failed']) > 0

def test_eligibility_more_info_required_when_unverified(app):
    with app.app_context():
        student = query_db("SELECT id FROM users WHERE email = 'student@test.edu'", one=True)
        cat = query_db("SELECT id FROM exam_categories LIMIT 1", one=True)

        eid = execute_db(
            """
            INSERT INTO exams (title, slug, conducting_body, category_id, verification_status)
            VALUES ('Unverified Criteria Exam', 'unver-exam', 'Agency', ?, 'Pending')
            """,
            (cat['id'],)
        )
        # Eligibility criteria with Pending status
        execute_db(
            """
            INSERT INTO eligibility_criteria (exam_id, min_age, max_age, min_qualification, verification_status)
            VALUES (?, 21, 30, 'Bachelor', 'Pending')
            """,
            (eid,)
        )

        result = check_student_eligibility(student['id'], eid)
        # Strict business rule: Must be 'More Information Required'
        assert result['status'] == 'More Information Required'
        assert len(result['pending_or_outdated']) > 0

def test_eligibility_more_info_required_when_profile_missing_dob(app):
    with app.app_context():
        cat = query_db("SELECT id FROM exam_categories LIMIT 1", one=True)
        # Create student without DOB
        sid = execute_db(
            "INSERT INTO users (email, password_hash, full_name, role) VALUES ('nodob@test.edu', 'hash', 'No DOB', 'student')"
        )
        execute_db(
            "INSERT INTO student_profiles (user_id, qualification, degree_stream, dob) VALUES (?, 'Bachelor', 'Computer Science', NULL)",
            (sid,)
        )

        eid = execute_db(
            "INSERT INTO exams (title, slug, conducting_body, category_id, verification_status) VALUES ('Age Check Exam', 'age-check-exam', 'Agency', ?, 'Verified')",
            (cat['id'],)
        )
        execute_db(
            "INSERT INTO eligibility_criteria (exam_id, min_age, max_age, verification_status) VALUES (?, 18, 30, 'Verified')",
            (eid,)
        )

        result = check_student_eligibility(sid, eid)
        assert result['status'] == 'More Information Required'
        assert any('Date of Birth is missing' in m for m in result['missing_info'])

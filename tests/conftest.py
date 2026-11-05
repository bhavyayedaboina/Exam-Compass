import os
import pytest
from app import create_app
from app.db import init_db, get_db, execute_db
from app.services.auth_service import register_student, create_super_admin

@pytest.fixture
def app():
    # Use testing config with an isolated test SQLite database
    test_app = create_app('testing')
    with test_app.app_context():
        init_db(test_app)
        db = get_db()

        # Insert test categories
        c1 = execute_db("INSERT OR IGNORE INTO exam_categories (name, slug, description) VALUES ('Engineering', 'engineering', 'Engg exams')")
        c2 = execute_db("INSERT OR IGNORE INTO exam_categories (name, slug, description) VALUES ('Staff Selection', 'ssc', 'SSC exams')")

        # Create sample base exam for test suite
        e1 = execute_db(
            """
            INSERT INTO exams (title, slug, code, conducting_body, category_id, description, verification_status)
            VALUES ('GATE CS Fixture Exam', 'gate-cs-fixture', 'GATE-FIX', 'IIT Body', ?, 'Standard test exam', 'Verified')
            """,
            (c1,)
        )
        execute_db(
            """
            INSERT INTO eligibility_criteria (exam_id, min_age, max_age, min_qualification, eligible_streams, verification_status)
            VALUES (?, 18, 35, 'Bachelor', 'Computer Science & Engineering', 'Verified')
            """,
            (e1,)
        )
        s1 = execute_db("INSERT INTO exam_subjects (exam_id, name) VALUES (?, 'Computer Science')", (e1,))
        execute_db("INSERT INTO exam_topics (subject_id, name, estimated_hours) VALUES (?, 'Algorithms', 4)", (s1,))
        execute_db("INSERT INTO exam_topics (subject_id, name, estimated_hours) VALUES (?, 'Data Structures', 4)", (s1,))

        # Create second exam
        e2 = execute_db(
            """
            INSERT INTO exams (title, slug, code, conducting_body, category_id, description, verification_status)
            VALUES ('SSC CGL Fixture Exam', 'ssc-cgl-fixture', 'SSC-FIX', 'SSC Body', ?, 'Standard SSC exam', 'Verified')
            """,
            (c2,)
        )
        s2 = execute_db("INSERT INTO exam_subjects (exam_id, name) VALUES (?, 'Quantitative Aptitude')", (e2,))
        execute_db("INSERT INTO exam_topics (subject_id, name, estimated_hours) VALUES (?, 'Arithmetic', 4)", (s2,))

        # Create test super admin
        create_super_admin("admin@test.edu", "AdminPass123!", "Admin Tester")

        # Create test student
        success, res = register_student("student@test.edu", "StudentPass123!", "Student Tester")
        student_id = res['user_id']
        # Mark student verified
        db.execute("UPDATE users SET is_verified = 1 WHERE id = ?", (student_id,))
        # Update student profile
        db.execute(
            """
            UPDATE student_profiles
            SET qualification = 'Bachelor', degree_stream = 'Computer Science & Engineering',
                dob = '2000-01-15', category = 'General', preferred_categories = '["Engineering"]',
                career_interests = 'Software, PSUs'
            WHERE user_id = ?
            """,
            (student_id,)
        )
        db.commit()

    yield test_app

    # Teardown test database file
    test_db_path = test_app.config['DATABASE']
    if os.path.exists(test_db_path):
        try:
            os.remove(test_db_path)
        except OSError:
            pass

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def student_auth(client):
    """Helper to log in as a student."""
    client.post('/login', data={'email': 'student@test.edu', 'password': 'StudentPass123!'}, follow_redirects=True)
    return client

@pytest.fixture
def admin_auth(client):
    """Helper to log in as an administrator."""
    client.post('/admin/login', data={'email': 'admin@test.edu', 'password': 'AdminPass123!'}, follow_redirects=True)
    return client

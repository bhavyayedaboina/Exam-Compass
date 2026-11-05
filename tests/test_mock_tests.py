import pytest
from app.db import execute_db, query_db
from app.services.test_engine import (
    start_test_attempt, evaluate_and_submit_test,
    get_test_attempt_review, get_student_performance_analytics
)

def test_mock_test_evaluation_with_negative_marking(app):
    with app.app_context():
        student = query_db("SELECT id FROM users WHERE email = 'student@test.edu'", one=True)['id']
        exam = query_db("SELECT id FROM exams LIMIT 1", one=True)['id']
        sub = query_db("SELECT id FROM exam_subjects WHERE exam_id = ? LIMIT 1", (exam,), one=True)
        sub_id = sub['id'] if sub else None

        # Create test
        test_id = execute_db(
            """
            INSERT INTO mock_tests (exam_id, subject_id, title, test_type, duration_minutes, marks_per_question, negative_marking, is_published)
            VALUES (?, ?, 'Evaluation Test', 'Subject Wise', 30, 2.0, 0.5, 1)
            """,
            (exam, sub_id)
        )

        # Question 1
        q1 = execute_db(
            "INSERT INTO questions (test_id, subject_id, question_text, marks, negative_marks) VALUES (?, ?, 'Q1 Text', 2.0, 0.5)",
            (test_id, sub_id)
        )
        opt1_a = execute_db("INSERT INTO question_options (question_id, option_letter, option_text, is_correct) VALUES (?, 'A', 'Correct Opt', 1)", (q1,))
        opt1_b = execute_db("INSERT INTO question_options (question_id, option_letter, option_text, is_correct) VALUES (?, 'B', 'Wrong Opt', 0)", (q1,))

        # Question 2
        q2 = execute_db(
            "INSERT INTO questions (test_id, subject_id, question_text, marks, negative_marks) VALUES (?, ?, 'Q2 Text', 2.0, 0.5)",
            (test_id, sub_id)
        )
        opt2_a = execute_db("INSERT INTO question_options (question_id, option_letter, option_text, is_correct) VALUES (?, 'A', 'Wrong Opt', 0)", (q2,))
        opt2_b = execute_db("INSERT INTO question_options (question_id, option_letter, option_text, is_correct) VALUES (?, 'B', 'Correct Opt', 1)", (q2,))

        # Start attempt
        attempt_id = start_test_attempt(student, test_id)

        # Answer Q1 correctly, Q2 incorrectly
        answers = {
            q1: opt1_a,
            q2: opt2_a
        }

        eval_res = evaluate_and_submit_test(student, attempt_id, answers, time_taken_seconds=300)
        assert eval_res['success'] is True
        # Q1 (+2.0) + Q2 (-0.5) = 1.5 total score
        assert eval_res['score'] == 1.5
        assert eval_res['correct_count'] == 1
        assert eval_res['incorrect_count'] == 1
        assert eval_res['accuracy'] == 50.0

        # Attempting to re-submit must be blocked
        re_eval = evaluate_and_submit_test(student, attempt_id, answers)
        assert re_eval['success'] is False
        assert "already been submitted" in re_eval['message']

        # Check performance analytics
        perf = get_student_performance_analytics(student)
        assert perf['has_data'] is True
        assert perf['total_attempts'] >= 1
        assert len(perf['subject_breakdown']) >= 1

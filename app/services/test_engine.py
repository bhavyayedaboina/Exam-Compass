from app.db import query_db, execute_db

def get_test_for_student(test_id: int):
    """Fetches test details and questions without revealing correct answer flags to students."""
    test = query_db(
        """
        SELECT t.*, e.title as exam_title, s.name as subject_name
        FROM mock_tests t
        JOIN exams e ON t.exam_id = e.id
        LEFT JOIN exam_subjects s ON t.subject_id = s.id
        WHERE t.id = ? AND t.is_published = 1
        """,
        (test_id,),
        one=True
    )
    if not test:
        return None

    questions = query_db(
        """
        SELECT q.id, q.question_text, q.marks, q.negative_marks, q.difficulty,
               s.name as subject_name, tp.name as topic_name
        FROM questions q
        LEFT JOIN exam_subjects s ON q.subject_id = s.id
        LEFT JOIN exam_topics tp ON q.topic_id = tp.id
        WHERE q.test_id = ?
        ORDER BY q.id ASC
        """,
        (test_id,)
    )

    for q in questions:
        # Fetch options WITHOUT is_correct flag
        opts = query_db(
            "SELECT id, option_letter, option_text FROM question_options WHERE question_id = ? ORDER BY option_letter ASC",
            (q['id'],)
        )
        q['options'] = opts

    test['questions'] = questions
    return test

def start_test_attempt(user_id: int, test_id: int) -> int:
    """Creates a new in-progress attempt for the student."""
    attempt_id = execute_db(
        """
        INSERT INTO test_attempts (user_id, test_id, score, total_marks, percentage, accuracy, time_taken_seconds, status, started_at)
        VALUES (?, ?, 0, 0, 0, 0, 0, 'in_progress', datetime('now'))
        """,
        (user_id, test_id)
    )
    return attempt_id

def evaluate_and_submit_test(user_id: int, attempt_id: int, answers_dict: dict, time_taken_seconds: int = 0) -> dict:
    """
    Evaluates student answers strictly on the server:
    - Calculates marks, negative marks, accuracy, percentage
    - Persists answers to student_answers
    - Marks attempt as completed
    - Prevents changing answers after submission
    """
    attempt = query_db(
        "SELECT * FROM test_attempts WHERE id = ? AND user_id = ?",
        (attempt_id, user_id),
        one=True
    )
    if not attempt:
        return {'success': False, 'message': 'Attempt record not found.'}
    if attempt['status'] == 'completed':
        return {'success': False, 'message': 'This test attempt has already been submitted and finalized.'}

    test_id = attempt['test_id']
    test = query_db("SELECT * FROM mock_tests WHERE id = ?", (test_id,), one=True)
    if not test:
        return {'success': False, 'message': 'Test details not found.'}

    questions = query_db("SELECT * FROM questions WHERE test_id = ?", (test_id,))

    total_possible_marks = 0.0
    earned_score = 0.0
    correct_count = 0
    incorrect_count = 0
    unattempted_count = 0

    for q in questions:
        qid = q['id']
        q_marks = float(q['marks'] or test['marks_per_question'] or 1.0)
        q_neg = float(q['negative_marks'] if q['negative_marks'] is not None else (test['negative_marking'] or 0.0))
        total_possible_marks += q_marks

        # Selected option id from student (keys might be strings in json: "qid")
        selected_opt_id = answers_dict.get(str(qid)) or answers_dict.get(qid)

        if not selected_opt_id:
            unattempted_count += 1
            execute_db(
                """
                INSERT INTO student_answers (attempt_id, question_id, selected_option_id, is_correct, marks_awarded, time_spent_seconds)
                VALUES (?, ?, NULL, 0, 0, 0)
                """,
                (attempt_id, qid)
            )
        else:
            # Check correctness against question_options
            option = query_db(
                "SELECT is_correct FROM question_options WHERE id = ? AND question_id = ?",
                (selected_opt_id, qid),
                one=True
            )
            is_correct = bool(option and option['is_correct'])

            if is_correct:
                correct_count += 1
                awarded = q_marks
                earned_score += awarded
            else:
                incorrect_count += 1
                awarded = -q_neg
                earned_score += awarded

            execute_db(
                """
                INSERT INTO student_answers (attempt_id, question_id, selected_option_id, is_correct, marks_awarded, time_spent_seconds)
                VALUES (?, ?, ?, ?, ?, 0)
                """,
                (attempt_id, qid, selected_opt_id, 1 if is_correct else 0, awarded)
            )

    # Floor score at 0 if desired or keep negative according to exam rules (we allow raw calculation)
    percentage = round((earned_score / total_possible_marks * 100), 2) if total_possible_marks > 0 else 0.0
    attempted_count = correct_count + incorrect_count
    accuracy = round((correct_count / attempted_count * 100), 2) if attempted_count > 0 else 0.0

    execute_db(
        """
        UPDATE test_attempts
        SET score = ?,
            total_marks = ?,
            percentage = ?,
            accuracy = ?,
            time_taken_seconds = ?,
            status = 'completed',
            completed_at = datetime('now')
        WHERE id = ?
        """,
        (round(earned_score, 2), total_possible_marks, percentage, accuracy, time_taken_seconds, attempt_id)
    )

    return {
        'success': True,
        'attempt_id': attempt_id,
        'score': round(earned_score, 2),
        'total_marks': total_possible_marks,
        'percentage': percentage,
        'accuracy': accuracy,
        'correct_count': correct_count,
        'incorrect_count': incorrect_count,
        'unattempted_count': unattempted_count
    }

def get_test_attempt_review(attempt_id: int, user_id: int = None):
    """Fetch full review with explanations, answers chosen, and correct choices."""
    query = """
        SELECT a.*, t.title as test_title, t.passing_percentage, e.title as exam_title
        FROM test_attempts a
        JOIN mock_tests t ON a.test_id = t.id
        JOIN exams e ON t.exam_id = e.id
        WHERE a.id = ?
    """
    params = [attempt_id]
    if user_id:
        query += " AND a.user_id = ?"
        params.append(user_id)

    attempt = query_db(query, params, one=True)
    if not attempt:
        return None

    student_answers = query_db(
        """
        SELECT sa.*, q.question_text, q.explanation, q.marks, q.negative_marks,
               s.name as subject_name
        FROM student_answers sa
        JOIN questions q ON sa.question_id = q.id
        LEFT JOIN exam_subjects s ON q.subject_id = s.id
        WHERE sa.attempt_id = ?
        ORDER BY q.id ASC
        """,
        (attempt_id,)
    )

    for sa in student_answers:
        opts = query_db(
            "SELECT id, option_letter, option_text, is_correct FROM question_options WHERE question_id = ? ORDER BY option_letter ASC",
            (sa['question_id'],)
        )
        sa['options'] = opts

    attempt['review_questions'] = student_answers
    return attempt

def get_student_performance_analytics(user_id: int) -> dict:
    """Computes comprehensive performance trends, weak subjects, and revision recommendations."""
    attempts = query_db(
        """
        SELECT a.*, t.title as test_title, e.title as exam_title
        FROM test_attempts a
        JOIN mock_tests t ON a.test_id = t.id
        JOIN exams e ON t.exam_id = e.id
        WHERE a.user_id = ? AND a.status = 'completed'
        ORDER BY a.completed_at ASC
        """,
        (user_id,)
    )

    if not attempts:
        return {
            'has_data': False,
            'message': 'No completed test attempts recorded yet. Take mock tests to see comprehensive performance analysis.'
        }

    total_attempts = len(attempts)
    avg_score = round(sum(a['score'] for a in attempts) / total_attempts, 2)
    avg_percentage = round(sum(a['percentage'] for a in attempts) / total_attempts, 2)
    avg_accuracy = round(sum(a['accuracy'] for a in attempts) / total_attempts, 2)

    # Subject-wise performance analysis
    subject_stats = query_db(
        """
        SELECT s.name as subject_name,
               COUNT(sa.id) as total_questions,
               SUM(sa.is_correct) as correct_questions,
               SUM(sa.marks_awarded) as total_marks_earned
        FROM student_answers sa
        JOIN test_attempts a ON sa.attempt_id = a.id
        JOIN questions q ON sa.question_id = q.id
        JOIN exam_subjects s ON q.subject_id = s.id
        WHERE a.user_id = ? AND a.status = 'completed'
        GROUP BY s.id, s.name
        """,
        (user_id,)
    )

    strong_subjects = []
    weak_subjects = []
    subject_breakdown = []

    for ss in subject_stats:
        total_q = ss['total_questions']
        corr_q = ss['correct_questions'] or 0
        acc = round((corr_q / total_q * 100), 1) if total_q > 0 else 0.0

        item = {
            'subject_name': ss['subject_name'],
            'total_questions': total_q,
            'correct_questions': corr_q,
            'accuracy': acc
        }
        subject_breakdown.append(item)

        # Weak area threshold: accuracy < 50% with at least 3 questions attempted
        if total_q >= 3 and acc < 50.0:
            weak_subjects.append(item)
        elif total_q >= 3 and acc >= 70.0:
            strong_subjects.append(item)

    # Actionable revision recommendations
    recommendations = []
    for ws in weak_subjects:
        recommendations.append(
            f"Prioritize dedicated revision in '{ws['subject_name']}' (Current accuracy: {ws['accuracy']}%). Practice subject-specific mock tests and review fundamental concepts."
        )

    if not recommendations and total_attempts > 0:
        recommendations.append("Consistent performance observed across subjects. Continue regular timed full-length mock tests to maintain accuracy and build exam endurance.")

    return {
        'has_data': True,
        'total_attempts': total_attempts,
        'avg_score': avg_score,
        'avg_percentage': avg_percentage,
        'avg_accuracy': avg_accuracy,
        'subject_breakdown': subject_breakdown,
        'strong_subjects': strong_subjects,
        'weak_subjects': weak_subjects,
        'recommendations': recommendations,
        'attempts_history': attempts
    }

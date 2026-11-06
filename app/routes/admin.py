from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from app.utils.auth_decorators import admin_required
from app.db import query_db, execute_db
from app.utils.security import log_admin_activity
from app.utils.upload_handler import save_uploaded_pdf
from app.services.auth_service import create_admin_invitation
from app.services.notification_service import create_notification
import re

bp = Blueprint('admin', __name__, url_prefix='/admin')

@bp.before_request
@admin_required()
def require_admin():
    """Ensure administrator access."""
    pass

@bp.route('/dashboard')
def dashboard():
    """Admin Dashboard: Metrics, pending verification items, recent activity logs."""
    total_students = query_db("SELECT COUNT(*) as c FROM users WHERE role = 'student'", one=True)['c']
    active_students = query_db("SELECT COUNT(*) as c FROM users WHERE role = 'student' AND is_active = 1", one=True)['c']
    total_exams = query_db("SELECT COUNT(*) as c FROM exams", one=True)['c']
    total_resources = query_db("SELECT COUNT(*) as c FROM resources", one=True)['c']
    total_tests = query_db("SELECT COUNT(*) as c FROM mock_tests", one=True)['c']
    pending_verifications = query_db("SELECT COUNT(*) as c FROM exams WHERE verification_status = 'Pending'", one=True)['c']
    pending_resources = query_db("SELECT COUNT(*) as c FROM resources WHERE verification_status = 'Pending'", one=True)['c']
    pending_reports = query_db("SELECT COUNT(*) as c FROM resource_reports WHERE status = 'Pending'", one=True)['c']
    pending_feedback = query_db("SELECT COUNT(*) as c FROM student_feedback WHERE status = 'Pending'", one=True)['c']

    recent_activities = query_db(
        """
        SELECT l.*, u.full_name as admin_name, u.role as admin_role
        FROM admin_activity_logs l
        LEFT JOIN users u ON l.admin_id = u.id
        ORDER BY l.created_at DESC LIMIT 10
        """
    )

    return render_template(
        'admin/dashboard.html',
        total_students=total_students,
        active_students=active_students,
        total_exams=total_exams,
        total_resources=total_resources,
        total_tests=total_tests,
        pending_verifications=pending_verifications,
        pending_resources=pending_resources,
        pending_reports=pending_reports,
        pending_feedback=pending_feedback,
        recent_activities=recent_activities
    )

# --- EXAM MANAGEMENT ---

@bp.route('/exams')
@admin_required(['super_admin', 'exam_admin'])
def exams_list():
    """List all exams with status and management options."""
    exams = query_db(
        """
        SELECT e.*, c.name as category_name,
               (SELECT COUNT(*) FROM exam_subjects WHERE exam_id = e.id) as subjects_count,
               (SELECT COUNT(*) FROM exam_dates WHERE exam_id = e.id) as dates_count
        FROM exams e
        JOIN exam_categories c ON e.category_id = c.id
        ORDER BY e.created_at DESC
        """
    )
    categories = query_db("SELECT * FROM exam_categories ORDER BY name ASC")
    return render_template('admin/exams.html', exams=exams, categories=categories)

@bp.route('/exams/new', methods=['GET', 'POST'])
@admin_required(['super_admin', 'exam_admin'])
def exam_create():
    """Create a new exam."""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        slug = request.form.get('slug', '').strip() or re.sub(r'[^a-zA-Z0-9-]', '-', title.lower()).strip('-')
        code = request.form.get('code', '').strip()
        conducting_body = request.form.get('conducting_body', '').strip()
        category_id = request.form.get('category_id')
        description = request.form.get('description', '').strip()
        official_website = request.form.get('official_website', '').strip()
        notification_url = request.form.get('notification_url', '').strip()
        application_url = request.form.get('application_url', '').strip()
        exam_level = request.form.get('exam_level', 'National')
        difficulty_level = request.form.get('difficulty_level', 'Medium')
        benefits_career = request.form.get('benefits_career', '').strip()

        if not title or not conducting_body or not category_id:
            flash('Title, conducting body, and category are required.', 'danger')
            return redirect(url_for('admin.exam_create'))

        # Check slug uniqueness
        existing_slug = query_db("SELECT id FROM exams WHERE slug = ?", (slug,), one=True)
        if existing_slug:
            slug = f"{slug}-{query_db('SELECT COUNT(*) as c FROM exams', one=True)['c'] + 1}"

        exam_id = execute_db(
            """
            INSERT INTO exams (title, slug, code, conducting_body, category_id, description,
                               official_website, notification_url, application_url, exam_level,
                               difficulty_level, verification_status, benefits_career, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?, datetime('now'), datetime('now'))
            """,
            (title, slug, code, conducting_body, category_id, description, official_website, notification_url, application_url, exam_level, difficulty_level, benefits_career)
        )

        # Default eligibility row
        execute_db("INSERT INTO eligibility_criteria (exam_id, verification_status) VALUES (?, 'Pending')", (exam_id,))

        log_admin_activity(session['user_id'], "create_exam", "exams", exam_id, f"Created exam '{title}'")
        flash(f"Examination '{title}' created successfully! Now configure its syllabus and eligibility.", 'success')
        return redirect(url_for('admin.exam_edit', exam_id=exam_id))

    categories = query_db("SELECT * FROM exam_categories ORDER BY name ASC")
    return render_template('admin/exam_create.html', categories=categories)

@bp.route('/exams/<int:exam_id>/edit', methods=['GET', 'POST'])
@admin_required(['super_admin', 'exam_admin'])
def exam_edit(exam_id):
    """Edit exam basic info, eligibility, syllabus, dates, stages."""
    exam = query_db("SELECT * FROM exams WHERE id = ?", (exam_id,), one=True)
    if not exam:
        flash('Exam not found.', 'danger')
        return redirect(url_for('admin.exams_list'))

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_basic':
            title = request.form.get('title', '').strip()
            conducting_body = request.form.get('conducting_body', '').strip()
            category_id = request.form.get('category_id')
            description = request.form.get('description', '').strip()
            official_website = request.form.get('official_website', '').strip()
            notification_url = request.form.get('notification_url', '').strip()
            application_url = request.form.get('application_url', '').strip()
            exam_level = request.form.get('exam_level')
            difficulty_level = request.form.get('difficulty_level')
            benefits_career = request.form.get('benefits_career')

            execute_db(
                """
                UPDATE exams
                SET title = ?, conducting_body = ?, category_id = ?, description = ?,
                    official_website = ?, notification_url = ?, application_url = ?,
                    exam_level = ?, difficulty_level = ?, benefits_career = ?, updated_at = datetime('now')
                WHERE id = ?
                """,
                (title, conducting_body, category_id, description, official_website, notification_url, application_url, exam_level, difficulty_level, benefits_career, exam_id)
            )
            log_admin_activity(session['user_id'], "update_exam_basic", "exams", exam_id, f"Updated basic info for {title}")
            flash('Basic exam details updated.', 'success')

        elif action == 'update_eligibility':
            min_age = request.form.get('min_age') or None
            max_age = request.form.get('max_age') or None
            min_qualification = request.form.get('min_qualification')
            eligible_streams = request.form.get('eligible_streams')
            category_relaxations = request.form.get('category_relaxations_json')
            min_percentage = request.form.get('min_percentage') or None
            notes = request.form.get('notes')

            existing = query_db("SELECT id FROM eligibility_criteria WHERE exam_id = ?", (exam_id,), one=True)
            if existing:
                execute_db(
                    """
                    UPDATE eligibility_criteria
                    SET min_age = ?, max_age = ?, min_qualification = ?, eligible_streams = ?,
                        category_relaxations_json = ?, min_percentage = ?, notes = ?
                    WHERE exam_id = ?
                    """,
                    (min_age, max_age, min_qualification, eligible_streams, category_relaxations, min_percentage, notes, exam_id)
                )
            else:
                execute_db(
                    """
                    INSERT INTO eligibility_criteria (exam_id, min_age, max_age, min_qualification, eligible_streams, category_relaxations_json, min_percentage, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (exam_id, min_age, max_age, min_qualification, eligible_streams, category_relaxations, min_percentage, notes)
                )
            log_admin_activity(session['user_id'], "update_eligibility", "eligibility_criteria", exam_id, "Updated eligibility criteria")
            flash('Eligibility criteria updated.', 'success')

        elif action == 'add_subject':
            sub_name = request.form.get('subject_name', '').strip()
            code = request.form.get('subject_code', '').strip()
            weightage = request.form.get('weightage_marks', 0)
            if sub_name:
                execute_db(
                    "INSERT INTO exam_subjects (exam_id, name, code, weightage_marks) VALUES (?, ?, ?, ?)",
                    (exam_id, sub_name, code, weightage)
                )
                flash(f"Subject '{sub_name}' added.", 'success')

        elif action == 'add_topic':
            subject_id = request.form.get('subject_id')
            topic_name = request.form.get('topic_name', '').strip()
            hours = request.form.get('estimated_hours', 4)
            diff = request.form.get('topic_difficulty', 'Medium')
            if subject_id and topic_name:
                execute_db(
                    "INSERT INTO exam_topics (subject_id, name, estimated_hours, difficulty) VALUES (?, ?, ?, ?)",
                    (subject_id, topic_name, hours, diff)
                )
                flash(f"Topic '{topic_name}' added to subject.", 'success')

        elif action == 'add_date':
            event_name = request.form.get('event_name', '').strip()
            event_date = request.form.get('event_date')
            date_type = request.form.get('date_type', 'Tentative')
            desc = request.form.get('date_description', '')
            if event_name and event_date:
                execute_db(
                    "INSERT INTO exam_dates (exam_id, event_name, event_date, date_type, description) VALUES (?, ?, ?, ?, ?)",
                    (exam_id, event_name, event_date, date_type, desc)
                )
                flash(f"Date for '{event_name}' added.", 'success')

        elif action == 'add_stage':
            stage_order = request.form.get('stage_order', 1)
            stage_name = request.form.get('stage_name', '').strip()
            mode = request.form.get('stage_mode', 'Online CBT')
            desc = request.form.get('stage_description', '')
            if stage_name:
                execute_db(
                    "INSERT INTO exam_stages (exam_id, stage_order, stage_name, mode, description) VALUES (?, ?, ?, ?, ?)",
                    (exam_id, stage_order, stage_name, mode, desc)
                )
                flash(f"Selection stage '{stage_name}' added.", 'success')

        return redirect(url_for('admin.exam_edit', exam_id=exam_id))

    # Fetch all details for viewing
    categories = query_db("SELECT * FROM exam_categories ORDER BY name ASC")
    eligibility = query_db("SELECT * FROM eligibility_criteria WHERE exam_id = ?", (exam_id,), one=True)
    subjects = query_db("SELECT * FROM exam_subjects WHERE exam_id = ?", (exam_id,))
    for sub in subjects:
        sub['topics'] = query_db("SELECT * FROM exam_topics WHERE subject_id = ?", (sub['id'],))
    dates = query_db("SELECT * FROM exam_dates WHERE exam_id = ? ORDER BY event_date ASC", (exam_id,))
    stages = query_db("SELECT * FROM exam_stages WHERE exam_id = ? ORDER BY stage_order ASC", (exam_id,))

    return render_template(
        'admin/exam_edit.html',
        exam=exam,
        categories=categories,
        eligibility=eligibility,
        subjects=subjects,
        dates=dates,
        stages=stages
    )

@bp.route('/exams/<int:exam_id>/verify', methods=['POST'])
@admin_required(['super_admin', 'exam_admin'])
def exam_verify(exam_id):
    """Approve, reject, or mark exam verified/outdated with reason and history logging."""
    exam = query_db("SELECT * FROM exams WHERE id = ?", (exam_id,), one=True)
    if not exam:
        flash('Exam not found.', 'danger')
        return redirect(url_for('admin.exams_list'))

    new_status = request.form.get('verification_status')
    reason = request.form.get('reason', '').strip()
    admin_id = session['user_id']

    if new_status in ('Verified', 'Pending', 'Rejected', 'Outdated'):
        prev_status = exam['verification_status']
        execute_db(
            """
            UPDATE exams
            SET verification_status = ?, last_verified_date = date('now'), verified_by = ?, updated_at = datetime('now')
            WHERE id = ?
            """,
            (new_status, admin_id, exam_id)
        )
        # Also sync eligibility status if verified
        execute_db(
            "UPDATE eligibility_criteria SET verification_status = ? WHERE exam_id = ?",
            (new_status, exam_id)
        )

        execute_db(
            """
            INSERT INTO exam_update_history (exam_id, admin_id, change_type, previous_status, new_status, reason, created_at)
            VALUES (?, ?, 'status_change', ?, ?, ?, datetime('now'))
            """,
            (exam_id, admin_id, prev_status, new_status, reason)
        )

        log_admin_activity(admin_id, "verify_exam", "exams", exam_id, f"Changed status from {prev_status} to {new_status}. Reason: {reason}")
        flash(f"Examination verification status updated to '{new_status}'.", 'success')

    return redirect(url_for('admin.exam_edit', exam_id=exam_id))

@bp.route('/exams/<int:exam_id>/delete', methods=['POST'])
@admin_required(['super_admin', 'exam_admin'])
def exam_delete(exam_id):
    """Delete an examination record."""
    exam = query_db("SELECT title FROM exams WHERE id = ?", (exam_id,), one=True)
    if exam:
        execute_db("DELETE FROM exams WHERE id = ?", (exam_id,))
        log_admin_activity(session['user_id'], "delete_exam", "exams", exam_id, f"Deleted exam '{exam['title']}'")
        flash(f"Exam '{exam['title']}' was deleted successfully.", 'info')
    return redirect(url_for('admin.exams_list'))

# --- RESOURCE MANAGEMENT ---

@bp.route('/resources')
@admin_required(['super_admin', 'content_admin'])
def resources_list():
    """List learning resources with verification controls."""
    resources = query_db(
        """
        SELECT r.*, e.title as exam_title, s.name as subject_name
        FROM resources r
        JOIN exams e ON r.exam_id = e.id
        LEFT JOIN exam_subjects s ON r.subject_id = s.id
        ORDER BY r.created_at DESC
        """
    )
    exams = query_db("SELECT id, title FROM exams ORDER BY title ASC")
    reports = query_db(
        """
        SELECT rr.*, r.title as resource_title, u.email as student_email
        FROM resource_reports rr
        JOIN resources r ON rr.resource_id = r.id
        JOIN users u ON rr.user_id = u.id
        WHERE rr.status = 'Pending'
        ORDER BY rr.created_at DESC
        """
    )
    return render_template('admin/resources.html', resources=resources, exams=exams, reports=reports)

@bp.route('/resources/create', methods=['POST'])
@admin_required(['super_admin', 'content_admin'])
def resource_create():
    """Add a new learning resource (PDF or External/YouTube link)."""
    exam_id = request.form.get('exam_id')
    subject_id = request.form.get('subject_id') or None
    title = request.form.get('title', '').strip()
    resource_type = request.form.get('resource_type', 'PDF Notes')
    external_url = request.form.get('external_url', '').strip()
    is_paid = 1 if request.form.get('is_paid') else 0
    price = request.form.get('price', 0.0)
    author_source = request.form.get('author_source', '').strip()
    year = request.form.get('year') or None

    file_path = None
    if resource_type in ('PDF Notes', 'PYQ') and 'pdf_file' in request.files:
        file = request.files['pdf_file']
        if file and file.filename != '':
            try:
                file_path = save_uploaded_pdf(file)
            except ValueError as e:
                flash(str(e), 'danger')
                return redirect(url_for('admin.resources_list'))

    res_id = execute_db(
        """
        INSERT INTO resources (exam_id, subject_id, title, resource_type, file_path, external_url,
                               is_paid, price, author_source, year, verification_status, verified_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Verified', ?, datetime('now'))
        """,
        (exam_id, subject_id, title, resource_type, file_path, external_url, is_paid, price, author_source, year, session['user_id'])
    )

    log_admin_activity(session['user_id'], "create_resource", "resources", res_id, f"Added resource '{title}'")
    flash(f"Resource '{title}' added successfully.", 'success')
    return redirect(url_for('admin.resources_list'))

@bp.route('/resources/<int:resource_id>/verify', methods=['POST'])
@admin_required(['super_admin', 'content_admin'])
def resource_verify(resource_id):
    """Approve, reject, or mark resource status."""
    status = request.form.get('status')
    if status in ('Verified', 'Rejected', 'Outdated'):
        execute_db(
            "UPDATE resources SET verification_status = ?, verified_by = ? WHERE id = ?",
            (status, session['user_id'], resource_id)
        )
        flash(f"Resource status updated to {status}.", 'success')
    return redirect(url_for('admin.resources_list'))

@bp.route('/resources/reports/<int:report_id>/resolve', methods=['POST'])
@admin_required(['super_admin', 'content_admin'])
def report_resolve(report_id):
    """Resolve a reported broken resource."""
    action = request.form.get('status', 'Resolved')
    execute_db(
        "UPDATE resource_reports SET status = ?, resolved_by = ? WHERE id = ?",
        (action, session['user_id'], report_id)
    )
    flash("Resource report updated.", 'info')
    return redirect(url_for('admin.resources_list'))

# --- MOCK TEST MANAGEMENT ---

@bp.route('/tests')
@admin_required(['super_admin', 'content_admin'])
def tests_list():
    """List mock tests."""
    tests = query_db(
        """
        SELECT t.*, e.title as exam_title, s.name as subject_name,
               (SELECT COUNT(*) FROM questions WHERE test_id = t.id) as question_count,
               (SELECT COUNT(*) FROM test_attempts WHERE test_id = t.id) as attempt_count
        FROM mock_tests t
        JOIN exams e ON t.exam_id = e.id
        LEFT JOIN exam_subjects s ON t.subject_id = s.id
        ORDER BY t.created_at DESC
        """
    )
    exams = query_db("SELECT id, title FROM exams ORDER BY title ASC")
    return render_template('admin/tests.html', tests=tests, exams=exams)

@bp.route('/tests/create', methods=['POST'])
@admin_required(['super_admin', 'content_admin'])
def test_create():
    """Create a new mock test."""
    exam_id = request.form.get('exam_id')
    subject_id = request.form.get('subject_id') or None
    title = request.form.get('title', '').strip()
    test_type = request.form.get('test_type', 'Full Length')
    duration = request.form.get('duration_minutes', 60)
    total_q = request.form.get('total_questions', 20)
    marks_per_q = request.form.get('marks_per_question', 1.0)
    neg_mark = request.form.get('negative_marking', 0.25)
    passing_pct = request.form.get('passing_percentage', 40.0)
    instructions = request.form.get('instructions', '')

    test_id = execute_db(
        """
        INSERT INTO mock_tests (exam_id, subject_id, title, test_type, duration_minutes,
                                total_questions, marks_per_question, negative_marking,
                                passing_percentage, instructions, is_published, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, datetime('now'))
        """,
        (exam_id, subject_id, title, test_type, duration, total_q, marks_per_q, neg_mark, passing_pct, instructions)
    )

    log_admin_activity(session['user_id'], "create_mock_test", "mock_tests", test_id, f"Created test '{title}'")
    flash(f"Mock test '{title}' created. Now add questions.", 'success')
    return redirect(url_for('admin.test_questions', test_id=test_id))


@bp.route('/tests/<int:test_id>/questions', methods=['GET', 'POST'])
@admin_required(['super_admin', 'content_admin'])
def test_questions(test_id):
    """Manage questions and options for a mock test."""

    test = query_db(
        """
        SELECT t.*, e.title as exam_title
        FROM mock_tests t
        JOIN exams e ON t.exam_id = e.id
        WHERE t.id = ?
        """,
        (test_id,),
        one=True
    )

    if not test:
        flash('Test not found.', 'danger')
        return redirect(url_for('admin.tests_list'))

    # Load subjects belonging to this exam.
    subjects = query_db(
        """
        SELECT id, name
        FROM exam_subjects
        WHERE exam_id = ?
        ORDER BY name
        """,
        (test['exam_id'],)
    )

    # Load topics belonging to this exam.
    topics = query_db(
        """
        SELECT t.id, t.name, t.subject_id
        FROM exam_topics t
        JOIN exam_subjects s ON t.subject_id = s.id
        WHERE s.exam_id = ?
        ORDER BY t.name
        """,
        (test['exam_id'],)
    )

    if request.method == 'POST':
        q_text = request.form.get('question_text', '').strip()
        explanation = request.form.get('explanation', '').strip()

        marks = request.form.get(
            'marks', test['marks_per_question']
        )
        neg = request.form.get(
            'negative_marks', test['negative_marking']
        )
        difficulty = request.form.get('difficulty', 'Medium')

        opt_a = request.form.get('option_a', '').strip()
        opt_b = request.form.get('option_b', '').strip()
        opt_c = request.form.get('option_c', '').strip()
        opt_d = request.form.get('option_d', '').strip()
        correct_opt = request.form.get('correct_option', 'A')

        # Read selected subject and topic.
        try:
            subject_id = int(request.form.get('subject_id', ''))
            topic_id = int(request.form.get('topic_id', ''))
        except (TypeError, ValueError):
            subject_id = None
            topic_id = None

        # Validate subject belongs to this exam.
        subject = query_db(
            """
            SELECT id
            FROM exam_subjects
            WHERE id = ? AND exam_id = ?
            """,
            (subject_id, test['exam_id']),
            one=True
        ) if subject_id is not None else None

        # Validate topic belongs to selected subject.
        topic = query_db(
            """
            SELECT id
            FROM exam_topics
            WHERE id = ? AND subject_id = ?
            """,
            (topic_id, subject_id),
            one=True
        ) if topic_id is not None and subject_id is not None else None

        mapping_valid = bool(subject and topic)

        if q_text and opt_a and opt_b and mapping_valid:

            # Save question with subject and topic mapping.
            qid = execute_db(
                """
                INSERT INTO questions (
                    test_id,
                    subject_id,
                    topic_id,
                    question_text,
                    explanation,
                    marks,
                    negative_marks,
                    difficulty
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    test_id,
                    subject_id,
                    topic_id,
                    q_text,
                    explanation,
                    marks,
                    neg,
                    difficulty
                )
            )

            # Insert answer options.
            for letter, option_text in [
                ('A', opt_a),
                ('B', opt_b),
                ('C', opt_c),
                ('D', opt_d)
            ]:
                if option_text:
                    is_correct = 1 if letter == correct_opt else 0

                    execute_db(
                        """
                        INSERT INTO question_options (
                            question_id,
                            option_letter,
                            option_text,
                            is_correct
                        )
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            qid,
                            letter,
                            option_text,
                            is_correct
                        )
                    )

            flash("Question added successfully.", 'success')

            return redirect(
                url_for('admin.test_questions', test_id=test_id)
            )

        elif q_text or opt_a or opt_b:
            flash(
                "Please provide the question, at least two options, "
                "and select a valid subject and topic.",
                'danger'
            )

    # Fetch existing questions and their options.
    questions = query_db(
        """
        SELECT *
        FROM questions
        WHERE test_id = ?
        ORDER BY id ASC
        """,
        (test_id,)
    )

    for q in questions:
        q['options'] = query_db(
            """
            SELECT *
            FROM question_options
            WHERE question_id = ?
            ORDER BY option_letter ASC
            """,
            (q['id'],)
        )

    return render_template(
        'admin/questions.html',
        test=test,
        questions=questions,
        subjects=subjects,
        topics=topics
    )

# --- STUDENT MANAGEMENT ---

@bp.route('/students')
@admin_required(['super_admin'])
def students_list():
    """Manage registered students."""
    students = query_db(
        """
        SELECT u.*, p.qualification, p.degree_stream,
               (SELECT COUNT(*) FROM test_attempts WHERE user_id = u.id) as tests_taken
        FROM users u
        LEFT JOIN student_profiles p ON u.id = p.user_id
        WHERE u.role = 'student'
        ORDER BY u.created_at DESC
        """
    )
    return render_template('admin/students.html', students=students)

@bp.route('/students/<int:student_id>/toggle-status', methods=['POST'])
@admin_required(['super_admin'])
def student_toggle_status(student_id):
    """Activate or deactivate student account."""
    student = query_db("SELECT is_active, full_name FROM users WHERE id = ? AND role = 'student'", (student_id,), one=True)
    if student:
        new_status = 0 if student['is_active'] else 1
        execute_db("UPDATE users SET is_active = ? WHERE id = ?", (new_status, student_id))
        action_word = "activated" if new_status else "deactivated"
        log_admin_activity(session['user_id'], "toggle_student_status", "users", student_id, f"Student {student['full_name']} {action_word}")
        flash(f"Student account {action_word}.", 'info')
    return redirect(url_for('admin.students_list'))

# --- FEEDBACK & ANNOUNCEMENTS ---

@bp.route('/feedback')
@admin_required(['super_admin', 'content_admin'])
def feedback_list():
    """View and resolve student feedback / complaints."""
    feedbacks = query_db(
        """
        SELECT sf.*, u.full_name as student_name, u.email as student_email
        FROM student_feedback sf
        JOIN users u ON sf.user_id = u.id
        ORDER BY sf.created_at DESC
        """
    )
    return render_template('admin/feedback.html', feedbacks=feedbacks)

@bp.route('/feedback/<int:fb_id>/respond', methods=['POST'])
@admin_required(['super_admin', 'content_admin'])
def feedback_respond(fb_id):
    """Update feedback status and notes."""
    status = request.form.get('status', 'Resolved')
    notes = request.form.get('response_notes', '').strip()
    execute_db(
        "UPDATE student_feedback SET status = ?, response_notes = ? WHERE id = ?",
        (status, notes, fb_id)
    )
    flash("Feedback updated.", 'success')
    return redirect(url_for('admin.feedback_list'))

@bp.route('/announcements', methods=['POST'])
@admin_required(['super_admin', 'exam_admin', 'content_admin'])
def broadcast_announcement():
    """Publish a broadcast notification to all students."""
    title = request.form.get('title', '').strip()
    message = request.form.get('message', '').strip()
    notif_type = request.form.get('notification_type', 'system')
    action_url = request.form.get('action_url')

    if title and message:
        create_notification(title, message, notif_type, user_id=None, action_url=action_url)
        log_admin_activity(session['user_id'], "broadcast_announcement", "notifications", None, f"Broadcast: {title}")
        flash("Broadcast notification sent to all students.", 'success')
    return redirect(url_for('admin.dashboard'))

# --- ADMIN INVITATIONS & AUDIT LOGS ---

@bp.route('/invitations', methods=['GET', 'POST'])
@admin_required(['super_admin'])
def admin_invitations():
    """Super Admin page to invite other administrators."""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        role_name = request.form.get('role_name', 'exam_admin')
        success, result = create_admin_invitation(email, role_name, session['user_id'])
        if success:
            invite_url = url_for('auth.admin_register', token=result['token'], _external=True)
            flash(f"Invitation generated for {email} ({role_name}). Link: {invite_url}", 'success')
        else:
            flash(result, 'danger')

    invites = query_db(
        """
        SELECT ai.*, u.full_name as inviter_name
        FROM admin_invitations ai
        LEFT JOIN users u ON ai.created_by = u.id
        ORDER BY ai.created_at DESC
        """
    )
    admins = query_db(
        """
        SELECT u.id, u.email, u.full_name, u.role, u.is_active, u.created_at
        FROM users u
        WHERE u.role IN ('super_admin', 'exam_admin', 'content_admin')
        ORDER BY u.created_at ASC
        """
    )
    return render_template('admin/invitations.html', invites=invites, admins=admins)

@bp.route('/activity-logs')
@admin_required(['super_admin'])
def activity_logs():
    """View full audit trail of administrative actions."""
    logs = query_db(
        """
        SELECT l.*, u.full_name as admin_name, u.role as admin_role
        FROM admin_activity_logs l
        LEFT JOIN users u ON l.admin_id = u.id
        ORDER BY l.created_at DESC LIMIT 100
        """
    )
    return render_template('admin/activity_logs.html', logs=logs)
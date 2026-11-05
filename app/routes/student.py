from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from app.utils.auth_decorators import login_required
from app.db import query_db, execute_db
from app.services.auth_service import get_student_profile, update_student_profile
from app.services.recommendation_engine import get_personalized_recommendations, get_eligible_exams_for_student
from app.services.study_plan_engine import get_active_study_plan
from app.services.test_engine import get_test_for_student, start_test_attempt, get_test_attempt_review, get_student_performance_analytics
from app.services.notification_service import get_user_notifications, get_unread_count, check_and_generate_deadline_reminders

bp = Blueprint('student', __name__, url_prefix='/student')

@bp.before_request
@login_required
def require_student_login():
    """Ensure student is logged in."""
    pass

@bp.route('/dashboard')
def dashboard():
    """Student Dashboard with dynamic personal stats, saved exams, deadlines, study progress, test overview."""
    user_id = session['user_id']

    # Trigger automatic deadline reminders
    check_and_generate_deadline_reminders(user_id)

    # 1. Profile completion check
    profile = get_student_profile(user_id)
    profile_complete = bool(profile and profile.get('qualification') and profile.get('degree_stream'))

    # 2. Counts
    saved_count = query_db("SELECT COUNT(*) as c FROM saved_exams WHERE user_id = ?", (user_id,), one=True)['c']
    selected_count = query_db("SELECT COUNT(*) as c FROM selected_exams WHERE user_id = ?", (user_id,), one=True)['c']

    # 3. Selected Exams list
    selected_exams = query_db(
        """
        SELECT e.*, c.name as category_name, se.target_year
        FROM selected_exams se
        JOIN exams e ON se.exam_id = e.id
        JOIN exam_categories c ON e.category_id = c.id
        WHERE se.user_id = ?
        ORDER BY se.created_at DESC
        """,
        (user_id,)
    )

    # 4. Upcoming Deadlines for Saved/Selected
    deadlines = query_db(
        """
        SELECT e.id as exam_id, e.title as exam_title, ed.event_name, ed.event_date, ed.date_type
        FROM exam_dates ed
        JOIN exams e ON ed.exam_id = e.id
        WHERE ed.exam_id IN (
            SELECT exam_id FROM saved_exams WHERE user_id = ?
            UNION
            SELECT exam_id FROM selected_exams WHERE user_id = ?
        )
        AND ed.event_date >= date('now')
        ORDER BY ed.event_date ASC LIMIT 5
        """,
        (user_id, user_id)
    )

    # 5. Active Study Plan Progress
    study_plan_data = get_active_study_plan(user_id)

    # 6. Recent Mock Test Performance
    recent_attempts = query_db(
        """
        SELECT a.*, t.title as test_title, e.title as exam_title
        FROM test_attempts a
        JOIN mock_tests t ON a.test_id = t.id
        JOIN exams e ON t.exam_id = e.id
        WHERE a.user_id = ? AND a.status = 'completed'
        ORDER BY a.completed_at DESC LIMIT 5
        """,
        (user_id,)
    )

    avg_score_res = query_db(
        """
        SELECT AVG(percentage) as avg_pct, COUNT(*) as total_tests
        FROM test_attempts WHERE user_id = ? AND status = 'completed'
        """,
        (user_id,),
        one=True
    )
    avg_score = round(avg_score_res['avg_pct'] or 0.0, 1)
    total_tests_taken = avg_score_res['total_tests'] or 0

    # 7. Unread Notifications
    unread_notifs = get_unread_count(user_id)
    recent_notifs = get_user_notifications(user_id, limit=4)

    # 8. Top 3 Recommended Exams
    recommendations = get_personalized_recommendations(user_id, limit=3)

    return render_template(
        'student/dashboard.html',
        profile=profile,
        profile_complete=profile_complete,
        saved_count=saved_count,
        selected_count=selected_count,
        selected_exams=selected_exams,
        deadlines=deadlines,
        study_plan_data=study_plan_data,
        recent_attempts=recent_attempts,
        avg_score=avg_score,
        total_tests_taken=total_tests_taken,
        unread_notifs=unread_notifs,
        recent_notifs=recent_notifs,
        recommendations=recommendations
    )

@bp.route('/profile', methods=['GET', 'POST'])
def profile():
    """Personalized Student Profile View & Update."""
    user_id = session['user_id']
    if request.method == 'POST':
        data = {
            'full_name': request.form.get('full_name'),
            'qualification': request.form.get('qualification'),
            'degree_stream': request.form.get('degree_stream'),
            'graduation_year': request.form.get('graduation_year'),
            'education_level': request.form.get('education_level'),
            'dob': request.form.get('dob'),
            'category': request.form.get('category', 'General'),
            'preferred_categories': request.form.getlist('preferred_categories'),
            'career_interests': request.form.get('career_interests')
        }
        success, msg = update_student_profile(user_id, data)
        flash(msg, 'success' if success else 'danger')
        return redirect(url_for('student.profile'))

    prof = get_student_profile(user_id)
    categories = query_db("SELECT * FROM exam_categories ORDER BY name ASC")
    return render_template('student/profile.html', profile=prof, categories=categories)

@bp.route('/recommendations')
def recommendations():
    """Personalized Recommendations Page with compatibility breakdowns."""
    user_id = session['user_id']
    recs = get_personalized_recommendations(user_id, limit=12)
    return render_template('student/recommendations.html', recommendations=recs)

@bp.route('/eligible-exams')
def eligible_exams():
    """Eligible vs More Information Required view."""
    user_id = session['user_id']
    result = get_eligible_exams_for_student(user_id)
    return render_template('student/eligible_exams.html', eligible=result['eligible'], more_info=result['more_info_needed'])

@bp.route('/saved-exams')
def saved_exams():
    """Saved Bookmarks and Target Examinations."""
    user_id = session['user_id']
    saved = query_db(
        """
        SELECT e.*, c.name as category_name, se.created_at as saved_at
        FROM saved_exams se
        JOIN exams e ON se.exam_id = e.id
        JOIN exam_categories c ON e.category_id = c.id
        WHERE se.user_id = ?
        ORDER BY se.created_at DESC
        """,
        (user_id,)
    )

    selected = query_db(
        """
        SELECT e.*, c.name as category_name, se.target_year, se.priority
        FROM selected_exams se
        JOIN exams e ON se.exam_id = e.id
        JOIN exam_categories c ON e.category_id = c.id
        WHERE se.user_id = ?
        ORDER BY se.created_at DESC
        """,
        (user_id,)
    )
    return render_template('student/saved_exams.html', saved=saved, selected=selected)

@bp.route('/comparison')
def comparison():
    """Multi-exam comparison view with syllabus overlap detection."""
    all_exams = query_db("SELECT id, title, slug FROM exams ORDER BY title ASC")
    selected_ids = request.args.getlist('id')
    return render_template('student/comparison.html', all_exams=all_exams, selected_ids=selected_ids)

@bp.route('/study-planner')
def study_planner():
    """Personalized Study Planner View & Schedule Tracker."""
    user_id = session['user_id']
    plan_data = get_active_study_plan(user_id)
    # Fetch student's selected or saved exams to prepopulate plan creation options
    student_exams = query_db(
        """
        SELECT DISTINCT e.id, e.title
        FROM exams e
        WHERE e.id IN (
            SELECT exam_id FROM selected_exams WHERE user_id = ?
            UNION
            SELECT exam_id FROM saved_exams WHERE user_id = ?
        )
        """,
        (user_id, user_id)
    )
    all_exams = query_db("SELECT id, title FROM exams ORDER BY title ASC")
    return render_template(
        'student/study_planner.html',
        plan_data=plan_data,
        student_exams=student_exams,
        all_exams=all_exams
    )

@bp.route('/resources')
def resources():
    """Centralized Learning Resources & Topic Weightage."""
    user_id = session['user_id']
    exam_id = request.args.get('exam_id')
    resource_type = request.args.get('type')
    keyword = request.args.get('q', '').strip()

    sql = """
        SELECT r.*, e.title as exam_title, s.name as subject_name,
               (SELECT COUNT(*) FROM resource_bookmarks rb WHERE rb.resource_id = r.id AND rb.user_id = ?) as is_bookmarked
        FROM resources r
        JOIN exams e ON r.exam_id = e.id
        LEFT JOIN exam_subjects s ON r.subject_id = s.id
        WHERE r.verification_status != 'Rejected'
    """
    params = [user_id]

    if exam_id and exam_id.isdigit():
        sql += " AND r.exam_id = ?"
        params.append(int(exam_id))
    if resource_type:
        sql += " AND r.resource_type = ?"
        params.append(resource_type)
    if keyword:
        sql += " AND (r.title LIKE ? OR r.author_source LIKE ?)"
        params.extend([f"%{keyword}%", f"%{keyword}%"])

    sql += " ORDER BY r.created_at DESC"
    resource_list = query_db(sql, params)

    exams = query_db("SELECT id, title FROM exams ORDER BY title ASC")

    # Bookmarked resources
    bookmarked = query_db(
        """
        SELECT r.*, e.title as exam_title, s.name as subject_name
        FROM resource_bookmarks rb
        JOIN resources r ON rb.resource_id = r.id
        JOIN exams e ON r.exam_id = e.id
        LEFT JOIN exam_subjects s ON r.subject_id = s.id
        WHERE rb.user_id = ?
        ORDER BY rb.created_at DESC
        """,
        (user_id,)
    )

    return render_template('student/resources.html', resources=resource_list, bookmarked=bookmarked, exams=exams)

@bp.route('/tests')
def tests():
    """Mock Tests Directory & Student Test History."""
    user_id = session['user_id']
    available_tests = query_db(
        """
        SELECT t.*, e.title as exam_title, s.name as subject_name
        FROM mock_tests t
        JOIN exams e ON t.exam_id = e.id
        LEFT JOIN exam_subjects s ON t.subject_id = s.id
        WHERE t.is_published = 1
        ORDER BY t.created_at DESC
        """
    )

    attempts = query_db(
        """
        SELECT a.*, t.title as test_title, e.title as exam_title
        FROM test_attempts a
        JOIN mock_tests t ON a.test_id = t.id
        JOIN exams e ON t.exam_id = e.id
        WHERE a.user_id = ?
        ORDER BY a.started_at DESC
        """,
        (user_id,)
    )

    return render_template('student/tests.html', available_tests=available_tests, attempts=attempts)

@bp.route('/test/<int:test_id>')
def take_test(test_id):
    """Interactive Test Taking View with Timer and Palette."""
    user_id = session['user_id']
    test = get_test_for_student(test_id)
    if not test:
        flash('Mock test not found or unavailable.', 'warning')
        return redirect(url_for('student.tests'))

    # Start new attempt
    attempt_id = start_test_attempt(user_id, test_id)

    return render_template('student/test_runner.html', test=test, attempt_id=attempt_id)

@bp.route('/test-result/<int:attempt_id>')
def test_result(attempt_id):
    """Detailed Test Result & Question-by-Question Review with Explanations."""
    user_id = session['user_id']
    review = get_test_attempt_review(attempt_id, user_id)
    if not review:
        flash('Attempt record not found.', 'danger')
        return redirect(url_for('student.tests'))

    return render_template('student/test_result.html', review=review)

@bp.route('/performance')
def performance():
    """Comprehensive Performance Analytics, Strong & Weak Areas, Revision Insights."""
    user_id = session['user_id']
    analytics = get_student_performance_analytics(user_id)
    return render_template('student/performance.html', analytics=analytics)

@bp.route('/notifications')
def notifications():
    """Notifications Center."""
    user_id = session['user_id']
    notifs = get_user_notifications(user_id, limit=50)
    prefs = query_db("SELECT * FROM notification_preferences WHERE user_id = ?", (user_id,), one=True)
    return render_template('student/notifications.html', notifications=notifs, preferences=prefs)

@bp.route('/feedback', methods=['GET', 'POST'])
def feedback():
    """Submit Feedback or Report Issue."""
    user_id = session['user_id']
    if request.method == 'POST':
        fb_type = request.form.get('feedback_type', 'Feedback')
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()

        if subject and message:
            execute_db(
                """
                INSERT INTO student_feedback (user_id, feedback_type, subject, message, status, created_at)
                VALUES (?, ?, ?, ?, 'Pending', datetime('now'))
                """,
                (user_id, fb_type, subject, message)
            )
            flash('Your feedback has been submitted successfully.', 'success')
            return redirect(url_for('student.feedback'))

    my_feedback = query_db(
        "SELECT * FROM student_feedback WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,)
    )
    return render_template('student/feedback.html', my_feedback=my_feedback)

from flask import Blueprint, request, jsonify, session
from app.db import query_db, execute_db
from app.services.eligibility_engine import check_student_eligibility
from app.services.comparison_engine import compare_examinations
from app.services.study_plan_engine import generate_personalized_study_plan, update_study_item_status
from app.services.test_engine import evaluate_and_submit_test
from app.services.notification_service import mark_notification_read, mark_all_notifications_read, delete_notification
from app.utils.auth_decorators import login_required

bp = Blueprint('api', __name__, url_prefix='/api')

@bp.route('/exams/search')
def search_exams():
    """
    Search and filter examinations.
    Query params:
      q: keyword
      category: category_id or slug
      qualification: min qualification
      stream: stream keyword
      level: National / State
      status: Upcoming / Ongoing
    """
    q = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    qualification = request.args.get('qualification', '').strip()
    stream = request.args.get('stream', '').strip()
    level = request.args.get('level', '').strip()

    sql = """
        SELECT e.id, e.title, e.slug, e.code, e.conducting_body, e.exam_level,
               e.difficulty_level, e.verification_status, e.last_verified_date,
               c.name as category_name, c.slug as category_slug,
               ec.min_qualification, ec.eligible_streams, ec.min_age, ec.max_age,
               (SELECT MIN(event_date) FROM exam_dates WHERE exam_id = e.id AND event_date >= date('now')) as next_event_date,
               (SELECT event_name FROM exam_dates WHERE exam_id = e.id AND event_date >= date('now') ORDER BY event_date ASC LIMIT 1) as next_event_name
        FROM exams e
        JOIN exam_categories c ON e.category_id = c.id
        LEFT JOIN eligibility_criteria ec ON e.id = ec.exam_id
        WHERE e.verification_status != 'Rejected'
    """
    params = []

    if q:
        sql += " AND (e.title LIKE ? OR e.conducting_body LIKE ? OR e.description LIKE ?)"
        wildcard = f"%{q}%"
        params.extend([wildcard, wildcard, wildcard])

    if category:
        if category.isdigit():
            sql += " AND e.category_id = ?"
            params.append(int(category))
        else:
            sql += " AND c.slug = ?"
            params.append(category)

    if level:
        sql += " AND e.exam_level = ?"
        params.append(level)

    if qualification:
        sql += " AND ec.min_qualification = ?"
        params.append(qualification)

    if stream:
        sql += " AND (ec.eligible_streams LIKE ? OR ec.eligible_streams LIKE '%Any%' OR ec.eligible_streams LIKE '%All%')"
        params.append(f"%{stream}%")

    sql += " ORDER BY e.created_at DESC"
    results = query_db(sql, params)

    return jsonify({
        'success': True,
        'count': len(results),
        'exams': results
    })

@bp.route('/exams/<int:exam_id>/eligibility')
def check_exam_eligibility(exam_id):
    """Run eligibility checker for authenticated student or return error."""
    if 'user_id' not in session:
        return jsonify({
            'success': False,
            'message': 'Please log in to check your personalized eligibility.'
        }), 401

    user_id = session['user_id']
    result = check_student_eligibility(user_id, exam_id)
    return jsonify({
        'success': True,
        'eligibility': result
    })

@bp.route('/exams/<int:exam_id>/save-toggle', methods=['POST'])
@login_required
def toggle_save_exam(exam_id):
    """Bookmark or unbookmark an examination."""
    user_id = session['user_id']
    existing = query_db("SELECT id FROM saved_exams WHERE user_id = ? AND exam_id = ?", (user_id, exam_id), one=True)
    if existing:
        execute_db("DELETE FROM saved_exams WHERE id = ?", (existing['id'],))
        return jsonify({'success': True, 'saved': False, 'message': 'Removed from saved examinations.'})
    else:
        execute_db("INSERT INTO saved_exams (user_id, exam_id, created_at) VALUES (?, ?, datetime('now'))", (user_id, exam_id))
        return jsonify({'success': True, 'saved': True, 'message': 'Saved to your exam bookmarks.'})

@bp.route('/exams/<int:exam_id>/select-toggle', methods=['POST'])
@login_required
def toggle_select_exam(exam_id):
    """Add or remove an examination from active target preparation."""
    user_id = session['user_id']
    existing = query_db("SELECT id FROM selected_exams WHERE user_id = ? AND exam_id = ?", (user_id, exam_id), one=True)
    if existing:
        execute_db("DELETE FROM selected_exams WHERE id = ?", (existing['id'],))
        return jsonify({'success': True, 'selected': False, 'message': 'Removed from active preparation targets.'})
    else:
        execute_db("INSERT INTO selected_exams (user_id, exam_id, created_at) VALUES (?, ?, datetime('now'))", (user_id, exam_id))
        return jsonify({'success': True, 'selected': True, 'message': 'Added to your active preparation targets!'})

@bp.route('/exams/compare', methods=['POST'])
def compare_exams_api():
    """Compare 2 to 4 exams with syllabus overlap detection."""
    data = request.get_json() or {}
    exam_ids = data.get('exam_ids', [])
    if not exam_ids or len(exam_ids) < 2:
        return jsonify({'success': False, 'message': 'Please select at least 2 examinations to compare.'}), 400

    user_id = session.get('user_id')
    comparison = compare_examinations(exam_ids, user_id)
    return jsonify(comparison)

@bp.route('/study-plan/generate', methods=['POST'])
@login_required
def generate_study_plan_api():
    """Generate and persist personalized study schedule."""
    user_id = session['user_id']
    data = request.get_json() or {}

    exam_ids = data.get('exam_ids', [])
    start_date = data.get('start_date')
    target_date = data.get('target_date')
    hours = float(data.get('hours_per_day', 4.0))
    days = int(data.get('days_per_week', 6))
    level = data.get('preparation_level', 'Beginner')

    res = generate_personalized_study_plan(user_id, exam_ids, start_date, target_date, hours, days, level)
    return jsonify(res)

@bp.route('/study-plan/items/<int:item_id>/status', methods=['POST'])
@login_required
def update_study_item_status_api(item_id):
    """Mark study item status: pending, completed, revision."""
    user_id = session['user_id']
    data = request.get_json() or {}
    status = data.get('status')

    success = update_study_item_status(user_id, item_id, status)
    if success:
        return jsonify({'success': True, 'status': status})
    return jsonify({'success': False, 'message': 'Could not update item.'}), 400

@bp.route('/resources/<int:resource_id>/bookmark-toggle', methods=['POST'])
@login_required
def toggle_resource_bookmark(resource_id):
    """Bookmark or unbookmark a learning resource."""
    user_id = session['user_id']
    existing = query_db("SELECT id FROM resource_bookmarks WHERE user_id = ? AND resource_id = ?", (user_id, resource_id), one=True)
    if existing:
        execute_db("DELETE FROM resource_bookmarks WHERE id = ?", (existing['id'],))
        return jsonify({'success': True, 'bookmarked': False})
    else:
        execute_db("INSERT INTO resource_bookmarks (user_id, resource_id, created_at) VALUES (?, ?, datetime('now'))", (user_id, resource_id))
        return jsonify({'success': True, 'bookmarked': True})

@bp.route('/resources/<int:resource_id>/report', methods=['POST'])
@login_required
def report_resource_api(resource_id):
    """Report broken or inaccurate resource."""
    user_id = session['user_id']
    data = request.get_json() or {}
    reason = data.get('reason', 'Broken Link')
    details = data.get('details', '')

    execute_db(
        """
        INSERT INTO resource_reports (user_id, resource_id, reason, details, status, created_at)
        VALUES (?, ?, ?, ?, 'Pending', datetime('now'))
        """,
        (user_id, resource_id, reason, details)
    )
    return jsonify({'success': True, 'message': 'Report received. Our moderation team will inspect this resource.'})

@bp.route('/tests/<int:attempt_id>/submit', methods=['POST'])
@login_required
def submit_test_api(attempt_id):
    """Evaluate and finalize mock test attempt."""
    user_id = session['user_id']
    data = request.get_json() or {}
    answers = data.get('answers', {})
    time_taken = int(data.get('time_taken_seconds', 0))

    result = evaluate_and_submit_test(user_id, attempt_id, answers, time_taken)
    return jsonify(result)

@bp.route('/notifications/<int:notif_id>/read', methods=['POST'])
@login_required
def mark_read_api(notif_id):
    user_id = session['user_id']
    mark_notification_read(notif_id, user_id)
    return jsonify({'success': True})

@bp.route('/notifications/read-all', methods=['POST'])
@login_required
def mark_all_read_api():
    user_id = session['user_id']
    mark_all_notifications_read(user_id)
    return jsonify({'success': True})

@bp.route('/notifications/<int:notif_id>/delete', methods=['POST'])
@login_required
def delete_notif_api(notif_id):
    user_id = session['user_id']
    delete_notification(notif_id, user_id)
    return jsonify({'success': True})

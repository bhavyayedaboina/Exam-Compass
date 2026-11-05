from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from app.db import query_db, execute_db

bp = Blueprint('public', __name__)

@bp.route('/')
def index():
    """Homepage: Hero, search bar, exam categories, featured exams, platform benefits."""
    categories = query_db("SELECT * FROM exam_categories ORDER BY name ASC")
    featured_exams = query_db(
        """
        SELECT e.*, c.name as category_name,
               (SELECT MIN(event_date) FROM exam_dates WHERE exam_id = e.id AND event_date >= date('now')) as next_date
        FROM exams e
        JOIN exam_categories c ON e.category_id = c.id
        WHERE e.verification_status != 'Rejected'
        ORDER BY e.created_at DESC LIMIT 6
        """
    )
    # Quick platform counts
    total_exams = query_db("SELECT COUNT(*) as c FROM exams", one=True)['c']
    total_resources = query_db("SELECT COUNT(*) as c FROM resources", one=True)['c']
    total_tests = query_db("SELECT COUNT(*) as c FROM mock_tests WHERE is_published = 1", one=True)['c']

    return render_template(
        'public/index.html',
        categories=categories,
        featured_exams=featured_exams,
        total_exams=total_exams,
        total_resources=total_resources,
        total_tests=total_tests
    )

@bp.route('/about')
def about():
    """About Exam Compass page."""
    return render_template('public/about.html')

@bp.route('/contact', methods=['GET', 'POST'])
def contact():
    """Contact & feedback submission."""
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        feedback_type = request.form.get('feedback_type', 'Feedback')
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()

        if not full_name or not email or not message:
            flash('Please fill in all required fields.', 'danger')
        else:
            # Check if user exists with this email
            user = query_db("SELECT id FROM users WHERE email = ?", (email,), one=True)
            user_id = user['id'] if user else None

            # If user_id is None, we can assign or create entry
            if user_id:
                execute_db(
                    """
                    INSERT INTO student_feedback (user_id, feedback_type, subject, message, status, created_at)
                    VALUES (?, ?, ?, ?, 'Pending', datetime('now'))
                    """,
                    (user_id, feedback_type, subject, message)
                )
            flash('Thank you for your feedback! Our team has received your message.', 'success')
            return redirect(url_for('public.contact'))

    return render_template('public/contact.html')

@bp.route('/discovery')
def discovery():
    """Exam Discovery page with full search and multi-filtering."""
    categories = query_db("SELECT * FROM exam_categories ORDER BY name ASC")
    return render_template('public/discovery.html', categories=categories)

@bp.route('/exam/<slug_or_id>')
def exam_details(slug_or_id):
    """Detailed Exam Information Page."""
    if slug_or_id.isdigit():
        exam = query_db(
            """
            SELECT e.*, c.name as category_name
            FROM exams e
            JOIN exam_categories c ON e.category_id = c.id
            WHERE e.id = ?
            """,
            (int(slug_or_id),),
            one=True
        )
    else:
        exam = query_db(
            """
            SELECT e.*, c.name as category_name
            FROM exams e
            JOIN exam_categories c ON e.category_id = c.id
            WHERE e.slug = ?
            """,
            (slug_or_id,),
            one=True
        )

    if not exam:
        flash('Examination record not found.', 'warning')
        return redirect(url_for('public.discovery'))

    eid = exam['id']

    # Eligibility
    eligibility = query_db("SELECT * FROM eligibility_criteria WHERE exam_id = ?", (eid,), one=True)

    # Syllabus with topics
    subjects = query_db("SELECT * FROM exam_subjects WHERE exam_id = ?", (eid,))
    for sub in subjects:
        sub['topics'] = query_db("SELECT * FROM exam_topics WHERE subject_id = ?", (sub['id'],))

    # Important Dates
    dates = query_db("SELECT * FROM exam_dates WHERE exam_id = ? ORDER BY event_date ASC", (eid,))

    # Stages (Selection Journey)
    stages = query_db("SELECT * FROM exam_stages WHERE exam_id = ? ORDER BY stage_order ASC", (eid,))

    # Sources & Verification History
    sources = query_db("SELECT * FROM exam_sources WHERE exam_id = ?", (eid,))
    history = query_db(
        """
        SELECT h.*, u.full_name as admin_name
        FROM exam_update_history h
        LEFT JOIN users u ON h.admin_id = u.id
        WHERE h.exam_id = ?
        ORDER BY h.created_at DESC
        """,
        (eid,)
    )

    # Related Resources
    resources = query_db(
        """
        SELECT r.*, s.name as subject_name
        FROM resources r
        LEFT JOIN exam_subjects s ON r.subject_id = s.id
        WHERE r.exam_id = ? AND r.verification_status != 'Rejected'
        ORDER BY r.created_at DESC
        """,
        (eid,)
    )

    # Available Mock Tests
    mock_tests = query_db(
        "SELECT * FROM mock_tests WHERE exam_id = ? AND is_published = 1",
        (eid,)
    )

    return render_template(
        'public/exam_details.html',
        exam=exam,
        eligibility=eligibility,
        subjects=subjects,
        dates=dates,
        stages=stages,
        sources=sources,
        history=history,
        resources=resources,
        mock_tests=mock_tests
    )

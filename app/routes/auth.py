from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.services.auth_service import (
    register_student, authenticate_user, verify_email_token,
    create_password_reset_token, reset_password_with_token,
    register_admin_with_invitation
)
from app.utils.security import log_admin_activity

bp = Blueprint('auth', __name__)

@bp.route('/register', methods=['GET', 'POST'])
def register():
    """Student Registration."""
    if 'user_id' in session:
        return redirect(url_for('student.dashboard'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not full_name or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('auth/register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')

        success, result = register_student(email, password, full_name)
        if success:
            # Provide clear note regarding dev mode verification token
            flash('Registration successful! Please verify your email using the link below (or development token).', 'success')
            session['dev_verification_token'] = result.get('verification_token')
            return redirect(url_for('auth.verify_notice'))
        else:
            flash(result, 'danger')

    return render_template('auth/register.html')

@bp.route('/verify-notice')
def verify_notice():
    """Development / Notice page for email verification."""
    token = session.get('dev_verification_token')
    return render_template('auth/verify_notice.html', dev_token=token)

@bp.route('/verify-email/<token>')
def verify_email(token):
    """Email verification endpoint."""
    success, message = verify_email_token(token)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('auth.login'))

@bp.route('/login', methods=['GET', 'POST'])
def login():
    """Student Login."""
    if 'user_id' in session:
        if session.get('role') in ('super_admin', 'exam_admin', 'content_admin'):
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('student.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        user, message = authenticate_user(email, password)
        if user:
            session.permanent = remember
            session['user_id'] = user['id']
            session['email'] = user['email']
            session['full_name'] = user['full_name']
            session['role'] = user['role']

            flash(f"Welcome back, {user['full_name']}!", 'success')
            next_url = request.args.get('next')

            if user['role'] in ('super_admin', 'exam_admin', 'content_admin'):
                return redirect(next_url or url_for('admin.dashboard'))
            return redirect(next_url or url_for('student.dashboard'))
        else:
            flash(message, 'danger')

    return render_template('auth/login.html')

@bp.route('/logout')
def logout():
    """Logout current user."""
    user_id = session.get('user_id')
    role = session.get('role')
    session.clear()
    flash('You have been logged out securely.', 'info')
    if role in ('super_admin', 'exam_admin', 'content_admin'):
        return redirect(url_for('auth.admin_login'))
    return redirect(url_for('public.index'))

@bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Password reset request."""
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        success, info = create_password_reset_token(email)
        if info and info.get('token'):
            session['dev_reset_token'] = info['token']
            flash('Password reset instructions generated. In development mode, use the token link provided below.', 'info')
            return render_template('auth/forgot_password.html', dev_reset_token=info['token'])
        else:
            flash('If an account exists with this email, reset instructions have been generated.', 'info')

    return render_template('auth/forgot_password.html')

@bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Password reset form using token."""
    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/reset_password.html', token=token)

        success, message = reset_password_with_token(token, password)
        if success:
            flash(message, 'success')
            return redirect(url_for('auth.login'))
        else:
            flash(message, 'danger')

    return render_template('auth/reset_password.html', token=token)

@bp.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    """Separate Administrative Login."""
    if 'user_id' in session and session.get('role') in ('super_admin', 'exam_admin', 'content_admin'):
        return redirect(url_for('admin.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        user, message = authenticate_user(email, password)
        if user:
            if user['role'] not in ('super_admin', 'exam_admin', 'content_admin'):
                flash('Access denied: You do not have administrative privileges.', 'danger')
                return render_template('auth/admin_login.html')

            session['user_id'] = user['id']
            session['email'] = user['email']
            session['full_name'] = user['full_name']
            session['role'] = user['role']

            log_admin_activity(user['id'], "admin_login", "users", user['id'], f"Admin logged in from {request.remote_addr}")
            flash(f"Welcome to Admin Portal, {user['full_name']} ({user['role'].replace('_', ' ').title()})", 'success')
            next_url = request.args.get('next')
            return redirect(next_url or url_for('admin.dashboard'))
        else:
            flash(message, 'danger')

    return render_template('auth/admin_login.html')

@bp.route('/admin/register/<token>', methods=['GET', 'POST'])
def admin_register(token):
    """Admin registration via verified invitation token only."""
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/admin_register.html', token=token)

        success, message = register_admin_with_invitation(token, full_name, password)
        if success:
            flash(message, 'success')
            return redirect(url_for('auth.admin_login'))
        else:
            flash(message, 'danger')

    return render_template('auth/admin_register.html', token=token)

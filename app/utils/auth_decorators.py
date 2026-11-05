from functools import wraps
from flask import session, redirect, url_for, flash, request, jsonify

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'success': False, 'message': 'Authentication required'}), 401
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.path))
        return f(*args, **kwargs)
    return decorated_function

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'success': False, 'message': 'Authentication required'}), 401
            flash('Please log in as a student to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.path))
        
        user_role = session.get('role', '')
        if user_role not in ('student',):
            # Admins can view or be redirected
            pass
        return f(*args, **kwargs)
    return decorated_function

def admin_required(allowed_roles=None):
    """
    Decorator to restrict access to administrators.
    Super Admin always has full access.
    Allowed roles can be a string or list of strings: 'exam_admin', 'content_admin', 'super_admin'
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                if request.path.startswith('/api/'):
                    return jsonify({'success': False, 'message': 'Admin login required'}), 401
                flash('Administrator login required.', 'danger')
                return redirect(url_for('auth.admin_login', next=request.path))

            user_role = session.get('role', '')
            admin_roles = ('super_admin', 'exam_admin', 'content_admin')
            if user_role not in admin_roles:
                if request.path.startswith('/api/'):
                    return jsonify({'success': False, 'message': 'Unauthorized: Admin role required'}), 403
                flash('Access denied: You do not have administrative privileges.', 'danger')
                return redirect(url_for('public.index'))

            # Check specific roles if specified
            if allowed_roles:
                req_roles = [allowed_roles] if isinstance(allowed_roles, str) else list(allowed_roles)
                # super_admin can do everything
                if user_role != 'super_admin' and user_role not in req_roles:
                    if request.path.startswith('/api/'):
                        return jsonify({'success': False, 'message': 'Forbidden: Insufficient role permissions'}), 403
                    flash('Access denied: Your admin role does not have permission for this action.', 'danger')
                    return redirect(url_for('admin.dashboard'))

            return f(*args, **kwargs)
        return decorated_function
    return decorator

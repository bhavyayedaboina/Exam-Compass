import os
from flask import Flask, render_template, session, g
from config import config_by_name
from app.db import close_db, init_db, query_db

def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name.get(config_name, config_by_name['default']))

    # Ensure instance folder exists
    try:
        os.makedirs(app.instance_path, exist_ok=True)
    except OSError:
        pass

    # Register teardown
    app.teardown_appcontext(close_db)

    # Register Blueprints
    from app.routes.public import bp as public_bp
    from app.routes.auth import bp as auth_bp
    from app.routes.student import bp as student_bp
    from app.routes.admin import bp as admin_bp
    from app.routes.api import bp as api_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # Context Processors for Templates
    @app.context_processor
    def inject_global_data():
        data = {
            'APP_NAME': 'Exam Compass',
            'APP_TAGLINE': 'Find Your Exam, Find Your Direction',
            'unread_notif_count': 0
        }
        if 'user_id' in session:
            try:
                unread = query_db(
                    """
                    SELECT COUNT(*) as c FROM notifications
                    WHERE (user_id = ? OR user_id IS NULL) AND is_read = 0
                    """,
                    (session['user_id'],),
                    one=True
                )
                data['unread_notif_count'] = unread['c'] if unread else 0
            except Exception:
                pass
        return data

    # Custom Template Filters
    @app.template_filter('date_format')
    def date_format_filter(val, fmt='%Y-%m-%d'):
        if not val:
            return ''
        import datetime
        if isinstance(val, (datetime.datetime, datetime.date)):
            return val.strftime(fmt)
        return str(val)[:10]

    @app.template_filter('status_badge')
    def status_badge_filter(status):
        status = str(status or '')
        mapping = {
            'Verified': 'badge-success',
            'Eligible': 'badge-success',
            'Active': 'badge-success',
            'Confirmed': 'badge-success',
            'Pending': 'badge-warning',
            'Tentative': 'badge-warning',
            'More Information Required': 'badge-warning',
            'Outdated': 'badge-secondary',
            'Expected': 'badge-info',
            'Rejected': 'badge-danger',
            'Not Eligible': 'badge-danger',
            'Archived': 'badge-secondary'
        }
        cls = mapping.get(status, 'badge-light')
        return f'<span class="badge {cls}">{status}</span>'

    # Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('public/404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('public/500.html'), 500

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('public/403.html'), 403

    # CLI Commands
    @app.cli.command('init-db')
    def init_db_command():
        """Initialize database schema."""
        init_db(app)
        print("Database schema successfully initialized.")

    return app

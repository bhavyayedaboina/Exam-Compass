import secrets
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from flask import request
from app.db import execute_db

def hash_password(password: str) -> str:
    """Hash password using pbkdf2:sha256 or werkzeug default secure method."""
    return generate_password_hash(password, method='pbkdf2:sha256')

def verify_password(stored_hash: str, password: str) -> bool:
    """Verify password against stored hash."""
    if not stored_hash or not password:
        return False
    return check_password_hash(stored_hash, password)

def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure random token string."""
    return secrets.token_urlsafe(length)

def log_admin_activity(admin_id: int, action: str, target_type: str = None, target_id: int = None, details: str = None):
    """Log an administrative action into admin_activity_logs."""
    ip = request.remote_addr if request else '127.0.0.1'
    execute_db(
        """
        INSERT INTO admin_activity_logs (admin_id, action, target_type, target_id, details, ip_address, created_at)
        VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
        """,
        (admin_id, action, target_type, target_id, details, ip)
    )

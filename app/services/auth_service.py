import json
from datetime import datetime, timedelta
from app.db import query_db, execute_db
from app.utils.security import hash_password, verify_password, generate_secure_token, log_admin_activity
from app.extensions import validate_email

def register_student(email: str, password: str, full_name: str):
    """Register a new student."""
    email = email.strip().lower()
    full_name = full_name.strip()

    if not validate_email(email):
        return False, "Invalid email address format."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if not full_name:
        return False, "Full name is required."

    existing = query_db("SELECT id FROM users WHERE email = ?", (email,), one=True)
    if existing:
        return False, "An account with this email already exists."

    pwd_hash = hash_password(password)
    user_id = execute_db(
        """
        INSERT INTO users (email, password_hash, full_name, role, is_active, is_verified, created_at)
        VALUES (?, ?, ?, 'student', 1, 0, datetime('now'))
        """,
        (email, pwd_hash, full_name)
    )

    # Create empty student profile
    execute_db(
        """
        INSERT INTO student_profiles (user_id, updated_at)
        VALUES (?, datetime('now'))
        """,
        (user_id,)
    )

    # Create default notification preferences
    execute_db(
        """
        INSERT INTO notification_preferences (user_id)
        VALUES (?)
        """,
        (user_id,)
    )

    # Generate email verification token
    token = generate_secure_token(32)
    expires_at = datetime.utcnow() + timedelta(days=2)
    execute_db(
        """
        INSERT INTO email_verification_tokens (user_id, token, expires_at, is_used)
        VALUES (?, ?, ?, 0)
        """,
        (user_id, token, expires_at.strftime('%Y-%m-%d %H:%M:%S'))
    )

    return True, {"user_id": user_id, "verification_token": token, "email": email}

def authenticate_user(email: str, password: str):
    """Authenticate student or admin."""
    email = email.strip().lower()
    user = query_db("SELECT * FROM users WHERE email = ?", (email,), one=True)
    if not user:
        return None, "Invalid email or password."
    if not user['is_active']:
        return None, "This account has been deactivated. Please contact administration."

    if not verify_password(user['password_hash'], password):
        return None, "Invalid email or password."

    return user, "Authentication successful."

def verify_email_token(token: str):
    """Verify student email token."""
    record = query_db(
        """
        SELECT * FROM email_verification_tokens
        WHERE token = ? AND is_used = 0 AND expires_at > datetime('now')
        """,
        (token,),
        one=True
    )
    if not record:
        return False, "Invalid or expired verification link."

    execute_db("UPDATE email_verification_tokens SET is_used = 1 WHERE id = ?", (record['id'],))
    execute_db("UPDATE users SET is_verified = 1 WHERE id = ?", (record['user_id'],))
    return True, "Email verified successfully! You can now log in."

def create_password_reset_token(email: str):
    """Generate reset token for user."""
    email = email.strip().lower()
    user = query_db("SELECT * FROM users WHERE email = ?", (email,), one=True)
    if not user:
        # Prevent user enumeration but return status
        return True, None

    token = generate_secure_token(32)
    expires_at = datetime.utcnow() + timedelta(hours=2)
    execute_db(
        """
        INSERT INTO password_reset_tokens (user_id, token, expires_at, is_used)
        VALUES (?, ?, ?, 0)
        """,
        (user['id'], token, expires_at.strftime('%Y-%m-%d %H:%M:%S'))
    )
    return True, {"token": token, "email": email}

def reset_password_with_token(token: str, new_password: str):
    """Reset password using verified token."""
    if len(new_password) < 6:
        return False, "Password must be at least 6 characters long."

    record = query_db(
        """
        SELECT * FROM password_reset_tokens
        WHERE token = ? AND is_used = 0 AND expires_at > datetime('now')
        """,
        (token,),
        one=True
    )
    if not record:
        return False, "Invalid or expired password reset link."

    pwd_hash = hash_password(new_password)
    execute_db("UPDATE users SET password_hash = ?, updated_at = datetime('now') WHERE id = ?", (pwd_hash, record['user_id']))
    execute_db("UPDATE password_reset_tokens SET is_used = 1 WHERE id = ?", (record['id'],))
    return True, "Password reset successfully. You can now log in with your new password."

def get_student_profile(user_id: int):
    """Fetch complete user profile info."""
    user = query_db(
        """
        SELECT u.id, u.email, u.full_name, u.role, u.is_verified, u.created_at,
               p.qualification, p.degree_stream, p.graduation_year, p.education_level,
               p.dob, p.category, p.preferred_categories, p.career_interests
        FROM users u
        LEFT JOIN student_profiles p ON u.id = p.user_id
        WHERE u.id = ?
        """,
        (user_id,),
        one=True
    )
    if user and user.get('preferred_categories'):
        try:
            user['preferred_categories_list'] = json.loads(user['preferred_categories'])
        except Exception:
            user['preferred_categories_list'] = [user['preferred_categories']]
    else:
        if user:
            user['preferred_categories_list'] = []
    return user

def update_student_profile(user_id: int, data: dict):
    """Update student profile details."""
    full_name = data.get('full_name', '').strip()
    if full_name:
        execute_db("UPDATE users SET full_name = ?, updated_at = datetime('now') WHERE id = ?", (full_name, user_id))

    preferred_cats = data.get('preferred_categories', [])
    if isinstance(preferred_cats, list):
        pref_cats_json = json.dumps(preferred_cats)
    else:
        pref_cats_json = json.dumps([preferred_cats] if preferred_cats else [])

    execute_db(
        """
        UPDATE student_profiles
        SET qualification = ?,
            degree_stream = ?,
            graduation_year = ?,
            education_level = ?,
            dob = ?,
            category = ?,
            preferred_categories = ?,
            career_interests = ?,
            updated_at = datetime('now')
        WHERE user_id = ?
        """,
        (
            data.get('qualification'),
            data.get('degree_stream'),
            data.get('graduation_year') or None,
            data.get('education_level'),
            data.get('dob') or None,
            data.get('category', 'General'),
            pref_cats_json,
            data.get('career_interests'),
            user_id
        )
    )
    return True, "Profile updated successfully."

def create_super_admin(email: str, password: str, full_name: str):
    """CLI / Setup function to create initial Super Admin."""
    email = email.strip().lower()
    existing = query_db("SELECT id FROM users WHERE email = ?", (email,), one=True)
    if existing:
        return False, "User with this email already exists."

    pwd_hash = hash_password(password)
    user_id = execute_db(
        """
        INSERT INTO users (email, password_hash, full_name, role, is_active, is_verified, created_at)
        VALUES (?, ?, ?, 'super_admin', 1, 1, datetime('now'))
        """,
        (email, pwd_hash, full_name)
    )
    execute_db(
        """
        INSERT INTO admin_roles (user_id, role_name, created_at)
        VALUES (?, 'super_admin', datetime('now'))
        """,
        (user_id,)
    )
    return True, f"Super Admin '{full_name}' created successfully with ID {user_id}."

def create_admin_invitation(email: str, role_name: str, admin_id: int):
    """Generate invitation token for new admin account."""
    email = email.strip().lower()
    if role_name not in ('super_admin', 'exam_admin', 'content_admin'):
        return False, "Invalid admin role specified."

    token = generate_secure_token(32)
    expires_at = datetime.utcnow() + timedelta(days=7)

    invite_id = execute_db(
        """
        INSERT INTO admin_invitations (email, role_name, token, expires_at, is_used, created_by)
        VALUES (?, ?, ?, ?, 0, ?)
        """,
        (email, role_name, token, expires_at.strftime('%Y-%m-%d %H:%M:%S'), admin_id)
    )
    log_admin_activity(admin_id, "create_admin_invitation", "admin_invitation", invite_id, f"Invited {email} as {role_name}")
    return True, {"token": token, "email": email, "role_name": role_name}

def register_admin_with_invitation(token: str, full_name: str, password: str):
    """Accept an invitation to register as an administrator."""
    if len(password) < 8:
        return False, "Admin password must be at least 8 characters long."

    invite = query_db(
        """
        SELECT * FROM admin_invitations
        WHERE token = ? AND is_used = 0 AND expires_at > datetime('now')
        """,
        (token,),
        one=True
    )
    if not invite:
        return False, "Invalid or expired administrator invitation."

    existing = query_db("SELECT id FROM users WHERE email = ?", (invite['email'],), one=True)
    if existing:
        return False, "An account with this email already exists."

    pwd_hash = hash_password(password)
    user_id = execute_db(
        """
        INSERT INTO users (email, password_hash, full_name, role, is_active, is_verified, created_at)
        VALUES (?, ?, ?, ?, 1, 1, datetime('now'))
        """,
        (invite['email'], pwd_hash, full_name.strip(), invite['role_name'])
    )
    execute_db(
        """
        INSERT INTO admin_roles (user_id, role_name, assigned_by, created_at)
        VALUES (?, ?, ?, datetime('now'))
        """,
        (user_id, invite['role_name'], invite['created_by'])
    )
    execute_db("UPDATE admin_invitations SET is_used = 1 WHERE id = ?", (invite['id'],))
    log_admin_activity(user_id, "admin_registered_via_invite", "users", user_id, f"Admin {full_name} registered as {invite['role_name']}")
    return True, "Administrator account created successfully. You may now log in."

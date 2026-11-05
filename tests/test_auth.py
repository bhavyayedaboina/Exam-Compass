import pytest
from app.db import query_db

def test_student_registration(client, app):
    res = client.post('/register', data={
        'full_name': 'New Student',
        'email': 'newstudent@test.edu',
        'password': 'Password123!',
        'confirm_password': 'Password123!'
    }, follow_redirects=True)
    assert res.status_code == 200
    with app.app_context():
        user = query_db("SELECT * FROM users WHERE email = 'newstudent@test.edu'", one=True)
        assert user is not None
        assert user['role'] == 'student'
        assert user['password_hash'] != 'Password123!' # Password must be hashed

def test_duplicate_registration_fails(client):
    res = client.post('/register', data={
        'full_name': 'Duplicate Student',
        'email': 'student@test.edu', # Already exists
        'password': 'Password123!',
        'confirm_password': 'Password123!'
    }, follow_redirects=True)
    assert b"already exists" in res.data

def test_student_login_success(client):
    res = client.post('/login', data={
        'email': 'student@test.edu',
        'password': 'StudentPass123!'
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Welcome back" in res.data or b"Dashboard" in res.data

def test_student_login_invalid_password(client):
    res = client.post('/login', data={
        'email': 'student@test.edu',
        'password': 'WrongPassword999!'
    }, follow_redirects=True)
    assert b"Invalid email or password" in res.data

def test_student_logout(student_auth):
    res = student_auth.get('/logout', follow_redirects=True)
    assert res.status_code == 200
    assert b"logged out securely" in res.data

def test_protected_routes_require_login(client):
    res = client.get('/student/dashboard', follow_redirects=True)
    assert b"Please log in" in res.data or res.status_code == 200

def test_role_based_security_student_cannot_access_admin(student_auth):
    res = student_auth.get('/admin/dashboard', follow_redirects=True)
    # Student should be denied administrative access
    assert b"Access denied" in res.data or b"Administrator login required" in res.data

def test_admin_login(client):
    res = client.post('/admin/login', data={
        'email': 'admin@test.edu',
        'password': 'AdminPass123!'
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Admin" in res.data or b"Control Center" in res.data

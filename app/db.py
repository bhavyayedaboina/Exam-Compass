import sqlite3
import os
from flask import g, current_app

def get_db():
    """Get a per-request SQLite connection with foreign keys enabled."""
    if 'db' not in g:
        db_path = current_app.config['DATABASE']
        # Ensure directory exists
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        g.db = sqlite3.connect(
            db_path,
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
        # Enable foreign key enforcement
        g.db.execute("PRAGMA foreign_keys = ON;")
    return g.db

def close_db(e=None):
    """Close the database connection at the end of the request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db(app):
    """Initialize the database from schema.sql."""
    db_path = app.config['DATABASE']
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    with app.app_context():
        db = get_db()
        schema_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'schema.sql')
        with open(schema_path, mode='r', encoding='utf-8') as f:
            db.cursor().executescript(f.read())
        db.commit()

def query_db(query, args=(), one=False):
    """Execute a SELECT query and return rows as list of dicts (or single dict if one=True)."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    if rv:
        if one:
            return dict(rv[0])
        return [dict(row) for row in rv]
    return None if one else []

def execute_db(query, args=(), commit=True):
    """Execute an INSERT, UPDATE, or DELETE query and return the lastrowid."""
    db = get_db()
    cur = db.execute(query, args)
    last_id = cur.lastrowid
    row_count = cur.rowcount
    if commit:
        db.commit()
    cur.close()
    return last_id if last_id else row_count

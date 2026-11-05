import pytest
from app.db import query_db
from app.services.notification_service import (
    create_notification, get_user_notifications,
    get_unread_count, mark_notification_read, mark_all_notifications_read
)

def test_notification_lifecycle(app):
    with app.app_context():
        student = query_db("SELECT id FROM users WHERE email = 'student@test.edu'", one=True)['id']

        # Create user notification
        n1 = create_notification(
            title="Application Open: GATE 2027",
            message="Registration is now live.",
            notification_type="deadline",
            user_id=student
        )

        # Create broadcast notification
        n2 = create_notification(
            title="System Maintenance",
            message="Scheduled update.",
            notification_type="system",
            user_id=None
        )

        # Unread count
        unread = get_unread_count(student)
        assert unread >= 2

        # Mark first as read
        mark_notification_read(n1, student)
        unread_after = get_unread_count(student)
        assert unread_after == unread - 1

        # Mark all as read
        mark_all_notifications_read(student)
        unread_final = get_unread_count(student)
        assert unread_final == 0

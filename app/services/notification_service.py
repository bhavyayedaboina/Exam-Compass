from datetime import datetime, date, timedelta
from app.db import query_db, execute_db

def create_notification(title: str, message: str, notification_type: str = 'general',
                        user_id: int = None, action_url: str = None) -> int:
    """Creates a notification. If user_id is None, it is a broadcast notification."""
    notif_id = execute_db(
        """
        INSERT INTO notifications (user_id, title, message, notification_type, action_url, is_read, created_at)
        VALUES (?, ?, ?, ?, ?, 0, datetime('now'))
        """,
        (user_id, title, message, notification_type, action_url)
    )
    return notif_id

def get_user_notifications(user_id: int, limit: int = 30) -> list:
    """Fetch notifications for a specific user and broadcasts."""
    return query_db(
        """
        SELECT * FROM notifications
        WHERE user_id = ? OR user_id IS NULL
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (user_id, limit)
    )

def get_unread_count(user_id: int) -> int:
    """Count unread notifications for a user."""
    res = query_db(
        """
        SELECT COUNT(*) as count FROM notifications
        WHERE (user_id = ? OR user_id IS NULL) AND is_read = 0
        """,
        (user_id,),
        one=True
    )
    return res['count'] if res else 0

def mark_notification_read(notification_id: int, user_id: int) -> bool:
    """Mark a notification as read."""
    execute_db(
        "UPDATE notifications SET is_read = 1 WHERE id = ? AND (user_id = ? OR user_id IS NULL)",
        (notification_id, user_id)
    )
    return True

def mark_all_notifications_read(user_id: int) -> bool:
    """Mark all notifications as read for a user."""
    execute_db(
        "UPDATE notifications SET is_read = 1 WHERE (user_id = ? OR user_id IS NULL) AND is_read = 0",
        (user_id,)
    )
    return True

def delete_notification(notification_id: int, user_id: int) -> bool:
    """Delete a user notification."""
    execute_db(
        "DELETE FROM notifications WHERE id = ? AND user_id = ?",
        (notification_id, user_id)
    )
    return True

def check_and_generate_deadline_reminders(user_id: int):
    """
    Checks upcoming deadlines for saved or selected exams and creates study/deadline reminders
    if not already notified in the last 7 days.
    """
    prefs = query_db("SELECT * FROM notification_preferences WHERE user_id = ?", (user_id,), one=True)
    if prefs and not prefs['application_deadlines'] and not prefs['exam_alerts']:
        return

    # Fetch saved or selected exams
    exams = query_db(
        """
        SELECT DISTINCT e.id, e.title
        FROM exams e
        WHERE e.id IN (
            SELECT exam_id FROM saved_exams WHERE user_id = ?
            UNION
            SELECT exam_id FROM selected_exams WHERE user_id = ?
        )
        """,
        (user_id, user_id)
    )

    for exam in exams:
        dates = query_db(
            """
            SELECT event_name, event_date, date_type
            FROM exam_dates
            WHERE exam_id = ? AND event_date >= date('now') AND event_date <= date('now', '+30 days')
            """,
            (exam['id'],)
        )
        for ed in dates:
            # Check if recently notified
            recent = query_db(
                """
                SELECT id FROM notifications
                WHERE user_id = ? AND title LIKE ? AND created_at >= datetime('now', '-7 days')
                """,
                (user_id, f"%{exam['title']}%"),
                one=True
            )
            if not recent:
                create_notification(
                    title=f"Upcoming Deadline: {exam['title']}",
                    message=f"{ed['event_name']} is scheduled for {ed['event_date']} ({ed['date_type']}). Make sure your application and documents are prepared.",
                    notification_type='deadline',
                    user_id=user_id,
                    action_url=f"/exam/{exam['id']}"
                )

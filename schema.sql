-- EXAM COMPASS Relational Database Schema (SQLite)
-- 34 Relational Tables with Foreign Key Enforcement

PRAGMA foreign_keys = ON;

-- 1. Users
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student', -- 'student', 'super_admin', 'exam_admin', 'content_admin'
    is_active INTEGER NOT NULL DEFAULT 1,
    is_verified INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Student Profiles
CREATE TABLE IF NOT EXISTS student_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    qualification TEXT,          -- '10th', '12th', 'Diploma', 'Bachelor', 'Master', 'PhD'
    degree_stream TEXT,          -- e.g. 'Computer Science & Engineering', 'Mechanical', 'Civil', 'Commerce', etc.
    graduation_year INTEGER,
    education_level TEXT,        -- 'Pursuing', 'Completed'
    dob DATE,
    category TEXT DEFAULT 'General', -- 'General', 'OBC', 'SC', 'ST', 'EWS'
    preferred_categories TEXT,   -- JSON array string e.g. ["Engineering", "Civil Services"]
    career_interests TEXT,       -- comma-separated or text e.g. 'Software, Research, PSU'
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- 3. Admin Roles
CREATE TABLE IF NOT EXISTS admin_roles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    role_name TEXT NOT NULL,     -- 'super_admin', 'exam_admin', 'content_admin'
    assigned_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (assigned_by) REFERENCES users (id) ON DELETE SET NULL,
    UNIQUE(user_id, role_name)
);

-- 4. Admin Invitations
CREATE TABLE IF NOT EXISTS admin_invitations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL,
    role_name TEXT NOT NULL,
    token TEXT UNIQUE NOT NULL,
    is_used INTEGER NOT NULL DEFAULT 0,
    expires_at TIMESTAMP NOT NULL,
    created_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE SET NULL
);

-- 5. Email Verification Tokens
CREATE TABLE IF NOT EXISTS email_verification_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    token TEXT UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    is_used INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- 6. Password Reset Tokens
CREATE TABLE IF NOT EXISTS password_reset_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    token TEXT UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    is_used INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- 7. Exam Categories
CREATE TABLE IF NOT EXISTS exam_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    description TEXT,
    icon TEXT DEFAULT 'fas fa-graduation-cap'
);

-- 8. Exams
CREATE TABLE IF NOT EXISTS exams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    code TEXT,
    conducting_body TEXT NOT NULL,
    category_id INTEGER NOT NULL,
    description TEXT,
    official_website TEXT,
    notification_url TEXT,
    application_url TEXT,
    exam_level TEXT DEFAULT 'National', -- 'National', 'State'
    difficulty_level TEXT DEFAULT 'Medium', -- 'Easy', 'Medium', 'Hard', 'Very Hard'
    verification_status TEXT DEFAULT 'Pending', -- 'Pending', 'Verified', 'Rejected', 'Outdated'
    last_verified_date DATE,
    verified_by INTEGER,
    benefits_career TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES exam_categories (id) ON DELETE RESTRICT,
    FOREIGN KEY (verified_by) REFERENCES users (id) ON DELETE SET NULL
);

-- 9. Exam Cycles
CREATE TABLE IF NOT EXISTS exam_cycles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL,
    year INTEGER NOT NULL,
    cycle_name TEXT NOT NULL,
    is_current INTEGER NOT NULL DEFAULT 1,
    status TEXT DEFAULT 'Upcoming', -- 'Upcoming', 'Ongoing', 'Completed'
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE
);

-- 10. Eligibility Criteria
CREATE TABLE IF NOT EXISTS eligibility_criteria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER UNIQUE NOT NULL,
    min_age INTEGER,
    max_age INTEGER,
    min_qualification TEXT,       -- '10th', '12th', 'Diploma', 'Bachelor', 'Master'
    eligible_streams TEXT,        -- JSON array or comma-separated: 'Engineering, Science, Any Graduate'
    category_relaxations_json TEXT, -- JSON e.g. {"OBC": 3, "SC": 5, "ST": 5}
    min_percentage REAL,
    verification_status TEXT DEFAULT 'Pending', -- 'Pending', 'Verified', 'Rejected', 'Outdated'
    notes TEXT,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE
);

-- 11. Exam Subjects
CREATE TABLE IF NOT EXISTS exam_subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    code TEXT,
    description TEXT,
    weightage_marks REAL DEFAULT 0,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE
);

-- 12. Exam Topics
CREATE TABLE IF NOT EXISTS exam_topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT,
    estimated_hours REAL DEFAULT 4,
    difficulty TEXT DEFAULT 'Medium',
    FOREIGN KEY (subject_id) REFERENCES exam_subjects (id) ON DELETE CASCADE
);

-- 13. Exam Dates
CREATE TABLE IF NOT EXISTS exam_dates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL,
    event_name TEXT NOT NULL, -- 'Notification Release', 'Application Start', 'Application Deadline', 'Admit Card', 'Exam Date', 'Result'
    event_date DATE,
    date_type TEXT DEFAULT 'Tentative', -- 'Confirmed', 'Tentative', 'Expected', 'Not yet announced'
    description TEXT,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE
);

-- 14. Exam Stages
CREATE TABLE IF NOT EXISTS exam_stages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL,
    stage_order INTEGER NOT NULL,
    stage_name TEXT NOT NULL, -- e.g. 'Prelims', 'Mains', 'Interview', 'CBT-1', 'CBT-2'
    description TEXT,
    mode TEXT DEFAULT 'Online CBT', -- 'Online CBT', 'Offline Pen & Paper', 'Interview'
    marks REAL,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE
);

-- 15. Exam Sources
CREATE TABLE IF NOT EXISTS exam_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    source_type TEXT DEFAULT 'Official Notification', -- 'Official Notification', 'Press Release', 'Brochure'
    verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE
);

-- 16. Exam Update History
CREATE TABLE IF NOT EXISTS exam_update_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL,
    admin_id INTEGER,
    change_type TEXT NOT NULL,
    previous_status TEXT,
    new_status TEXT,
    reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE,
    FOREIGN KEY (admin_id) REFERENCES users (id) ON DELETE SET NULL
);

-- 17. Saved Exams (Bookmarks)
CREATE TABLE IF NOT EXISTS saved_exams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    exam_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE,
    UNIQUE(user_id, exam_id)
);

-- 18. Selected Exams (Active Preparation Targets)
CREATE TABLE IF NOT EXISTS selected_exams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    exam_id INTEGER NOT NULL,
    target_year INTEGER,
    priority INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE,
    UNIQUE(user_id, exam_id)
);

-- 19. Exam Comparisons
CREATE TABLE IF NOT EXISTS exam_comparisons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    exam_ids_json TEXT NOT NULL,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- 20. Study Plans
CREATE TABLE IF NOT EXISTS study_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    start_date DATE NOT NULL,
    target_date DATE,
    hours_per_day REAL DEFAULT 4,
    days_per_week INTEGER DEFAULT 6,
    preparation_level TEXT DEFAULT 'Beginner',
    status TEXT DEFAULT 'Active', -- 'Active', 'Archived', 'Completed'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- 21. Study Plan Items (Week-Wise / Day-Wise Schedule)
CREATE TABLE IF NOT EXISTS study_plan_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id INTEGER NOT NULL,
    week_number INTEGER NOT NULL,
    day_number INTEGER,
    subject_name TEXT NOT NULL,
    topic_id INTEGER,
    topic_name TEXT NOT NULL,
    allocated_hours REAL DEFAULT 2.0,
    status TEXT DEFAULT 'pending', -- 'pending', 'completed', 'revision'
    notes TEXT,
    FOREIGN KEY (plan_id) REFERENCES study_plans (id) ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES exam_topics (id) ON DELETE SET NULL
);

-- 22. Topic Progress
CREATE TABLE IF NOT EXISTS topic_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    status TEXT DEFAULT 'pending', -- 'pending', 'completed', 'revision'
    completed_at TIMESTAMP,
    revision_count INTEGER DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (topic_id) REFERENCES exam_topics (id) ON DELETE CASCADE,
    UNIQUE(user_id, topic_id)
);

-- 23. Resources
CREATE TABLE IF NOT EXISTS resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL,
    subject_id INTEGER,
    topic_id INTEGER,
    title TEXT NOT NULL,
    resource_type TEXT NOT NULL, -- 'PDF Notes', 'PYQ', 'YouTube Video', 'External Link', 'Study Material'
    file_path TEXT,
    external_url TEXT,
    is_paid INTEGER NOT NULL DEFAULT 0,
    price REAL DEFAULT 0.0,
    author_source TEXT,
    year INTEGER,
    verification_status TEXT DEFAULT 'Pending', -- 'Pending', 'Verified', 'Rejected', 'Outdated'
    verified_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES exam_subjects (id) ON DELETE SET NULL,
    FOREIGN KEY (topic_id) REFERENCES exam_topics (id) ON DELETE SET NULL,
    FOREIGN KEY (verified_by) REFERENCES users (id) ON DELETE SET NULL
);

-- 24. Resource Bookmarks
CREATE TABLE IF NOT EXISTS resource_bookmarks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    resource_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (resource_id) REFERENCES resources (id) ON DELETE CASCADE,
    UNIQUE(user_id, resource_id)
);

-- 25. Resource Reports
CREATE TABLE IF NOT EXISTS resource_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    resource_id INTEGER NOT NULL,
    reason TEXT NOT NULL,
    details TEXT,
    status TEXT DEFAULT 'Pending', -- 'Pending', 'Resolved', 'Dismissed'
    resolved_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (resource_id) REFERENCES resources (id) ON DELETE CASCADE,
    FOREIGN KEY (resolved_by) REFERENCES users (id) ON DELETE SET NULL
);

-- 26. Mock Tests
CREATE TABLE IF NOT EXISTS mock_tests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exam_id INTEGER NOT NULL,
    subject_id INTEGER,
    title TEXT NOT NULL,
    test_type TEXT DEFAULT 'Full Length', -- 'Full Length', 'Subject Wise', 'Topic Wise'
    duration_minutes INTEGER DEFAULT 60,
    total_questions INTEGER DEFAULT 20,
    marks_per_question REAL DEFAULT 1.0,
    negative_marking REAL DEFAULT 0.25,
    passing_percentage REAL DEFAULT 40.0,
    instructions TEXT,
    is_published INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (exam_id) REFERENCES exams (id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES exam_subjects (id) ON DELETE SET NULL
);

-- 27. Questions
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_id INTEGER NOT NULL,
    subject_id INTEGER,
    topic_id INTEGER,
    question_text TEXT NOT NULL,
    question_type TEXT DEFAULT 'MCQ',
    explanation TEXT,
    marks REAL DEFAULT 1.0,
    negative_marks REAL DEFAULT 0.25,
    difficulty TEXT DEFAULT 'Medium',
    FOREIGN KEY (test_id) REFERENCES mock_tests (id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES exam_subjects (id) ON DELETE SET NULL,
    FOREIGN KEY (topic_id) REFERENCES exam_topics (id) ON DELETE SET NULL
);

-- 28. Question Options
CREATE TABLE IF NOT EXISTS question_options (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL,
    option_letter TEXT NOT NULL, -- 'A', 'B', 'C', 'D'
    option_text TEXT NOT NULL,
    is_correct INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE
);

-- 29. Test Attempts
CREATE TABLE IF NOT EXISTS test_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    test_id INTEGER NOT NULL,
    score REAL DEFAULT 0.0,
    total_marks REAL DEFAULT 0.0,
    percentage REAL DEFAULT 0.0,
    accuracy REAL DEFAULT 0.0,
    time_taken_seconds INTEGER DEFAULT 0,
    status TEXT DEFAULT 'in_progress', -- 'in_progress', 'completed'
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (test_id) REFERENCES mock_tests (id) ON DELETE CASCADE
);

-- 30. Student Answers
CREATE TABLE IF NOT EXISTS student_answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    attempt_id INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    selected_option_id INTEGER,
    is_correct INTEGER DEFAULT 0,
    marks_awarded REAL DEFAULT 0.0,
    time_spent_seconds INTEGER DEFAULT 0,
    FOREIGN KEY (attempt_id) REFERENCES test_attempts (id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES questions (id) ON DELETE CASCADE,
    FOREIGN KEY (selected_option_id) REFERENCES question_options (id) ON DELETE SET NULL
);

-- 31. Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER, -- NULL means broadcast to all users
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    notification_type TEXT DEFAULT 'general', -- 'exam_alert', 'deadline', 'study_reminder', 'result', 'system'
    action_url TEXT,
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- 32. Notification Preferences
CREATE TABLE IF NOT EXISTS notification_preferences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    exam_alerts INTEGER NOT NULL DEFAULT 1,
    application_deadlines INTEGER NOT NULL DEFAULT 1,
    study_reminders INTEGER NOT NULL DEFAULT 1,
    result_alerts INTEGER NOT NULL DEFAULT 1,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- 33. Student Feedback
CREATE TABLE IF NOT EXISTS student_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    feedback_type TEXT DEFAULT 'Feedback', -- 'Feedback', 'Complaint', 'Suggestion'
    subject TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT DEFAULT 'Pending', -- 'Pending', 'Reviewed', 'Resolved'
    response_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- 34. Admin Activity Logs
CREATE TABLE IF NOT EXISTS admin_activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    admin_id INTEGER,
    action TEXT NOT NULL,
    target_type TEXT,
    target_id INTEGER,
    details TEXT,
    ip_address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (admin_id) REFERENCES users (id) ON DELETE SET NULL
);

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_exams_slug ON exams(slug);
CREATE INDEX IF NOT EXISTS idx_exams_category ON exams(category_id);
CREATE INDEX IF NOT EXISTS idx_exams_status ON exams(verification_status);
CREATE INDEX IF NOT EXISTS idx_study_items_plan ON study_plan_items(plan_id);
CREATE INDEX IF NOT EXISTS idx_questions_test ON questions(test_id);
CREATE INDEX IF NOT EXISTS idx_attempts_user ON test_attempts(user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, is_read);
CREATE INDEX IF NOT EXISTS idx_resources_exam ON resources(exam_id);
-- 35. Standardized Syllabus Concepts
CREATE TABLE IF NOT EXISTS syllabus_concepts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 36. Topic to Concept Mappings
CREATE TABLE IF NOT EXISTS topic_concept_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER NOT NULL,
    concept_id INTEGER NOT NULL,
    relationship_type TEXT NOT NULL
        CHECK (relationship_type IN ('exact', 'partial')),
    review_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (review_status IN ('pending', 'approved')),
    evidence TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (topic_id, concept_id),

    FOREIGN KEY (topic_id)
        REFERENCES exam_topics(id) ON DELETE CASCADE,

    FOREIGN KEY (concept_id)
        REFERENCES syllabus_concepts(id) ON DELETE CASCADE
);

-- Indexes for syllabus concept mapping
CREATE INDEX IF NOT EXISTS idx_topic_concept_topic
ON topic_concept_mappings(topic_id);

CREATE INDEX IF NOT EXISTS idx_topic_concept_concept
ON topic_concept_mappings(concept_id);

CREATE INDEX IF NOT EXISTS idx_topic_concept_status
ON topic_concept_mappings(review_status);

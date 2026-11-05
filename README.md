# EXAM COMPASS – Competitive Exam Discovery and Preparation Platform
> **Tagline:** *Find Your Exam, Find Your Direction*
> **Academic Project:** Final Year B.Tech Computer Science and Engineering Capstone Project

---

## 1. Project Overview

Students in India preparing for national and state-level competitive examinations (such as GATE, UPSC, SSC, Banking, Railways, and State PSCs) commonly encounter fragmented information across multiple disconnected websites. They struggle to find verified eligibility rules, understand syllabus overlap between different exams, access quality learning materials, and maintain realistic study schedules.

**Exam Compass** solves this problem by providing a centralized educational platform with:
- Strict, transparent eligibility checking (guaranteed to output *More Information Required* when criteria or profile inputs are unverified or missing).
- Data-driven Multi-Exam Comparison with direct Syllabus Overlap percentage calculations.
- Week-by-week combined study planning with automated chapter tracking saved in SQLite.
- Interactive timed mock test engine with negative marking, question navigation palettes, and detailed solutions.
- Comprehensive student performance analytics identifying strong and weak subjects.
- A secure, dedicated administrative portal featuring Role-Based Access Control (RBAC), exam verification workflows with change audit history, and staff invitations.

---

## 2. Technology Stack

Exam Compass strictly adheres to lightweight, production-grade educational technology:

- **Frontend:** HTML5, CSS3, Vanilla JavaScript (Strictly zero heavy external JS frameworks like React, Vue, or Angular; purely Vanilla JS Fetch API and DOM manipulation).
- **Backend:** Python 3.10+ & Flask 3.x
- **Database:** SQLite 3 with 34 relational tables, full ACID compliance, and foreign key enforcement (`PRAGMA foreign_keys = ON;`).
- **Security:** Werkzeug PBKDF2 Password Hashing, cryptographically secure secrets, session cookies, role verification decorators, and upload sanitization.
- **Testing:** Pytest test suite covering all modules.

---

## 3. Database Architecture (34 Relational Tables)

All records persist in SQLite across server restarts. The 34 relational tables defined in `schema.sql`:

1. `users`: Account credentials, hashed passwords, roles (`student`, `super_admin`, `exam_admin`, `content_admin`), active & verification flags.
2. `student_profiles`: Qualification hierarchy, academic stream, DOB, category (for relaxations), preferences, and career interests.
3. `admin_roles`: Staff role assignments and granters.
4. `admin_invitations`: Cryptographic tokens for authorized admin registrations.
5. `email_verification_tokens`: Secure token verification for student accounts.
6. `password_reset_tokens`: Time-limited tokens for password resets.
7. `exams`: Main exam catalogue, conducting agency, level, difficulty, verification status (`Pending`, `Verified`, `Rejected`, `Outdated`), and audit dates.
8. `exam_categories`: Engineering, Civil Services, SSC, Banking, Railways, State PSC, Defence, Teaching.
9. `exam_cycles`: Cycle year, status, and active cycle indicators.
10. `eligibility_criteria`: Min/max age, minimum qualification, eligible degree streams, category relaxation JSON mappings, and verification status.
11. `exam_subjects`: Subjects and marks weightage per exam.
12. `exam_topics`: Sub-topics, estimated hours, and difficulty.
13. `exam_dates`: Milestones with explicit flags (`Confirmed`, `Tentative`, `Expected`, `Not yet announced`).
14. `exam_stages`: Selection stages journey timeline (e.g. Prelims -> Mains -> Interview).
15. `exam_sources`: Gazette notifications and official conducting bodies URLs.
16. `exam_update_history`: Audit trail of verification status changes with administrative reasons.
17. `saved_exams`: Student bookmarked examinations.
18. `selected_exams`: Student primary preparation targets.
19. `exam_comparisons`: Persisted multi-exam comparison logs.
20. `study_plans`: Student study plans, targets, hours/day, and preparation level.
21. `study_plan_items`: Week-by-week and day-by-day scheduled topics with statuses (`pending`, `completed`, `revision`).
22. `topic_progress`: Aggregated user topic mastery and revision counts.
23. `resources`: PDF lecture notes, PYQs, YouTube links, and study materials.
24. `resource_bookmarks`: Student saved learning resources.
25. `resource_reports`: Moderation reports for broken links or outdated materials.
26. `mock_tests`: Test suites, duration, question counts, marks, and negative marking rules.
27. `questions`: Multiple-choice questions with marks, negative marking, and explanations.
28. `question_options`: 4 options per question with correctness flags.
29. `test_attempts`: Student test attempts, scores, percentage, accuracy, and elapsed time.
30. `student_answers`: Individual answers per question, correctness, and marks awarded.
31. `notifications`: Broadcast and user-specific alerts.
32. `notification_preferences`: Alert preferences per student.
33. `student_feedback`: Feedback, complaints, and administrative replies.
34. `admin_activity_logs`: Forensic audit logs of all staff operations with IP addresses.

---

## 4. Implemented Modules

### Module 1: User Management & Authentication
- Student registration, password hashing (Werkzeug), email duplicate prevention.
- Email verification (with development-mode token notice).
- Secure session management, login, logout, and password recovery.
- Student profile with qualification levels (`10th` to `PhD`), academic streams, DOB, and category.
- Administrative authentication with RBAC (`Super Admin`, `Exam Admin`, `Content Admin`).
- Public admin registration is disabled; staff accounts are created via invitation only.

### Module 2: Exam Discovery and Recommendation
- Advanced search and multi-filtering (keyword, category, qualification, academic stream, level).
- Strict Eligibility Checker: evaluates DOB/age, qualification hierarchy, stream matching, and category age relaxations.
- Strict Business Rule: returns **More Information Required** whenever criteria are unverified/pending or student profile data is missing.
- Transparent Exam Compatibility Score (%) with explicit disclaimer that it reflects suitability based on profile alignment, NOT passing probability.

### Module 3: Comprehensive Exam Information
- Detailed information page with tabbed navigation: Overview, Syllabus, Pattern, Dates, Stages, Career Scope, Resources, and History.
- Examination Journey visual timeline (e.g., Notification -> CBT-1 -> CBT-2 -> Interview).
- Clear date status badges: Confirmed, Tentative, Expected, Not yet announced.
- Official notification and application portal links.

### Module 4: Multi-Exam Comparison & Syllabus Overlap Engine
- Compare 2 to 4 exams side-by-side in structured tables.
- Syllabus Overlap Engine: calculates overlap percentage strictly from database topics:
  $$\text{Overlap \%} = \frac{\text{Shared Topics}}{\text{Total Unique Topics}} \times 100$$
- Highlights shared subjects, common topics, and exam-specific topics.

### Module 5: Personalized Study Planning
- Multi-exam study planner avoiding duplicate study of overlapping subjects.
- Configurable inputs: start date, target exam date, study hours/day, days/week, preparation level.
- Generates week-by-week schedule persisted in SQLite.
- Students mark topics as `Pending`, `Completed`, or `Needs Revision`.

### Module 6: Learning Resources Management
- Centralized repository of PDF Notes, Previous Year Question Papers (PYQs), and YouTube lectures.
- Secure PDF upload handling with file type whitelist, size limits, and path traversal protection.
- Resource bookmarking and reporting of broken/outdated resources.
- Topic-wise weightage analysis based on actual past papers with clear data-unavailable messages if unverified.

### Module 7: Quizzes, Mock Tests & Performance Analysis
- Timed mock test runner in Vanilla JavaScript with real-time countdown timer.
- Interactive question navigation palette with color-coded states (Answered, Unanswered, Active).
- Server-side score evaluation with negative marking.
- Detailed test review with question-by-question explanations.
- Performance Analysis dashboard tracking average score, overall accuracy, strong subjects (>70%), weak subjects (<50%), and targeted revision recommendations.

### Module 8: Notifications & Reminders
- Deadline alerts for saved and target examinations.
- Unread count badge and mark-as-read controls.
- Administrative broadcast announcements.

### Module 9: Personalized Student Dashboard
- Real-time personal statistics (Target Exams, Bookmarks, Study Progress %, Average Test Score).
- Upcoming Deadlines alert card with countdown days.
- Active study plan schedule and next chapter targets.
- Top recommended exams with compatibility breakdown.
- Recent mock test history and notifications.

### Module 10: Admin Panel & Management
- Separate administrative portal with dark navy styling.
- Role-Based Access Control enforcing Super Admin, Exam Admin, and Content Admin roles.
- Exam CRUD and verification workflow with audit logging.
- Resource upload moderation and broken report resolution.
- Mock test creation and question bank management.
- Student account management (activate/deactivate).
- Student feedback and complaint review.
- Administrative invitation generation and complete activity audit trail.

---

## 5. Local Setup & Execution Instructions (Linux)

### Prerequisites
- Python 3.10 or higher
- SQLite3
- Git

### Step-by-Step Setup

1. **Navigate to the Project Directory:**
   ```bash
   cd /home/rgukt-basar/.gemini/antigravity/scratch/ExamCompass
   ```

2. **Create and Activate Virtual Environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize Database and Seed Realistic Exam Data:**
   ```bash
   python seed_data.py
   ```

5. **Initialize Super Admin Account (CLI Setup):**
   ```bash
   python create_super_admin.py --email admin@examcompass.edu --name "Super Administrator" --password "AdminPass123!"
   ```
   *(Or run `python create_super_admin.py` without arguments to be prompted securely).*

6. **Run the Test Suite (Pytest):**
   ```bash
   pytest tests/ -v
   ```

7. **Start the Flask Development Server:**
   ```bash
   python run.py
   ```

8. **Access the Website:**
   Open your browser and navigate to:
   ```
   http://127.0.0.1:5000/
   ```

---

## 6. Pre-Configured Demo Accounts

For immediate evaluation and demonstration:

### 1. Super Administrator Account
- **Portal URL:** `http://127.0.0.1:5000/admin/login`
- **Email:** `admin@examcompass.edu`
- **Password:** `AdminPass123!`
- **Role:** Super Admin (Full access to exam verification, resource management, test question banks, student moderation, staff invites, and audit logs).

### 2. Student Account
- **Portal URL:** `http://127.0.0.1:5000/login`
- **Email:** `student@examcompass.edu`
- **Password:** `StudentPass123!`
- **Profile:** Ananya Verma (Bachelor in Computer Science & Engineering, General category, interested in Software PSUs & Civil Services).

*(New students can also freely register at `/register` and complete email verification using the on-screen development token).*

---

## 7. Project File Structure

```
ExamCompass/
│
├── app/
│   ├── __init__.py                # Flask application factory, filters, error handlers
│   ├── db.py                      # SQLite connection, helper queries, schema initializer
│   ├── extensions.py              # Input sanitization and validators
│   │
│   ├── services/                  # Core Business & Algorithmic Engines
│   │   ├── auth_service.py        # Registration, hashing, token verification, RBAC
│   │   ├── eligibility_engine.py  # Strict eligibility logic & provisional detection
│   │   ├── recommendation_engine.py # Compatibility score breakdown & ranking
│   │   ├── comparison_engine.py   # Multi-exam syllabus overlap calculator
│   │   ├── study_plan_engine.py   # Combined preparation scheduler & tracking
│   │   ├── test_engine.py         # Mock test execution, negative marking, analytics
│   │   └── notification_service.py # Deadline reminders & broadcast notifications
│   │
│   ├── utils/
│   │   ├── auth_decorators.py     # @login_required, @student_required, @admin_required
│   │   ├── security.py            # Password hashing, cryptographic tokens, audit logging
│   │   └── upload_handler.py      # Secure PDF uploads with whitelist & traversal check
│   │
│   ├── routes/                    # Flask Blueprints
│   │   ├── public.py              # Home, discovery, exam details, about, contact
│   │   ├── auth.py                # Student & admin auth, verification, password reset
│   │   ├── student.py             # Student dashboard, profile, planner, tests, analytics
│   │   ├── admin.py               # Admin dashboard, exam CRUD, resources, questions, logs
│   │   └── api.py                 # REST JSON endpoints for search, eligibility, submit
│   │
│   ├── templates/                 # Jinja2 HTML Templates
│   │   ├── base.html              # Master layout with EdTech Navy Blue design system
│   │   ├── public/                # index, discovery, exam_details, about, contact, 404
│   │   ├── auth/                  # login, register, verify_notice, reset, admin_login
│   │   ├── student/               # dashboard, profile, recommendations, comparison, study_planner, resources, tests, test_runner, test_result, performance, notifications, feedback
│   │   └── admin/                 # dashboard, exams, exam_create, exam_edit, resources, tests, questions, students, feedback, invitations, activity_logs
│   │
│   └── static/
│       ├── css/
│       │   ├── style.css          # Design system, cards, typography, responsive grids
│       │   ├── student.css        # Student dashboard, progress bars, test runner layout
│       │   └── admin.css          # Admin portal dark-navy sidebar and action tables
│       ├── js/
│       │   ├── main.js            # Global navbar, alerts, bookmark event listeners
│       │   ├── discovery.js       # Live search, multi-filters, dynamic card rendering
│       │   ├── comparison.js      # Multi-exam selector, syllabus overlap visualizer
│       │   ├── study_plan.js      # Plan generator modal, weekly status update sync
│       │   └── test_runner.js     # Real-time countdown timer, palette, submission
│       └── uploads/               # Verified uploaded PDF notes
│
├── instance/
│   └── exam_compass.db            # Persistent SQLite database
├── schema.sql                     # Full 34-table relational database schema DDL
├── seed_data.py                   # Realistic examination seed datasets (GATE, UPSC, SSC, etc.)
├── create_super_admin.py          # Secure CLI command to initialize Super Admin
├── pytest.ini                     # Pytest configuration
├── tests/                         # Pytest test suite (22 unit & integration tests)
├── config.py                      # Development, Testing, Production configurations
├── run.py                         # Application entrypoint
├── requirements.txt               # Dependencies
├── .env.example                   # Environment variable template
├── .gitignore                     # Git ignore rules
└── README.md                      # Project documentation
```

---

## 8. Verification & Test Suite Summary

All 22 automated test suites in `tests/` pass with zero failures:
```
tests/test_admin.py::test_admin_exam_crud_and_verification PASSED
tests/test_admin.py::test_admin_invite_generation PASSED
tests/test_auth.py::test_student_registration PASSED
tests/test_auth.py::test_duplicate_registration_fails PASSED
tests/test_auth.py::test_student_login_success PASSED
tests/test_auth.py::test_student_login_invalid_password PASSED
tests/test_auth.py::test_student_logout PASSED
tests/test_auth.py::test_protected_routes_require_login PASSED
tests/test_auth.py::test_role_based_security_student_cannot_access_admin PASSED
tests/test_auth.py::test_admin_login PASSED
tests/test_comparison.py::test_syllabus_overlap_calculation PASSED
tests/test_comparison.py::test_comparison_api_endpoint PASSED
tests/test_eligibility.py::test_eligibility_confirmed_eligible PASSED
tests/test_eligibility.py::test_eligibility_not_eligible_due_to_age PASSED
tests/test_eligibility.py::test_eligibility_more_info_required_when_unverified PASSED
tests/test_eligibility.py::test_eligibility_more_info_required_when_profile_missing_dob PASSED
tests/test_exams.py::test_exam_search_and_discovery PASSED
tests/test_exams.py::test_exam_details_view PASSED
tests/test_exams.py::test_save_and_select_exam_toggles PASSED
tests/test_mock_tests.py::test_mock_test_evaluation_with_negative_marking PASSED
tests/test_notifications.py::test_notification_lifecycle PASSED
tests/test_study_plan.py::test_study_plan_generation_and_persistence PASSED

============================= 22 passed in 19.59s ==============================
```

---

## 9. Academic Project Verification

Built for final year B.Tech Computer Science and Engineering examination presentation. Demonstrates full-stack software architecture, relational database engineering, defensive web security, algorithmic syllabus overlap parsing, and responsive human-centered UI/UX design.

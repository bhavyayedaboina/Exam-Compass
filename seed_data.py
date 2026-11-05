import json
from app import create_app
from app.db import get_db, init_db

def seed_database():
    app = create_app('development')
    with app.app_context():
        # Initialize schema first
        init_db(app)
        db = get_db()
        print("🌱 Seeding Exam Compass database with illustrative competitive examination records...")

        # 1. Categories
        categories = [
            ("Engineering & Technology", "engineering", "Competitive examinations for engineering graduates and postgraduate admissions (e.g., GATE, ESE)", "fas fa-cogs"),
            ("Civil Services", "civil-services", "Central and state civil administrative services (e.g., UPSC CSE, State PSC)", "fas fa-landmark"),
            ("Staff Selection Commission", "ssc", "Recruitment for non-technical Group B and C posts in Ministries and Departments (e.g., SSC CGL, CHSL)", "fas fa-briefcase"),
            ("Banking & Insurance", "banking", "Recruitment for Probationary Officers and Clerks in public sector banks (e.g., IBPS, SBI)", "fas fa-university"),
            ("Railway Recruitment", "railway", "Indian Railways technical and non-technical staff selections (e.g., RRB NTPC, JE)", "fas fa-train"),
            ("State Public Service", "state-psc", "State-level administrative and departmental officer services", "fas fa-map-marker-alt"),
            ("Defence Services", "defence", "Armed forces officer entries (e.g., NDA, CDS, AFCAT)", "fas fa-shield-alt"),
            ("Teaching & Research", "teaching", "National eligibility tests for lectureship and research fellowships (e.g., UGC-NET, CTET)", "fas fa-chalkboard-teacher")
        ]

        db.executemany(
            "INSERT OR IGNORE INTO exam_categories (name, slug, description, icon) VALUES (?, ?, ?, ?)",
            categories
        )
        db.commit()

        # Get category IDs
        cats = {row['slug']: row['id'] for row in db.execute("SELECT id, slug FROM exam_categories").fetchall()}

        # 2. Examinations
        existing_exam_count = db.execute("SELECT COUNT(*) as c FROM exams").fetchone()['c']
        if existing_exam_count > 0:
            print(f"ℹ️ Database already contains {existing_exam_count} examination records. Skipping duplicate seeding.")
            return

        exams_data = [
            {
                "title": "GATE Computer Science & Information Technology (CS)",
                "slug": "gate-cs",
                "code": "GATE-CS",
                "conducting_body": "Indian Institute of Science / IITs (Rotational)",
                "category_id": cats["engineering"],
                "description": "Graduate Aptitude Test in Engineering (GATE) is a national-level comprehensive examination that tests the comprehensive understanding of various undergraduate subjects in engineering and technology for admission into Master's programs and PSU recruitments.",
                "official_website": "https://gate2026.iit.ac.in",
                "notification_url": "https://gate2026.iit.ac.in/notifications",
                "application_url": "https://gate2026.iit.ac.in/apply",
                "exam_level": "National",
                "difficulty_level": "Hard",
                "verification_status": "Verified",
                "benefits_career": "Direct recruitment into top Maharatna & Navratna PSUs (IOCL, NTPC, ONGC, BARC, ISRO) as Executive Trainee, M.Tech/Ph.D. admissions in IITs/IISc with MHRD monthly stipends.",
                "eligibility": {
                    "min_age": None,
                    "max_age": None,
                    "min_qualification": "Bachelor",
                    "eligible_streams": "Computer Science & Engineering, Information Technology, MCA, M.Sc Computer Science",
                    "category_relaxations_json": json.dumps({"General": 0, "OBC": 0, "SC": 0, "ST": 0}),
                    "min_percentage": 50.0,
                    "verification_status": "Verified",
                    "notes": "Candidates in the final year of their qualifying degree or graduates are eligible. No upper age limit."
                },
                "stages": [
                    (1, "Computer Based Test (CBT)", "Single paper of 3 hours duration containing 65 questions carrying a total of 100 marks.", "Online CBT", 100)
                ],
                "dates": [
                    ("Application Process Start", "2026-08-25", "Confirmed", "Official online portal open for registration"),
                    ("Application Deadline", "2026-10-15", "Confirmed", "Regular fee submission closing date"),
                    ("Admit Card Availability", "2027-01-05", "Tentative", "Available on the application portal"),
                    ("GATE 2027 Examination", "2027-02-06", "Confirmed", "National examination across regional centers")
                ],
                "subjects": [
                    ("General Aptitude", "GA", 15, [
                        ("Verbal Ability", "Grammar, sentence completion, verbal reasoning", 4, "Easy"),
                        ("Quantitative Aptitude", "Arithmetic, algebra, data interpretation, permutations", 6, "Medium"),
                        ("Analytical Aptitude", "Logical deduction, analogy, spatial aptitude", 4, "Medium")
                    ]),
                    ("Discrete Mathematics", "DM", 15, [
                        ("Propositional and First Order Logic", "Truth tables, predicates, quantifiers", 5, "Medium"),
                        ("Sets, Relations, Functions, Partial Orders and Lattices", "Equivalence relations, groups", 6, "Medium"),
                        ("Graph Theory", "Connectivity, matching, coloring, trees", 8, "Hard"),
                        ("Combinatorics", "Counting, recurrence relations, generating functions", 6, "Hard")
                    ]),
                    ("Operating Systems", "OS", 10, [
                        ("Processes and Threads", "Process control blocks, CPU scheduling algorithms", 6, "Medium"),
                        ("Concurrency and Synchronization", "Semaphores, monitors, classical synchronization problems", 8, "Hard"),
                        ("Deadlocks", "Deadlock detection, prevention, avoidance, banker's algorithm", 5, "Medium"),
                        ("Memory Management", "Paging, segmentation, virtual memory, page replacement", 8, "Hard")
                    ]),
                    ("Database Management Systems", "DBMS", 10, [
                        ("ER-Model and Relational Model", "Relational algebra, tuple calculus", 6, "Medium"),
                        ("SQL and Normalization", "DDL, DML, 1NF, 2NF, 3NF, BCNF, lossless join", 8, "Medium"),
                        ("Transactions and Concurrency Control", "ACID properties, serializability, two-phase locking", 8, "Hard")
                    ]),
                    ("Computer Networks", "CN", 10, [
                        ("Concept of Layering", "OSI, TCP/IP protocol suite", 4, "Easy"),
                        ("Data Link Layer", "Framing, error detection, flow control (stop & wait, sliding window)", 6, "Medium"),
                        ("Network Layer and Routing", "IPv4, IPv6, routing algorithms (distance vector, link state)", 8, "Hard"),
                        ("Transport Layer Protocols", "TCP, UDP, congestion control, socket addressing", 7, "Medium")
                    ])
                ]
            },
            {
                "title": "UPSC Civil Services Examination (CSE)",
                "slug": "upsc-cse",
                "code": "UPSC-CSE",
                "conducting_body": "Union Public Service Commission",
                "category_id": cats["civil-services"],
                "description": "The Civil Services Examination (CSE) is a prestigious national competitive examination in India conducted by the Union Public Service Commission for recruitment to higher Civil Services of the Government of India, including IAS, IPS, and IFS.",
                "official_website": "https://upsc.gov.in",
                "notification_url": "https://upsc.gov.in/examinations/active-exams",
                "application_url": "https://upsconline.nic.in",
                "exam_level": "National",
                "difficulty_level": "Very Hard",
                "verification_status": "Verified",
                "benefits_career": "Appointment to premier administrative leadership positions (District Magistrate, Superintendent of Police, Ambassador, Cabinet Secretary), prestigious public service with broad policymaking authority.",
                "eligibility": {
                    "min_age": 21,
                    "max_age": 32,
                    "min_qualification": "Bachelor",
                    "eligible_streams": "Any discipline / Any graduate degree recognized by UGC",
                    "category_relaxations_json": json.dumps({"General": 0, "OBC": 3, "SC": 5, "ST": 5, "EWS": 0}),
                    "min_percentage": 0.0,
                    "verification_status": "Verified",
                    "notes": "Candidate must hold a Bachelor's degree in any discipline. General: max 6 attempts; OBC: 9 attempts; SC/ST: unlimited attempts until age limit."
                },
                "stages": [
                    (1, "Preliminary Examination (Objective)", "Paper-I (General Studies) 200 marks + Paper-II (CSAT Qualifying) 200 marks.", "Offline Pen & Paper", 400),
                    (2, "Main Examination (Written)", "9 descriptive subjective papers totaling 1750 marks.", "Offline Pen & Paper", 1750),
                    (3, "Personality Test (Interview)", "Board interview evaluating leadership, balance of judgment, intellectual integrity.", "Interview", 275)
                ],
                "dates": [
                    ("Official Notification Release", "2026-02-14", "Confirmed", "UPSC official annual calendar release"),
                    ("Application Deadline", "2026-03-05", "Confirmed", "Closing date for online submission"),
                    ("Preliminary Examination", "2026-05-24", "Confirmed", "Two sessions nationwide"),
                    ("Civil Services Mains Examination", "2026-09-18", "Tentative", "5-day subjective examination")
                ],
                "subjects": [
                    ("General Studies - History & Geography", "GS-I", 100, [
                        ("Indian Heritage and Culture", "Art forms, literature and architecture from ancient to modern times", 12, "Medium"),
                        ("Modern Indian History", "Significant events, personalities, freedom struggle stages", 15, "Medium"),
                        ("Physical and Human Geography", "Salient features of world physical geography, distribution of resources", 14, "Hard")
                    ]),
                    ("General Studies - Polity & Governance", "GS-II", 100, [
                        ("Indian Constitution", "Historical underpinnings, evolution, amendments, basic structure", 16, "Hard"),
                        ("Governance & Public Policy", "Role of civil services, e-governance applications, accountability", 10, "Medium"),
                        ("International Relations", "India and its neighborhood relations, bilateral agreements", 12, "Medium")
                    ]),
                    ("CSAT / Aptitude & Reasoning", "CSAT", 100, [
                        ("Reading Comprehension", "Complex passages with analytical questions", 8, "Medium"),
                        ("Logical Reasoning and Analytical Ability", "Deductions, seating arrangement, syllogisms", 10, "Medium"),
                        ("Quantitative Aptitude & Basic Numeracy", "Numbers, proportions, percentages, data interpretation", 12, "Medium")
                    ])
                ]
            },
            {
                "title": "SSC Combined Graduate Level (CGL)",
                "slug": "ssc-cgl",
                "code": "SSC-CGL",
                "conducting_body": "Staff Selection Commission",
                "category_id": cats["ssc"],
                "description": "Staff Selection Commission Combined Graduate Level Examination is conducted to recruit staff to various Group B and Group C posts in ministries, government departments and subordinate offices.",
                "official_website": "https://ssc.gov.in",
                "notification_url": "https://ssc.gov.in/notices",
                "application_url": "https://ssc.gov.in/apply",
                "exam_level": "National",
                "difficulty_level": "Medium",
                "verification_status": "Verified",
                "benefits_career": "Appointed as Assistant Section Officer (ASO), Inspector of Income Tax, Central Excise Inspector, Assistant Enforcement Officer with stable central government pay scale and perks.",
                "eligibility": {
                    "min_age": 18,
                    "max_age": 30,
                    "min_qualification": "Bachelor",
                    "eligible_streams": "Any Graduate degree from a recognized University",
                    "category_relaxations_json": json.dumps({"General": 0, "OBC": 3, "SC": 5, "ST": 5}),
                    "min_percentage": 0.0,
                    "verification_status": "Verified",
                    "notes": "Age criteria varies from 18-27 or 20-30 depending on the specific post applied for."
                },
                "stages": [
                    (1, "Tier-I Examination", "Computer-based examination with 100 questions of 200 marks covering General Intelligence, General Awareness, Quantitative Aptitude, English.", "Online CBT", 200),
                    (2, "Tier-II Examination", "Mathematical Abilities, Reasoning, English, General Awareness, Computer Knowledge and Data Entry Speed Test.", "Online CBT", 390)
                ],
                "dates": [
                    ("Tier-I Notification", "2026-06-10", "Confirmed", "Official notice on ssc.gov.in"),
                    ("Application Last Date", "2026-07-10", "Confirmed", "Online registration deadline"),
                    ("Tier-I CBT Examination", "2026-09-12", "Tentative", "Scheduled across shifts")
                ],
                "subjects": [
                    ("Quantitative Aptitude", "QA", 50, [
                        ("Arithmetic Operations", "Percentages, profit and loss, ratio & proportion, time & work", 8, "Medium"),
                        ("Algebra & Number Systems", "Basic algebraic identities, elementary surds", 7, "Medium"),
                        ("Geometry & Mensuration", "Triangles, circles, chords, prisms, cylinders", 10, "Hard"),
                        ("Data Interpretation", "Histogram, frequency polygon, bar-diagram, pie-chart", 6, "Medium")
                    ]),
                    ("General Intelligence & Reasoning", "GIR", 50, [
                        ("Analogies and Similarities", "Semantic analogy, symbolic operations, figure analogy", 6, "Easy"),
                        ("Coding-Decoding & Series", "Number series, letter series, semantic series", 5, "Easy"),
                        ("Syllogisms and Venn Diagrams", "Logical deduction, critical reasoning", 6, "Medium")
                    ]),
                    ("English Language & Comprehension", "ENG", 50, [
                        ("Vocabulary & Synonyms/Antonyms", "One word substitution, idioms and phrases", 8, "Medium"),
                        ("Grammar & Error Spotting", "Parts of speech, sentence correction, active/passive voice", 8, "Medium"),
                        ("Reading Comprehension", "Close test, passage analysis", 6, "Medium")
                    ]),
                    ("General Awareness", "GAW", 50, [
                        ("History and Culture", "Ancient, medieval, modern Indian history", 8, "Medium"),
                        ("General Science", "Physics, chemistry, biology daily applications", 8, "Medium"),
                        ("Current Affairs and Polity", "Indian constitution, national and international events", 8, "Medium")
                    ])
                ]
            },
            {
                "title": "IBPS Probationary Officer (PO / MT)",
                "slug": "ibps-po",
                "code": "IBPS-PO",
                "conducting_body": "Institute of Banking Personnel Selection",
                "category_id": cats["banking"],
                "description": "IBPS PO recruitment examination is conducted for hiring Probationary Officers and Management Trainees in participating public sector banks across India.",
                "official_website": "https://www.ibps.in",
                "notification_url": "https://www.ibps.in/crp-po-mt/",
                "application_url": "https://ibpsonline.ibps.in",
                "exam_level": "National",
                "difficulty_level": "Hard",
                "verification_status": "Verified",
                "benefits_career": "Fast-track career growth in banking, subsidized loans, leased accommodation, performance incentives, opportunity to rise to General Manager and Board levels.",
                "eligibility": {
                    "min_age": 20,
                    "max_age": 30,
                    "min_qualification": "Bachelor",
                    "eligible_streams": "Any Degree (Graduation) in any discipline from a recognized University",
                    "category_relaxations_json": json.dumps({"General": 0, "OBC": 3, "SC": 5, "ST": 5}),
                    "min_percentage": 0.0,
                    "verification_status": "Verified",
                    "notes": "Candidate must possess valid Mark-sheet / Degree Certificate supporting graduation on the registration day."
                },
                "stages": [
                    (1, "Preliminary Examination", "100 marks objective test of 1 hour with sectional timers (English, Quantitative Aptitude, Reasoning).", "Online CBT", 100),
                    (2, "Main Examination", "Objective test (200 marks) + Descriptive English letter/essay test (25 marks).", "Online CBT", 225),
                    (3, "Common Interview", "Conducted by participating banks and coordinated by IBPS.", "Interview", 100)
                ],
                "dates": [
                    ("Notification Release", "2026-08-01", "Confirmed", "IBPS official notification"),
                    ("Application Window", "2026-08-01", "Confirmed", "Opening date for online registration"),
                    ("Preliminary Exam Date", "2026-10-18", "Tentative", "Scheduled across weekends"),
                    ("Main Exam Date", "2026-11-28", "Tentative", "Single day test for qualified candidates")
                ],
                "subjects": [
                    ("Quantitative Aptitude", "QA", 35, [
                        ("Data Interpretation & Caselets", "Table graphs, radar graphs, missing DIs", 10, "Hard"),
                        ("Arithmetic Word Problems", "Profit & loss, mixtures, time-speed-distance, partnerships", 8, "Medium"),
                        ("Quadratic Equations & Series", "Wrong number series, algebra comparison", 6, "Medium")
                    ]),
                    ("Reasoning Ability", "RA", 35, [
                        ("Seating Arrangements & Puzzles", "Linear, circular, floor, box, flat puzzles with multiple variables", 14, "Hard"),
                        ("Syllogisms and Inequalities", "Coded inequalities, reverse syllogisms", 6, "Medium"),
                        ("Input-Output & Coding", "Machine input-output, directional sense", 7, "Medium")
                    ]),
                    ("English Language", "ENG", 30, [
                        ("Reading Comprehension", "Financial and socioeconomic passage comprehension", 8, "Hard"),
                        ("Error Detection & Sentence Rearrangement", "Para-jumbles, sentence connectors", 6, "Medium")
                    ]),
                    ("Banking & Financial Awareness", "BA", 40, [
                        ("RBI Monetary Policy & Banking Terms", "Repo rate, CRR, SLR, Basel norms, priority sector lending", 8, "Medium"),
                        ("Current Financial News", "Mergers, budgets, banking technology (UPI, CBDC)", 8, "Medium")
                    ])
                ]
            },
            {
                "title": "RRB Non-Technical Popular Categories (NTPC)",
                "slug": "rrb-ntpc",
                "code": "RRB-NTPC",
                "conducting_body": "Railway Recruitment Boards",
                "category_id": cats["railway"],
                "description": "RRB NTPC recruits for Graduate and Undergraduate posts such as Station Master, Goods Train Manager, Commercial Apprentice, and Traffic Assistant in Indian Railways.",
                "official_website": "https://www.rrbcdg.gov.in",
                "notification_url": "https://www.rrbcdg.gov.in/notifications",
                "application_url": "https://www.rrbapply.gov.in",
                "exam_level": "National",
                "difficulty_level": "Medium",
                "verification_status": "Verified",
                "benefits_career": "Permanent central railway service, railway travel passes, medical benefits, housing quarters, running allowances for operating staff.",
                "eligibility": {
                    "min_age": 18,
                    "max_age": 33,
                    "min_qualification": "12th",
                    "eligible_streams": "12th (+2 Stage) for Undergraduate posts; University degree for Graduate posts",
                    "category_relaxations_json": json.dumps({"General": 0, "OBC": 3, "SC": 5, "ST": 5}),
                    "min_percentage": 50.0,
                    "verification_status": "Verified",
                    "notes": "Separate qualification criteria applies for Level 2/3 (12th passed) and Level 4/5/6 (Graduate)."
                },
                "stages": [
                    (1, "1st Stage Computer Based Test (CBT-1)", "Screening test of 100 questions (40 General Awareness, 30 Math, 30 Reasoning).", "Online CBT", 100),
                    (2, "2nd Stage Computer Based Test (CBT-2)", "Post-specific merit test of 120 questions.", "Online CBT", 120),
                    (3, "Computer Based Aptitude Test / Typing Skill Test", "Typing test or Psycho-technical test for Station Master.", "Online CBT", 0)
                ],
                "dates": [
                    ("CEN Notification", "2026-09-05", "Confirmed", "Central Employment Notice published"),
                    ("Online Applications End", "2026-10-06", "Confirmed", "Fee payment and registration closes"),
                    ("CBT-1 Examination", "2026-12-15", "Tentative", "Multi-phase national examination")
                ],
                "subjects": [
                    ("Mathematics", "MATH", 30, [
                        ("Number Systems & Fractions", "BODMAS, decimals, fractions, LCM, HCF", 6, "Easy"),
                        ("Percentages & Simple/Compound Interest", "Profit & loss, ratio, work & time", 8, "Medium"),
                        ("Elementary Algebra & Trigonometry", "Heights and distances, elementary geometry", 8, "Medium")
                    ]),
                    ("General Intelligence & Reasoning", "GIR", 30, [
                        ("Analogies and Number Puzzle", "Mathematical operations, relationships, puzzle", 6, "Easy"),
                        ("Data Sufficiency & Conclusions", "Statement-conclusion, statement-courses of action", 6, "Medium"),
                        ("Coding-Decoding & Venn Diagrams", "Analytical reasoning", 6, "Easy")
                    ]),
                    ("General Awareness", "GA", 40, [
                        ("Indian Railways & Transport History", "Rail budget, zones, flagship trains", 6, "Easy"),
                        ("General Science & Environmental Issues", "Basic 10th standard physics, chemistry, biology", 10, "Medium"),
                        ("Current Events of National Importance", "Sports, awards, prominent personalities", 8, "Medium")
                    ])
                ]
            },
            {
                "title": "State PSC Combined Services Examination",
                "slug": "state-psc-cse",
                "code": "STATE-PSC",
                "conducting_body": "State Public Service Commission",
                "category_id": cats["state-psc"],
                "description": "State level premier administrative examination for selection of Deputy Collectors, Deputy Superintendents of Police (DSP), Commercial Tax Officers, and Block Development Officers.",
                "official_website": "https://psc.state.gov.in",
                "notification_url": "https://psc.state.gov.in/notifications",
                "application_url": "https://psc.state.gov.in/apply",
                "exam_level": "State",
                "difficulty_level": "Hard",
                "verification_status": "Verified",
                "benefits_career": "Premier state executive gazetted service, rapid local administrative postings, protocol authority, subsequent induction into IAS/IPS cadre.",
                "eligibility": {
                    "min_age": 21,
                    "max_age": 35,
                    "min_qualification": "Bachelor",
                    "eligible_streams": "Graduate degree in any discipline",
                    "category_relaxations_json": json.dumps({"General": 0, "OBC": 5, "SC": 5, "ST": 5}),
                    "min_percentage": 0.0,
                    "verification_status": "Verified",
                    "notes": "State domicile candidates receive reservation benefits. Physical standard measurements apply for DSP posts."
                },
                "stages": [
                    (1, "Preliminary Screening Test", "Objective GS and State General Knowledge test.", "Offline Pen & Paper", 150),
                    (2, "Main Written Examination", "Conventional descriptive papers including State History, Culture, Economy.", "Offline Pen & Paper", 900),
                    (3, "Interview", "Oral viva-voce before PSC members.", "Interview", 100)
                ],
                "dates": [
                    ("State Notification", "2026-07-20", "Confirmed", "Official gazette notice"),
                    ("Preliminary Exam Date", "2026-11-15", "Tentative", "Scheduled at all district headquarters")
                ],
                "subjects": [
                    ("General Studies & State Knowledge", "GS-ST", 100, [
                        ("State History, Heritage & Culture", "Ancient to modern state history, tribal art, festivals", 14, "Medium"),
                        ("Indian Polity & Governance", "State legislature, panchayati raj institutions, administration", 12, "Medium"),
                        ("Economy and Planning", "State agriculture, industrial corridors, budget schemes", 12, "Medium")
                    ]),
                    ("General Aptitude & Reasoning", "GAR", 50, [
                        ("Logical Reasoning", "Analytical ability and data interpretation", 8, "Medium"),
                        ("General English & Language Comprehension", "Basic grammar, comprehension passages", 8, "Easy")
                    ])
                ]
            }
        ]

        # Insert Examinations and structured sub-tables
        for edata in exams_data:
            exam_id = db.execute(
                """
                INSERT INTO exams (title, slug, code, conducting_body, category_id, description,
                                   official_website, notification_url, application_url, exam_level,
                                   difficulty_level, verification_status, last_verified_date,
                                   benefits_career, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, date('now'), ?, datetime('now'), datetime('now'))
                """,
                (
                    edata["title"], edata["slug"], edata["code"], edata["conducting_body"],
                    edata["category_id"], edata["description"], edata["official_website"],
                    edata["notification_url"], edata["application_url"], edata["exam_level"],
                    edata["difficulty_level"], edata["verification_status"], edata["benefits_career"]
                )
            ).lastrowid

            # Eligibility
            el = edata["eligibility"]
            db.execute(
                """
                INSERT INTO eligibility_criteria (exam_id, min_age, max_age, min_qualification,
                                                  eligible_streams, category_relaxations_json,
                                                  min_percentage, verification_status, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exam_id, el["min_age"], el["max_age"], el["min_qualification"],
                    el["eligible_streams"], el["category_relaxations_json"],
                    el["min_percentage"], el["verification_status"], el["notes"]
                )
            )

            # Stages
            for stage in edata["stages"]:
                db.execute(
                    "INSERT INTO exam_stages (exam_id, stage_order, stage_name, description, mode, marks) VALUES (?, ?, ?, ?, ?, ?)",
                    (exam_id, stage[0], stage[1], stage[2], stage[3], stage[4])
                )

            # Dates
            for dt in edata["dates"]:
                db.execute(
                    "INSERT INTO exam_dates (exam_id, event_name, event_date, date_type, description) VALUES (?, ?, ?, ?, ?)",
                    (exam_id, dt[0], dt[1], dt[2], dt[3])
                )

            # Subjects & Topics
            for sub_name, sub_code, weightage, topics in edata["subjects"]:
                sub_id = db.execute(
                    "INSERT INTO exam_subjects (exam_id, name, code, weightage_marks) VALUES (?, ?, ?, ?)",
                    (exam_id, sub_name, sub_code, weightage)
                ).lastrowid

                for top_name, top_desc, top_hrs, top_diff in topics:
                    db.execute(
                        "INSERT INTO exam_topics (subject_id, name, description, estimated_hours, difficulty) VALUES (?, ?, ?, ?, ?)",
                        (sub_id, top_name, top_desc, top_hrs, top_diff)
                    )

            # Update history entry
            db.execute(
                """
                INSERT INTO exam_update_history (exam_id, change_type, previous_status, new_status, reason, created_at)
                VALUES (?, 'initial_import', NULL, 'Verified', 'Official illustrative curriculum and pattern verified.', datetime('now'))
                """,
                (exam_id,)
            )

            # Sources
            db.execute(
                "INSERT INTO exam_sources (exam_id, title, url, source_type) VALUES (?, ?, ?, 'Official Portal')",
                (exam_id, f"{edata['title']} Official Information Bulletin", edata["official_website"])
            )

        db.commit()

        # 3. Learning Resources
        gate_exam = db.execute("SELECT id FROM exams WHERE slug = 'gate-cs'").fetchone()
        ssc_exam = db.execute("SELECT id FROM exams WHERE slug = 'ssc-cgl'").fetchone()
        upsc_exam = db.execute("SELECT id FROM exams WHERE slug = 'upsc-cse'").fetchone()
        bank_exam = db.execute("SELECT id FROM exams WHERE slug = 'ibps-po'").fetchone()

        resources_data = [
            (gate_exam['id'], "GATE CS Operating Systems Complete Lecture Notes", "PDF Notes", None, "https://example.com/notes/gate-os.pdf", 0, 0, "Prof. Standard", 2025, "Verified"),
            (gate_exam['id'], "GATE Computer Science 2024 Solved Official Paper with Explanations", "PYQ", None, "https://example.com/pyq/gate-cs-2024.pdf", 0, 0, "GATE Organizing Committee", 2024, "Verified"),
            (gate_exam['id'], "DBMS Normalization & SQL Queries - Masterclass", "YouTube Video", None, "https://www.youtube.com/watch?v=sample_dbms_gate", 0, 0, "Tech EdChannel", 2025, "Verified"),
            (ssc_exam['id'], "SSC CGL Quantitative Aptitude 100 Short Tricks Guide", "PDF Notes", None, "https://example.com/notes/ssc-math-tricks.pdf", 0, 0, "Exams Academy", 2025, "Verified"),
            (ssc_exam['id'], "SSC CGL 2023 Tier-I Official Question Papers (All Shifts)", "PYQ", None, "https://example.com/pyq/ssc-cgl-2023.pdf", 0, 0, "Staff Selection Commission", 2023, "Verified"),
            (upsc_exam['id'], "Indian Polity by M. Laxmikanth Chapter-wise Summary Mindmaps", "Study Material", None, "https://example.com/notes/upsc-polity-mindmaps.pdf", 0, 0, "Civil Services Circle", 2025, "Verified"),
            (bank_exam['id'], "Banking Awareness & Monetary Policy Concept Notes 2026", "PDF Notes", None, "https://example.com/notes/banking-awareness.pdf", 0, 0, "Banking Prep Club", 2026, "Verified")
        ]

        db.executemany(
            """
            INSERT INTO resources (exam_id, title, resource_type, file_path, external_url, is_paid, price, author_source, year, verification_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            resources_data
        )
        db.commit()

        # 4. Mock Tests with Questions
        # GATE Mock Test
        gate_test_id = db.execute(
            """
            INSERT INTO mock_tests (exam_id, title, test_type, duration_minutes, total_questions, marks_per_question, negative_marking, passing_percentage, instructions, is_published, created_at)
            VALUES (?, 'GATE CS Mini Mock Test - OS & DBMS', 'Subject Wise', 30, 5, 2.0, 0.66, 50.0, 'Each correct answer awards 2 marks. Incorrect answer deducts 0.66 marks. Unattempted questions carry zero marks.', 1, datetime('now'))
            """,
            (gate_exam['id'],)
        ).lastrowid

        gate_questions = [
            {
                "text": "Which of the following CPU scheduling algorithms is guaranteed to avoid starvation of long processes?",
                "marks": 2.0, "neg": 0.66, "exp": "Round Robin guarantees that every process gets a CPU quantum slice, thereby avoiding indefinite starvation.",
                "options": [("A", "First-Come First-Served (FCFS)", 0), ("B", "Shortest Job First (Non-preemptive)", 0), ("C", "Round Robin (RR)", 1), ("D", "Priority Scheduling (Static)", 0)]
            },
            {
                "text": "In a relational database, which normal form strictly deals with transitive functional dependencies?",
                "marks": 2.0, "neg": 0.66, "exp": "Third Normal Form (3NF) requires relations to be in 2NF and have no transitive dependencies on candidate keys.",
                "options": [("A", "First Normal Form (1NF)", 0), ("B", "Second Normal Form (2NF)", 0), ("C", "Third Normal Form (3NF)", 1), ("D", "Boyce-Codd Normal Form (BCNF)", 0)]
            },
            {
                "text": "What is the primary condition required for a system to experience a Deadlock in Coffman's conditions?",
                "marks": 2.0, "neg": 0.66, "exp": "Mutual exclusion, Hold and wait, No preemption, and Circular wait must all hold simultaneously for deadlock to occur.",
                "options": [("A", "Mutual Exclusion, Hold & Wait, No Preemption, and Circular Wait", 1), ("B", "Preemption allowed at all times", 0), ("C", "Unbounded resource availability", 0), ("D", "Single thread per process execution", 0)]
            },
            {
                "text": "In SQL, which clause is specifically used to filter rows based on aggregate function values?",
                "marks": 2.0, "neg": 0.66, "exp": "HAVING clause filters groups resulting from aggregate functions, whereas WHERE filters individual rows prior to grouping.",
                "options": [("A", "WHERE", 0), ("B", "HAVING", 1), ("C", "GROUP BY", 0), ("D", "ORDER BY", 0)]
            },
            {
                "text": "Which memory management scheme suffers from internal fragmentation?",
                "marks": 2.0, "neg": 0.66, "exp": "Paging allocates memory in fixed-size blocks (pages/frames), so the last page may have unused space inside the allocated frame (internal fragmentation).",
                "options": [("A", "Pure Segmentation", 0), ("B", "Paging", 1), ("C", "Dynamic Partitioning", 0), ("D", "Overlays", 0)]
            }
        ]

        for q in gate_questions:
            qid = db.execute(
                "INSERT INTO questions (test_id, question_text, explanation, marks, negative_marks, difficulty) VALUES (?, ?, ?, ?, ?, 'Medium')",
                (gate_test_id, q["text"], q["exp"], q["marks"], q["neg"])
            ).lastrowid
            for opt_letter, opt_text, is_corr in q["options"]:
                db.execute(
                    "INSERT INTO question_options (question_id, option_letter, option_text, is_correct) VALUES (?, ?, ?, ?)",
                    (qid, opt_letter, opt_text, is_corr)
                )

        # SSC CGL Mock Test
        ssc_test_id = db.execute(
            """
            INSERT INTO mock_tests (exam_id, title, test_type, duration_minutes, total_questions, marks_per_question, negative_marking, passing_percentage, instructions, is_published, created_at)
            VALUES (?, 'SSC CGL General Awareness & Quantitative Speed Quiz', 'Subject Wise', 20, 5, 2.0, 0.50, 40.0, '2 marks per question. Negative marking of 0.50 marks for incorrect options.', 1, datetime('now'))
            """,
            (ssc_exam['id'],)
        ).lastrowid

        ssc_questions = [
            {
                "text": "If a shopkeeper marks an item at 25% above cost price and allows a discount of 10%, what is his net profit percentage?",
                "marks": 2.0, "neg": 0.50, "exp": "Let CP = 100. MP = 125. SP = 125 * 0.90 = 112.5. Profit = 12.5%.",
                "options": [("A", "15%", 0), ("B", "12.5%", 1), ("C", "10%", 0), ("D", "14%", 0)]
            },
            {
                "text": "Which article of the Indian Constitution empowers the President to declare a Financial Emergency?",
                "marks": 2.0, "neg": 0.50, "exp": "Article 360 of the Indian Constitution provides provisions for Financial Emergency.",
                "options": [("A", "Article 352", 0), ("B", "Article 356", 0), ("C", "Article 360", 1), ("D", "Article 370", 0)]
            },
            {
                "text": "A train 180 meters long is running at 72 km/h. How many seconds will it take to pass a stationary pole?",
                "marks": 2.0, "neg": 0.50, "exp": "Speed = 72 * (5/18) = 20 m/s. Time = Distance / Speed = 180 / 20 = 9 seconds.",
                "options": [("A", "8 seconds", 0), ("B", "9 seconds", 1), ("C", "10 seconds", 0), ("D", "12 seconds", 0)]
            },
            {
                "text": "Who among the following was the founder of the Maurya Empire in ancient India?",
                "marks": 2.0, "neg": 0.50, "exp": "Chandragupta Maurya founded the Maurya Empire in 322 BCE with the mentorship of Chanakya (Kautilya).",
                "options": [("A", "Ashoka", 0), ("B", "Bindusara", 0), ("C", "Chandragupta Maurya", 1), ("D", "Samudragupta", 0)]
            },
            {
                "text": "Select the synonym of the word: METICULOUS",
                "marks": 2.0, "neg": 0.50, "exp": "Meticulous means showing great attention to detail; very careful and precise. Diligent / Precise.",
                "options": [("A", "Careless", 0), ("B", "Careful and Precise", 1), ("C", "Hasty", 0), ("D", "Aggressive", 0)]
            }
        ]

        for q in ssc_questions:
            qid = db.execute(
                "INSERT INTO questions (test_id, question_text, explanation, marks, negative_marks, difficulty) VALUES (?, ?, ?, ?, ?, 'Medium')",
                (ssc_test_id, q["text"], q["exp"], q["marks"], q["neg"])
            ).lastrowid
            for opt_letter, opt_text, is_corr in q["options"]:
                db.execute(
                    "INSERT INTO question_options (question_id, option_letter, option_text, is_correct) VALUES (?, ?, ?, ?)",
                    (qid, opt_letter, opt_text, is_corr)
                )

        # 5. Broadcast Announcement
        db.execute(
            """
            INSERT INTO notifications (user_id, title, message, notification_type, action_url, is_read, created_at)
            VALUES (NULL, 'Welcome to Exam Compass Platform',
                    'Discover exams matching your qualifications, compare syllabuses across competitive tests, and generate your week-wise study roadmap.',
                    'system', '/discovery', 0, datetime('now'))
            """
        )

        db.commit()
        print("✅ Exam Compass database successfully seeded with realistic sample examination datasets!")

if __name__ == '__main__':
    seed_database()

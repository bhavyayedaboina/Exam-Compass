import json
from app.db import query_db
from app.services.eligibility_engine import check_student_eligibility, QUALIFICATION_HIERARCHY

def calculate_compatibility_score(user_id: int, exam: dict, profile: dict) -> dict:
    """
    Computes a transparent percentage-based compatibility score based on 4 criteria:
    - Qualification match: 30%
    - Stream match: 25%
    - Career interest match: 25%
    - Category preference match: 20%
    Total = 100%
    """
    score = 0
    breakdown = {
        'qualification_points': 0,
        'stream_points': 0,
        'interest_points': 0,
        'category_points': 0,
        'details': []
    }

    if not profile:
        return {
            'percentage': 0,
            'breakdown': breakdown,
            'disclaimer': 'Complete your profile to generate an accurate compatibility score.'
        }

    # 1. Qualification (30 pts)
    criteria = query_db("SELECT min_qualification, eligible_streams FROM eligibility_criteria WHERE exam_id = ?", (exam['id'],), one=True)
    req_qual = criteria.get('min_qualification') if criteria else None
    student_qual = profile.get('qualification')

    if req_qual and student_qual:
        req_rank = QUALIFICATION_HIERARCHY.get(req_qual, 0)
        stud_rank = QUALIFICATION_HIERARCHY.get(student_qual, 0)
        if stud_rank >= req_rank:
            score += 30
            breakdown['qualification_points'] = 30
            breakdown['details'].append(f"Educational qualification ({student_qual}) aligns with exam requirements.")
        else:
            breakdown['details'].append(f"Qualification ({student_qual}) is below required minimum ({req_qual}).")
    elif not req_qual:
        # Open to all
        score += 30
        breakdown['qualification_points'] = 30
        breakdown['details'].append("Open educational qualification.")
    else:
        breakdown['details'].append("Add your qualification to evaluate academic alignment.")

    # 2. Stream Match (25 pts)
    req_streams = criteria.get('eligible_streams') if criteria else ''
    student_stream = (profile.get('degree_stream') or '').strip().lower()

    if req_streams:
        rs_lower = req_streams.lower()
        if 'any' in rs_lower or 'all' in rs_lower:
            score += 25
            breakdown['stream_points'] = 25
            breakdown['details'].append("All academic disciplines and degrees are eligible.")
        elif student_stream:
            allowed_list = [s.strip().lower() for s in req_streams.replace('/', ',').split(',') if s.strip()]
            if any(al in student_stream or student_stream in al for al in allowed_list):
                score += 25
                breakdown['stream_points'] = 25
                breakdown['details'].append(f"Your discipline ({profile.get('degree_stream')}) directly matches eligible streams.")
            else:
                breakdown['details'].append(f"Your stream does not directly match required streams ({req_streams}).")
        else:
            breakdown['details'].append("Add your academic stream to improve compatibility calculation.")
    else:
        score += 20
        breakdown['stream_points'] = 20

    # 3. Career Interest Match (25 pts)
    student_interests = (profile.get('career_interests') or '').lower()
    exam_desc = (exam.get('description', '') + ' ' + (exam.get('benefits_career', '') or '')).lower()
    exam_title = exam.get('title', '').lower()

    if student_interests:
        interest_tokens = [tok.strip() for tok in student_interests.replace(',', ' ').split() if len(tok.strip()) > 3]
        matches = [tok for tok in interest_tokens if tok in exam_desc or tok in exam_title]
        if matches:
            pts = min(25, 15 + len(matches) * 5)
            score += pts
            breakdown['interest_points'] = pts
            breakdown['details'].append(f"Matched career interests: {', '.join(matches[:3])}.")
        else:
            breakdown['details'].append("No direct keyword matches with your specified career interests.")
    else:
        breakdown['details'].append("Add career interests in your profile to gauge vocational alignment.")

    # 4. Preferred Category Match (20 pts)
    pref_cats = []
    if profile.get('preferred_categories'):
        try:
            pref_cats = json.loads(profile['preferred_categories'])
        except Exception:
            pref_cats = [profile['preferred_categories']]

    exam_cat_name = exam.get('category_name', '')
    if pref_cats and exam_cat_name:
        if any(c.lower() in exam_cat_name.lower() or exam_cat_name.lower() in c.lower() for c in pref_cats):
            score += 20
            breakdown['category_points'] = 20
            breakdown['details'].append(f"Matches your preferred examination category ({exam_cat_name}).")
        else:
            breakdown['details'].append(f"Category ({exam_cat_name}) is outside your primary saved preferences.")
    elif not pref_cats:
        breakdown['details'].append("Select preferred categories in your profile to refine recommendations.")

    return {
        'percentage': min(100, max(0, score)),
        'breakdown': breakdown,
        'disclaimer': 'The Compatibility Score represents suitability based on your profile information and preferences. It does NOT represent the probability of passing or selection.'
    }

def get_personalized_recommendations(user_id: int, limit: int = 10) -> list:
    """Returns ranked examinations for a student based on compatibility score and eligibility."""
    profile = query_db(
        """
        SELECT p.*, u.full_name
        FROM users u
        LEFT JOIN student_profiles p ON u.id = p.user_id
        WHERE u.id = ?
        """,
        (user_id,),
        one=True
    )

    all_exams = query_db(
        """
        SELECT e.*, c.name as category_name
        FROM exams e
        JOIN exam_categories c ON e.category_id = c.id
        WHERE e.verification_status != 'Rejected'
        ORDER BY e.created_at DESC
        """
    )

    recommendations = []
    for exam in all_exams:
        compat = calculate_compatibility_score(user_id, exam, profile)
        eligibility = check_student_eligibility(user_id, exam['id'])

        # Fetch upcoming application deadline if any
        dates = query_db(
            """
            SELECT event_name, event_date, date_type
            FROM exam_dates
            WHERE exam_id = ? AND event_date >= date('now')
            ORDER BY event_date ASC LIMIT 1
            """,
            (exam['id'],),
            one=True
        )

        recommendations.append({
            'exam': exam,
            'compatibility': compat,
            'eligibility': eligibility,
            'upcoming_date': dates
        })

    # Sort by compatibility score percentage descending
    recommendations.sort(key=lambda x: x['compatibility']['percentage'], reverse=True)
    return recommendations[:limit]

def get_eligible_exams_for_student(user_id: int) -> list:
    """Returns only examinations where eligibility is confirmed or pending verification."""
    recommendations = get_personalized_recommendations(user_id, limit=50)
    eligible = [r for r in recommendations if r['eligibility']['status'] == 'Eligible']
    more_info = [r for r in recommendations if r['eligibility']['status'] == 'More Information Required']
    return {'eligible': eligible, 'more_info_needed': more_info}

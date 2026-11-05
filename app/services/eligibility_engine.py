import json
from datetime import datetime, date
from app.db import query_db

QUALIFICATION_HIERARCHY = {
    '10th': 1,
    '12th': 2,
    'Diploma': 3,
    'Bachelor': 4,
    'Master': 5,
    'PhD': 6
}

def calculate_age(dob):
    """Calculate age from date of birth string (YYYY-MM-DD) or date object."""
    if not dob:
        return None
    if isinstance(dob, str):
        try:
            dob = datetime.strptime(dob, '%Y-%m-%d').date()
        except ValueError:
            return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

def check_student_eligibility(user_id: int, exam_id: int) -> dict:
    """
    Evaluates student eligibility against the exam criteria adhering to strict business rules:
    Outcomes:
      - 'Eligible'
      - 'Not Eligible'
      - 'More Information Required'
    """
    result = {
        'status': 'More Information Required',
        'criteria_checked': [],
        'criteria_satisfied': [],
        'criteria_failed': [],
        'missing_info': [],
        'pending_or_outdated': [],
        'summary': '',
        'is_provisional': False
    }

    # 1. Fetch exam and eligibility criteria
    exam = query_db("SELECT id, title, verification_status FROM exams WHERE id = ?", (exam_id,), one=True)
    if not exam:
        result['summary'] = "Examination not found."
        return result

    criteria = query_db("SELECT * FROM eligibility_criteria WHERE exam_id = ?", (exam_id,), one=True)
    if not criteria:
        result['pending_or_outdated'].append("Official eligibility criteria have not yet been recorded for this examination.")
        result['summary'] = "More Information Required: Official eligibility criteria are not available in the system."
        return result

    # Check criteria verification status
    crit_status = criteria.get('verification_status', 'Pending')
    if crit_status in ('Pending', 'Rejected', 'Outdated'):
        result['pending_or_outdated'].append(
            f"Examination eligibility criteria status is currently '{crit_status}' (Last updated/verified status)."
        )
        result['is_provisional'] = True

    # 2. Fetch student profile
    profile = query_db(
        """
        SELECT u.full_name, p.qualification, p.degree_stream, p.dob, p.category, p.education_level
        FROM users u
        LEFT JOIN student_profiles p ON u.id = p.user_id
        WHERE u.id = ?
        """,
        (user_id,),
        one=True
    )
    if not profile:
        result['missing_info'].append("Student profile not found. Please complete your profile.")
        result['summary'] = "More Information Required: Profile information is missing."
        return result

    # 3. Check Age Criteria
    min_age = criteria.get('min_age')
    max_age = criteria.get('max_age')
    student_dob = profile.get('dob')
    student_age = calculate_age(student_dob) if student_dob else None
    student_category = profile.get('category', 'General')

    if min_age is not None or max_age is not None:
        result['criteria_checked'].append("Age Limit")
        if student_age is None:
            result['missing_info'].append("Date of Birth is missing from your profile.")
        else:
            # Check relaxation
            effective_max_age = max_age
            if max_age is not None and criteria.get('category_relaxations_json'):
                try:
                    relax_map = json.loads(criteria['category_relaxations_json'])
                    relaxation_years = relax_map.get(student_category, 0)
                    if relaxation_years:
                        effective_max_age += relaxation_years
                except Exception:
                    pass

            age_satisfied = True
            if min_age is not None and student_age < min_age:
                age_satisfied = False
                result['criteria_failed'].append(
                    f"Minimum age requirement is {min_age} years. Your current age is {student_age} years."
                )
            if effective_max_age is not None and student_age > effective_max_age:
                age_satisfied = False
                relax_note = f" (including {relaxation_years} years {student_category} relaxation)" if 'relaxation_years' in locals() and relaxation_years else ""
                result['criteria_failed'].append(
                    f"Maximum age limit is {effective_max_age} years{relax_note}. Your current age is {student_age} years."
                )

            if age_satisfied:
                result['criteria_satisfied'].append(f"Age criteria met ({student_age} years).")

    # 4. Check Qualification Hierarchy
    req_qual = criteria.get('min_qualification')
    student_qual = profile.get('qualification')

    if req_qual:
        result['criteria_checked'].append("Minimum Educational Qualification")
        if not student_qual:
            result['missing_info'].append("Educational Qualification is missing from your profile.")
        else:
            req_rank = QUALIFICATION_HIERARCHY.get(req_qual, 0)
            student_rank = QUALIFICATION_HIERARCHY.get(student_qual, 0)

            if student_rank >= req_rank and req_rank > 0:
                result['criteria_satisfied'].append(
                    f"Minimum qualification '{req_qual}' satisfied by your qualification '{student_qual}'."
                )
            else:
                result['criteria_failed'].append(
                    f"Required qualification is at least '{req_qual}', but your profile indicates '{student_qual}'."
                )

    # 5. Check Eligible Streams
    req_streams = criteria.get('eligible_streams')
    student_stream = profile.get('degree_stream')

    if req_streams and req_streams.strip():
        result['criteria_checked'].append("Degree / Academic Stream")
        streams_lower = req_streams.lower()
        if 'any' in streams_lower or 'all' in streams_lower:
            result['criteria_satisfied'].append("Any academic discipline/stream is eligible.")
        else:
            if not student_stream:
                result['missing_info'].append("Academic stream / degree is missing from your profile.")
            else:
                # Check keyword match
                student_stream_lower = student_stream.lower()
                allowed_list = [s.strip().lower() for s in req_streams.replace('/', ',').split(',') if s.strip()]
                matched = any(al in student_stream_lower or student_stream_lower in al for al in allowed_list)
                if matched:
                    result['criteria_satisfied'].append(
                        f"Your academic stream '{student_stream}' matches eligible streams ({req_streams})."
                    )
                else:
                    result['criteria_failed'].append(
                        f"Eligible streams are: {req_streams}. Your profile indicates '{student_stream}'."
                    )

    # 6. Strict Evaluation Rule
    # If ANY criteria status is Pending/Rejected/Outdated OR any required student info is Missing:
    if result['pending_or_outdated'] or result['missing_info']:
        result['status'] = 'More Information Required'
        reasons = []
        if result['pending_or_outdated']:
            reasons.append("exam eligibility details are unverified or outdated")
        if result['missing_info']:
            reasons.append("essential profile information is incomplete")
        result['summary'] = f"More Information Required: {', and '.join(reasons)}."
    elif len(result['criteria_failed']) > 0:
        result['status'] = 'Not Eligible'
        result['summary'] = f"Not Eligible: {len(result['criteria_failed'])} required criteria not satisfied."
    else:
        result['status'] = 'Eligible'
        result['summary'] = f"Eligible: All {len(result['criteria_satisfied'])} verified eligibility criteria satisfied."

    return result

import pytest
from app.db import execute_db, query_db
from app.services.comparison_engine import compare_examinations

def test_syllabus_overlap_calculation(app):
    with app.app_context():
        cat = query_db("SELECT id FROM exam_categories LIMIT 1", one=True)['id']

        # Exam A
        ea = execute_db("INSERT INTO exams (title, slug, conducting_body, category_id) VALUES ('Exam A', 'ea', 'Agency A', ?)", (cat,))
        sub_a1 = execute_db("INSERT INTO exam_subjects (exam_id, name) VALUES (?, 'Quantitative Aptitude')", (ea,))
        execute_db("INSERT INTO exam_topics (subject_id, name) VALUES (?, 'Percentages')", (sub_a1,))
        execute_db("INSERT INTO exam_topics (subject_id, name) VALUES (?, 'Profit and Loss')", (sub_a1,))
        sub_a2 = execute_db("INSERT INTO exam_subjects (exam_id, name) VALUES (?, 'Operating Systems')", (ea,))
        execute_db("INSERT INTO exam_topics (subject_id, name) VALUES (?, 'Deadlocks')", (sub_a2,))

        # Exam B
        eb = execute_db("INSERT INTO exams (title, slug, conducting_body, category_id) VALUES ('Exam B', 'eb', 'Agency B', ?)", (cat,))
        sub_b1 = execute_db("INSERT INTO exam_subjects (exam_id, name) VALUES (?, 'Quantitative Aptitude')", (eb,))
        execute_db("INSERT INTO exam_topics (subject_id, name) VALUES (?, 'Percentages')", (sub_b1,))
        execute_db("INSERT INTO exam_topics (subject_id, name) VALUES (?, 'Ratio and Proportion')", (sub_b1,))

        res = compare_examinations([ea, eb])
        assert res['success'] is True
        sa = res['syllabus_analysis']
        # Shared topics: 'Percentages' (1 out of 4 total unique topics = 25% overlap)
        assert sa['overlap_percentage'] == 25.0
        assert 'percentages' in [t.lower() for t in sa['common_topics']]
        assert any('Quantitative Aptitude' in s for s in sa['common_subjects'])
        # Exam-specific
        spec_a = sa['exam_specific'][ea]
        assert 'Deadlocks' in spec_a['specific_topics']

def test_comparison_api_endpoint(client, app):
    with app.app_context():
        e1 = query_db("SELECT id FROM exams LIMIT 1", one=True)['id']
        e2 = query_db("SELECT id FROM exams ORDER BY id DESC LIMIT 1", one=True)['id']

    res = client.post('/api/exams/compare', json={'exam_ids': [e1, e2]})
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    assert 'syllabus_analysis' in data

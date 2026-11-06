import json
from collections import defaultdict

from app.db import query_db, execute_db


def normalize_title(text: str) -> str:
    """Normalize text for syllabus concept matching."""
    if not text:
        return ""
    return " ".join(
        "".join(c.lower() if c.isalnum() else " " for c in text).split()
    )


# Curated syllabus vocabulary.
# A concept is matched only when one of its listed phrases occurs
# in a topic name or description.
CONCEPT_ALIASES = {
    "arithmetic": [
        "arithmetic", "percentages", "profit and loss",
        "ratio and proportion", "ratio proportion",
        "time and work", "time speed distance",
        "simple compound interest", "fractions", "decimals",
        "mixtures", "partnerships"
    ],
    "algebra": [
        "algebra", "quadratic equations", "algebraic identities",
        "elementary surds", "surds"
    ],
    "data_interpretation": [
        "data interpretation", "bar diagram", "bar chart",
        "pie chart", "histogram", "frequency polygon",
        "table graphs", "data interpretation caselets"
    ],
    "analogy": [
        "analogy", "analogies", "semantic analogy",
        "figure analogy"
    ],
    "logical_deduction": [
        "logical deduction", "syllogisms", "critical reasoning",
        "statement conclusion", "deductions"
    ],
    "grammar": [
        "grammar", "error spotting",
        "parts of speech", "sentence correction",
        "active passive voice"
    ],
    "reading_comprehension": [
        "reading comprehension", "passage analysis",
        "passage comprehension", "comprehension passages",
        "cloze test", "close test"
    ],
    "vocabulary": [
        "vocabulary", "synonyms antonyms",
        "one word substitution", "idioms and phrases"
    ],
    "geometry": [
        "geometry", "mensuration", "triangles",
        "circles", "prisms", "cylinders"
    ],
    "number_systems": [
        "number systems", "number system"
    ],
    "coding_decoding": [
        "coding decoding"
    ],
    "series": [
        "number series", "letter series", "semantic series"
    ],
    "current_affairs": [
        "current affairs", "current events"
    ],
    "polity": [
        "indian constitution", "indian polity",
        "polity governance"
    ],
    "history": [
        "indian history", "modern indian history",
        "history and culture", "heritage and culture"
    ],
    "general_science": [
        "general science", "physics chemistry biology"
    ],
    "logical_reasoning": [
        "logical reasoning", "analytical reasoning",
        "analytical ability", "reasoning ability"
    ],
    "spatial_aptitude": [
        "spatial aptitude", "spatial ability"
    ],
    "permutations_combinations": [
        "permutations", "combinations",
        "permutations combinations"
    ],
    "graph_theory": [
        "graph theory", "connectivity matching coloring trees"
    ],
    "sets_relations": [
        "sets relations functions", "equivalence relations",
        "partial orders", "lattices"
    ],
    "computer_networks": [
        "computer networks", "tcp ip protocol suite",
        "osi protocol suite"
    ],
    "operating_systems": [
        "operating systems", "processes and threads",
        "memory management", "deadlocks"
    ],
    "database_management": [
        "database management systems", "relational algebra",
        "sql and normalization"
    ],
}


CONCEPT_LABELS = {
    "arithmetic": "Arithmetic",
    "algebra": "Algebra",
    "data_interpretation": "Data Interpretation",
    "analogy": "Analogy",
    "logical_deduction": "Logical Deduction",
    "grammar": "Grammar",
    "reading_comprehension": "Reading Comprehension",
    "vocabulary": "Vocabulary",
    "geometry": "Geometry and Mensuration",
    "number_systems": "Number Systems",
    "coding_decoding": "Coding and Decoding",
    "series": "Series",
    "current_affairs": "Current Affairs",
    "polity": "Polity",
    "history": "History",
    "general_science": "General Science",
    "logical_reasoning": "Logical Reasoning",
    "spatial_aptitude": "Spatial Aptitude",
    "permutations_combinations": "Permutations and Combinations",
    "graph_theory": "Graph Theory",
    "sets_relations": "Sets and Relations",
    "computer_networks": "Computer Networks",
    "operating_systems": "Operating Systems",
    "database_management": "Database Management",
}


NORMALIZED_ALIASES = {
    concept: [normalize_title(alias) for alias in aliases]
    for concept, aliases in CONCEPT_ALIASES.items()
}


def extract_concepts(topic_name: str, description: str = "") -> set:
    """Return recognized concepts found in a topic and its description."""
    text = normalize_title(f"{topic_name or ''} {description or ''}")
    found = set()

    for concept, aliases in NORMALIZED_ALIASES.items():
        for alias in aliases:
            if alias and f" {alias} " in f" {text} ":
                if concept == "algebra" and alias == "algebra" and "relational algebra" in text:
                    continue
                found.add(concept)
                break

    # Preserve exact topic matching when no curated concept is recognized.
    if not found:
        exact_topic = normalize_title(topic_name)
        if exact_topic:
            found.add(f"topic:{exact_topic}")

    return found


def concept_label(concept: str) -> str:
    if concept.startswith("topic:"):
        return concept[6:].title()
    return CONCEPT_LABELS.get(concept, concept.replace("_", " ").title())


def compare_examinations(exam_ids: list, user_id: int = None) -> dict:
    """
    Compare 2 to 4 examinations using automatic syllabus concept matching.
    No admin approval or manual mapping is required.
    """

    # Remove duplicate IDs while preserving their order.
    exam_ids = list(dict.fromkeys(exam_ids or []))

    if len(exam_ids) < 2:
        return {
            "success": False,
            "message": "Select at least two examinations to compare."
        }

    if len(exam_ids) > 4:
        return {
            "success": False,
            "message": "You can compare a maximum of four examinations."
        }

    exams = []

    for eid in exam_ids:
        exam = query_db(
            """
            SELECT e.*, c.name AS category_name
            FROM exams e
            JOIN exam_categories c ON e.category_id = c.id
            WHERE e.id = ?
            """,
            (eid,),
            one=True
        )

        if not exam:
            continue

        exam["eligibility"] = query_db(
            "SELECT * FROM eligibility_criteria WHERE exam_id = ?",
            (eid,),
            one=True
        )

        exam["stages"] = query_db(
            "SELECT * FROM exam_stages WHERE exam_id = ? ORDER BY stage_order",
            (eid,)
        )

        exam["dates"] = query_db(
            "SELECT * FROM exam_dates WHERE exam_id = ? ORDER BY event_date",
            (eid,)
        )

        subjects = query_db(
            "SELECT * FROM exam_subjects WHERE exam_id = ?",
            (eid,)
        )

        for subject in subjects:
            subject["topics"] = query_db(
                "SELECT * FROM exam_topics WHERE subject_id = ?",
                (subject["id"],)
            )

        exam["subjects"] = subjects
        exams.append(exam)

    if len(exams) < 2:
        return {
            "success": False,
            "message": "Could not find valid records for the selected examinations."
        }

    valid_exam_ids = {exam["id"] for exam in exams}

    if user_id:
        try:
            execute_db(
                """
                INSERT INTO exam_comparisons
                    (user_id, exam_ids_json, created_at)
                VALUES (?, ?, datetime('now'))
                """,
                (user_id, json.dumps([e["id"] for e in exams]))
            )
        except Exception:
            pass

    # --------------------------------------------------
    # AUTOMATIC SYLLABUS CONCEPT ANALYSIS
    # --------------------------------------------------

    exam_concepts = {}
    concept_sources = defaultdict(lambda: defaultdict(list))
    exam_topic_records = {}

    for exam in exams:
        eid = exam["id"]
        exam_concepts[eid] = set()
        exam_topic_records[eid] = []

        for subject in exam["subjects"]:
            for topic in subject["topics"]:
                concepts = extract_concepts(
                    topic.get("name", ""),
                    topic.get("description", "")
                )

                exam_concepts[eid].update(concepts)

                record = {
                    "subject": subject["name"],
                    "topic": topic["name"],
                    "concepts": concepts
                }
                exam_topic_records[eid].append(record)

                for concept in concepts:
                    concept_sources[eid][concept].append({
                        "subject": subject["name"],
                        "topic": topic["name"]
                    })

    # Concepts must occur in every selected exam to be common.
    common_concepts = (
        set.intersection(*(exam_concepts[e["id"]] for e in exams))
        if exams else set()
    )

    all_unique_concepts = set.union(
        *(exam_concepts[e["id"]] for e in exams)
    ) if exams else set()

    total_unique_concepts = len(all_unique_concepts)

    overlap_percentage = 0.0
    if total_unique_concepts:
        overlap_percentage = round(
            len(common_concepts) / total_unique_concepts * 100, 1
        )

    # --------------------------------------------------
    # COMMON SUBJECT GROUPS
    # Group shared concepts by the subject in each exam.
    # --------------------------------------------------

    subject_groups = defaultdict(set)

    for concept in common_concepts:
        subject_names = []

        for exam in exams:
            sources = concept_sources[exam["id"]].get(concept, [])
            names = sorted({source["subject"] for source in sources})
            subject_names.append(", ".join(names) if names else "Not recorded")

        subject_groups[tuple(subject_names)].add(concept)

    common_subject_details = []

    for subject_names, concepts in sorted(subject_groups.items()):
        exam_subjects = []

        for index, exam in enumerate(exams):
            exam_subjects.append({
                "exam_id": exam["id"],
                "exam_title": exam["title"],
                "subject_names": subject_names[index]
            })

        common_subject_details.append({
            "exam_subjects": exam_subjects,
            "shared_concepts": sorted(
                [concept_label(c) for c in concepts]
            )
        })

    common_subjects = [
        " | ".join(
            f"{item['exam_title']}: {item['subject_names']}"
            for item in group["exam_subjects"]
        )
        for group in common_subject_details
    ]

    # --------------------------------------------------
    # COMMON TOPICS AND THEIR SOURCE SUBJECTS
    # --------------------------------------------------

    common_topic_details = []

    for concept in sorted(common_concepts):
        sources_by_exam = []

        for exam in exams:
            sources = concept_sources[exam["id"]].get(concept, [])

            sources_by_exam.append({
                "exam_id": exam["id"],
                "exam_title": exam["title"],
                "sources": sources
            })

        common_topic_details.append({
            "concept": concept_label(concept),
            "exam_sources": sources_by_exam
        })

    common_topics = [
        item["concept"] for item in common_topic_details
    ]

    # --------------------------------------------------
    # EXAM-SPECIFIC AND PARTIALLY SHARED TOPICS
    # --------------------------------------------------

    exam_specific = {}

    for exam in exams:
        eid = exam["id"]
        specific_topics = []
        partially_shared_topics = []
        specific_subjects = []

        for record in exam_topic_records[eid]:
            shared = record["concepts"] & common_concepts
            unique = record["concepts"] - common_concepts

            if shared and unique:
                partially_shared_topics.append({
                    "subject": record["subject"],
                    "topic": record["topic"],
                    "shared_concepts": sorted(
                        [concept_label(c) for c in shared]
                    ),
                    "additional_concepts": sorted(
                        [concept_label(c) for c in unique]
                    )
                })
            elif not shared:
                specific_topics.append(record["topic"])

        for subject in exam["subjects"]:
            subject_concepts = set()

            for topic in subject["topics"]:
                subject_concepts.update(
                    extract_concepts(
                        topic.get("name", ""),
                        topic.get("description", "")
                    )
                )

            if not (subject_concepts & common_concepts):
                specific_subjects.append(subject["name"])

        exam_specific[eid] = {
            "exam_title": exam["title"],
            "specific_subjects": specific_subjects,
            "specific_topics": sorted(set(specific_topics)),
            "partially_shared_topics": partially_shared_topics,
            "total_topics": len(exam_topic_records[eid]),
            "total_subjects": len(exam["subjects"])
        }

    calculation_notes = (
        f"{len(common_concepts)} common syllabus concepts were found "
        f"out of {total_unique_concepts} unique recognized concepts "
        f"across all {len(exams)} selected examinations. "
        f"Overlap percentage: {overlap_percentage}%. "
        f"A concept is counted as common only when it is found in every "
        f"selected examination. This is a concept-count estimate, "
        f"not a measure of exam marks or syllabus weight."
    )

    return {
        "success": True,
        "exams": exams,
        "syllabus_analysis": {
            "overlap_percentage": overlap_percentage,
            "calculation_notes": calculation_notes,
            "common_subjects": common_subjects,
            "common_subject_details": common_subject_details,
            "common_topics": common_topics,
            "common_topic_details": common_topic_details,
            "total_unique_topics": total_unique_concepts,
            "total_unique_concepts": total_unique_concepts,
            "exam_specific": exam_specific
        }
    }

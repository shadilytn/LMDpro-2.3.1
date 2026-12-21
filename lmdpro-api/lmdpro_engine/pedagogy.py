"""Academic pedagogy, Bloom's Taxonomy, tiered curriculum & agentic automation engine.

Design patterns inspired by leading open and enterprise learning platforms:
- Coursera: Specialization tracks, graded rubrics, peer/capstone milestones
- edX: Modular units, micro-credentials, mastery-gated progression
- Microsoft Learn: Role-based learning paths, XP/badges, hands-on labs
- Google Cloud Skills Boost: Skill badges, guided labs, competency verification
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Dict, List, Optional

from .providers import FreeAgenticAIRouter

BLOOM_VERBS: Dict[str, List[str]] = {
    "Remember": ["define", "list", "recall", "identify", "name", "state", "recognize"],
    "Understand": ["explain", "summarize", "describe", "classify", "interpret", "compare", "illustrate"],
    "Apply": ["apply", "implement", "execute", "demonstrate", "solve", "use", "build", "practice"],
    "Analyze": ["analyze", "differentiate", "examine", "investigate", "deconstruct", "diagnose", "map"],
    "Evaluate": ["evaluate", "assess", "critique", "justify", "validate", "audit", "benchmark"],
    "Create": ["design", "architect", "create", "develop", "synthesize", "compose", "formulate", "orchestrate"],
}

ACADEMIC_TIERS = [
    {"tier": 1, "label": "Level 1 — Core Foundation", "xp": 150, "badge": "Foundation Explorer"},
    {"tier": 2, "label": "Level 2 — Applied Practice", "xp": 250, "badge": "Applied Practitioner"},
    {"tier": 3, "label": "Level 3 — Domain Specialization", "xp": 400, "badge": "Track Specialist"},
    {"tier": 4, "label": "Level 4 — Senior & Advanced", "xp": 600, "badge": "Advanced Architect"},
    {"tier": 5, "label": "Level 5 — Executive Capstone", "xp": 850, "badge": "Executive Strategist"},
]

STOPWORDS = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
    "have", "has", "had", "not", "but", "you", "your", "can", "will", "into",
    "more", "than", "their", "about", "such", "which", "when", "what", "how",
    "each", "also", "been", "they", "them", "its", "all", "our", "may", "use",
    "using", "used", "over", "between", "through", "where", "while", "should",
}


def extract_key_concepts(text: str, limit: int = 10) -> List[str]:
    tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9\-]{3,}\b", text.lower())
    filtered = [t for t in tokens if t not in STOPWORDS and not t.isdigit()]
    return [word for word, _ in Counter(filtered).most_common(limit)]


def analyze_source_material(source_text: str) -> Dict[str, Any]:
    """Perform deterministic academic & Bloom's Taxonomy analysis on any source text."""
    words = re.findall(r"\b\w+\b", source_text)
    word_count = len(words)
    headings = re.findall(r"^#{1,3}\s+(.+)$", source_text, flags=re.MULTILINE)
    code_blocks = len(re.findall(r"```", source_text)) // 2
    tables = len(re.findall(r"^\|.+\|$", source_text, flags=re.MULTILINE))
    has_arabic = bool(re.search(r"[\u0600-\u06FF]", source_text))

    lower = source_text.lower()
    bloom_scores: Dict[str, int] = {}
    for level, verbs in BLOOM_VERBS.items():
        bloom_scores[level] = sum(len(re.findall(rf"\b{v}\b", lower)) for v in verbs)

    top_bloom = [
        lvl for lvl, score in sorted(bloom_scores.items(), key=lambda x: -x[1]) if score > 0
    ][:3] or ["Understand", "Apply"]

    reading_minutes = max(5, math.ceil(word_count / 180))
    if word_count >= 2500 or code_blocks >= 2:
        tier = 4
        complexity = "Advanced / Senior"
    elif word_count >= 1200:
        tier = 3
        complexity = "Intermediate / Specialization"
    elif word_count >= 400:
        tier = 2
        complexity = "Applied Foundation"
    else:
        tier = 1
        complexity = "Introductory Foundation"

    return {
        "status": "success",
        "metrics": {
            "word_count": word_count,
            "heading_count": len(headings),
            "code_blocks": code_blocks,
            "table_rows": tables,
            "estimated_reading_minutes": reading_minutes,
            "estimated_study_hours": round(reading_minutes / 60.0, 2),
            "has_arabic_rtl": has_arabic,
            "conceptual_complexity": complexity,
            "recommended_tier": tier,
        },
        "bloom_alignment": {
            "verb_counts": bloom_scores,
            "primary_levels": top_bloom,
        },
        "key_concepts": extract_key_concepts(source_text, limit=12),
        "detected_sections": headings[:15],
    }


def generate_tiered_curriculum(
    topic_or_source: str,
    academic_level: str = "all-tiers",
    major: str = "General",
    router: Optional[FreeAgenticAIRouter] = None,
) -> Dict[str, Any]:
    """Generate a Coursera/edX/MS Learn-inspired multi-tier curriculum (AI-enhanced with deterministic fallback)."""
    router = router or FreeAgenticAIRouter()
    analysis = analyze_source_material(topic_or_source)
    concepts = analysis["key_concepts"][:6] or ["foundations", "architecture", "execution", "governance"]

    ai_prompt = (
        "Design a rigorous, tiered academic eLearning curriculum (Levels 1-5) inspired by Coursera, edX, "
        "Microsoft Learn, and Google Cloud Skills Boost.\n"
        f"Topic / Source excerpt:\n{topic_or_source[:3500]}\n\n"
        f"Academic level focus: {academic_level}\nMajor: {major}\n"
        "Return strict JSON with keys: title, subtitle, academic_level, major, total_xp, "
        "prerequisites (string[]), learning_outcomes (string[]), "
        "modules (array of {tier, level_label, unit, title, duration_hours, bloom_focus, "
        "objectives (string[]), lab_activity, assessment_type, badge}), capstone_project."
    )
    ai_data = router.generate_json(
        prompt=ai_prompt,
        system="You are an academic curriculum architect. Return ONLY valid JSON.",
    )
    if ai_data and isinstance(ai_data.get("modules"), list) and ai_data["modules"]:
        ai_data.setdefault("status", "success")
        ai_data["generation_mode"] = "agentic_ai"
        ai_data["source_analysis"] = analysis["metrics"]
        return ai_data

    # Deterministic academic fallback
    title_seed = analysis["detected_sections"][0] if analysis["detected_sections"] else topic_or_source[:70].strip()
    modules = []
    for idx, t in enumerate(ACADEMIC_TIERS, 1):
        concept = concepts[(idx - 1) % len(concepts)].replace("-", " ").title()
        bloom = list(BLOOM_VERBS.keys())[min(idx, 5)]
        modules.append(
            {
                "tier": t["tier"],
                "level_label": t["label"],
                "unit": idx,
                "title": f"{t['label'].split('—')[1].strip()}: {concept} in {major}",
                "duration_hours": 1.5 if idx <= 2 else (2.5 if idx <= 4 else 4.0),
                "bloom_focus": bloom,
                "xp_reward": t["xp"],
                "badge": t["badge"],
                "objectives": [
                    f"{BLOOM_VERBS[bloom][0].title()} core principles of {concept}",
                    f"{BLOOM_VERBS['Apply'][0].title()} {concept} within realistic {major} workflows",
                ],
                "lab_activity": f"Hands-on guided lab applying {concept} to a structured case scenario.",
                "assessment_type": (
                    "Knowledge Check MCQ (80% mastery)" if idx <= 2 else "Scenario Rubric + Capstone Deliverable"
                ),
            }
        )

    return {
        "status": "success",
        "generation_mode": "deterministic_fallback",
        "title": f"{title_seed} — Tiered Learning Track",
        "subtitle": f"Levels 1–5 Academic Pathway in {major}",
        "academic_level": academic_level,
        "major": major,
        "total_xp": sum(t["xp"] for t in ACADEMIC_TIERS),
        "prerequisites": ["Curiosity and basic workplace/digital literacy for Level 1"],
        "learning_outcomes": [
            f"Build foundational fluency across {', '.join(c.title() for c in concepts[:3])}",
            f"Design, evaluate, and govern applied {major} solutions across Tiers 3–5",
            "Complete an executive capstone portfolio artifact mapped to rubric criteria",
        ],
        "modules": modules,
        "capstone_project": {
            "title": f"Executive Capstone: End-to-End {major} Strategy & Implementation",
            "deliverables": [
                "Architecture / Strategy Brief",
                "Measured KPI & Risk Evaluation Matrix",
                "Peer-reviewable Implementation Roadmap",
            ],
            "passing_threshold_percent": 80,
        },
        "source_analysis": analysis["metrics"],
    }


def generate_assessment(
    source_text: str,
    num_questions: int = 5,
    bloom_levels: Optional[List[str]] = None,
    router: Optional[FreeAgenticAIRouter] = None,
) -> Dict[str, Any]:
    """Generate Bloom's-Taxonomy mapped formative quiz & grading rubric."""
    router = router or FreeAgenticAIRouter()
    levels = bloom_levels or ["Understand", "Apply", "Analyze", "Evaluate"]
    concepts = extract_key_concepts(source_text, limit=max(num_questions, 6)) or ["Core Concept"]

    ai_prompt = (
        f"Create {num_questions} academic assessment questions mapped to Bloom's levels {levels} "
        f"strictly grounded in the material below:\n\n{source_text[:3500]}\n\n"
        "Return strict JSON: {title, mastery_threshold_percent, questions: [{id, bloom_level, "
        "objective, prompt, options (4 strings), correct_index (0-3), explanation}], "
        "rubric: [{criterion, emerging, proficient, exemplary}]}."
    )
    ai_data = router.generate_json(
        prompt=ai_prompt,
        system="You are an expert psychometrician and academic instructional designer. Return ONLY valid JSON.",
    )
    if ai_data and isinstance(ai_data.get("questions"), list) and ai_data["questions"]:
        ai_data.setdefault("status", "success")
        ai_data["generation_mode"] = "agentic_ai"
        return ai_data

    questions = []
    for i in range(num_questions):
        lvl = levels[i % len(levels)]
        concept = concepts[i % len(concepts)].replace("-", " ").title()
        questions.append(
            {
                "id": f"q{i + 1}",
                "bloom_level": lvl,
                "objective": f"{lvl} the role of {concept} in the module context.",
                "prompt": f"Which statement best demonstrates how to {lvl.lower()} '{concept}' in practice?",
                "options": [
                    f"Treating {concept} as an isolated checklist item without measuring outcomes",
                    f"Applying {concept} systematically with clear criteria, evidence, and feedback loops",
                    f"Deferring {concept} entirely until post-deployment audits",
                    f"Ignoring stakeholder requirements when configuring {concept}",
                ],
                "correct_index": 1,
                "explanation": f"Option B reflects rigorous, evidence-based application aligned with Bloom's '{lvl}' level.",
            }
        )

    return {
        "status": "success",
        "generation_mode": "deterministic_fallback",
        "title": "Formative Mastery Check",
        "mastery_threshold_percent": 80,
        "questions": questions,
        "rubric": [
            {
                "criterion": "Conceptual Accuracy",
                "emerging": "Recalls terms with minor gaps",
                "proficient": "Explains concepts accurately with examples",
                "exemplary": "Synthesizes concepts across domains with nuance",
            },
            {
                "criterion": "Applied Execution",
                "emerging": "Partial steps attempted",
                "proficient": "Executes standard workflow reliably",
                "exemplary": "Adapts workflow with measurable risk/KPI controls",
            },
        ],
    }


def generate_explainer_diagram(
    topic: str,
    diagram_type: str = "learning_path",
    steps: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Generate clean Mermaid.js diagram wrappers for programmatic SVG rendering."""
    safe_topic = re.sub(r'["\[\]()]', "", topic).strip()[:60] or "LMDpro Learning Track"
    if diagram_type == "sequence":
        mermaid = f"""sequenceDiagram
    actor Learner
    participant LMS as LMDpro LMS
    participant Agent as Free Agentic AI
    participant MCP as LMDpro MCP
    Learner->>LMS: Open "{safe_topic}"
    LMS->>MCP: analyze_source_material()
    MCP->>Agent: Generate tiered plan & quiz
    Agent-->>MCP: Validated curriculum + rubric
    MCP-->>LMS: Publish modules & badges
    LMS-->>Learner: Interactive path + feedback"""
    elif diagram_type == "concept_map":
        nodes = steps or ["Foundations", "Core Methods", "Tool Integration", "Evaluation", "Governance"]
        lines = [f'    ROOT["{safe_topic}"]']
        for i, n in enumerate(nodes[:6], 1):
            label = re.sub(r'["\[\]]', "", n)[:40]
            lines.append(f'    ROOT --> N{i}["{label}"]')
        mermaid = "flowchart LR\n" + "\n".join(lines)
    else:
        nodes = steps or [
            "Level 1: Core Foundations",
            "Level 2: Applied Practice",
            "Level 3: Major Specialization",
            "Level 4: Senior Architecture",
            "Level 5: Executive Capstone",
        ]
        lines = [f'    START(["{safe_topic}"])']
        prev = "START"
        for i, n in enumerate(nodes, 1):
            label = re.sub(r'["\[\]]', "", n)[:45]
            nid = f"L{i}"
            lines.append(f'    {prev} --> {nid}["{label}"]')
            prev = nid
        lines.append(f'    {prev} --> BADGE(["Verified Skill Badge"])')
        mermaid = "flowchart TD\n" + "\n".join(lines)

    return {
        "status": "success",
        "diagram_type": diagram_type,
        "topic": safe_topic,
        "mermaid": mermaid,
    }


def generate_skill_path(role_goal: str, current_level: int = 1) -> Dict[str, Any]:
    """Generate a Microsoft Learn / Google Skills Boost-style role-based skill path with XP & badges."""
    role = role_goal.strip() or "AI Solutions Architect"
    stages = []
    for t in ACADEMIC_TIERS:
        if t["tier"] < max(1, min(5, current_level)):
            continue
        stages.append(
            {
                "tier": t["tier"],
                "title": f"{t['label']} for {role}",
                "xp": t["xp"],
                "credential": f"LMDpro {t['badge']} — {role}",
                "estimated_hours": 4 * t["tier"],
                "components": ["Core Modules", "Guided Practice Lab", "Mastery Check (80%+)"],
            }
        )
    return {
        "status": "success",
        "role_goal": role,
        "starting_tier": current_level,
        "total_xp": sum(s["xp"] for s in stages),
        "total_estimated_hours": sum(s["estimated_hours"] for s in stages),
        "stages": stages,
        "aligned_frameworks": ["Coursera Specializations", "edX MicroMasters", "Microsoft Learn Paths", "Google Skills Badges"],
    }


def run_agentic_automation(
    source_text: str,
    major: str = "AI & Data Science",
    goal: str = "Build a complete tiered course package",
    router: Optional[FreeAgenticAIRouter] = None,
) -> Dict[str, Any]:
    """Autonomous multi-step eLearning automation pipeline:
    Analyze -> Plan -> Build Curriculum -> Generate Assessment -> Generate Diagram -> QA Audit.
    """
    router = router or FreeAgenticAIRouter()
    analysis = analyze_source_material(source_text)
    curriculum = generate_tiered_curriculum(source_text, major=major, router=router)
    assessment = generate_assessment(source_text, num_questions=5, router=router)
    diagram = generate_explainer_diagram(curriculum["title"], diagram_type="learning_path")
    skill_path = generate_skill_path(f"{major} Specialist", current_level=1)

    qa_checks = {
        "has_tiered_modules": len(curriculum.get("modules", [])) >= 3,
        "has_bloom_aligned_assessment": len(assessment.get("questions", [])) >= 3,
        "has_visual_diagram": "flowchart" in diagram.get("mermaid", ""),
        "has_measurable_outcomes": len(curriculum.get("learning_outcomes", [])) >= 2,
        "source_word_count_sufficient": analysis["metrics"]["word_count"] >= 20,
    }
    qa_score = round(100 * sum(1 for v in qa_checks.values() if v) / len(qa_checks))

    return {
        "status": "success",
        "goal": goal,
        "major": major,
        "qa_audit": {"score_percent": qa_score, "checks": qa_checks},
        "trace": [
            {"step": 1, "action": "analyze_source_material", "status": "done"},
            {"step": 2, "action": "generate_tiered_curriculum", "status": "done", "mode": curriculum.get("generation_mode")},
            {"step": 3, "action": "generate_assessment", "status": "done", "mode": assessment.get("generation_mode")},
            {"step": 4, "action": "generate_explainer_diagram", "status": "done"},
            {"step": 5, "action": "generate_skill_path", "status": "done"},
            {"step": 6, "action": "qa_bloom_audit", "status": "done", "score": qa_score},
        ],
        "artifacts": {
            "analysis": analysis,
            "curriculum": curriculum,
            "assessment": assessment,
            "diagram": diagram,
            "skill_path": skill_path,
        },
    }

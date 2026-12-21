"""NotebookLM-Style Grounded Study & Audio Overview Studio Engine for LMDpro.

Generates source-grounded, citation-linked learning artifacts:
- Two-host conversational Deep Dive Audio script (Nashmi & Petra)
- Briefing Doc, Study Guide, FAQ, Glossary & Key Timeline
- Citation-backed Q&A retrieval over chunked sources
- Persistent Notebook storage inside the open-source SQLite/PostgreSQL database
- Optional external NotebookLM export URL / free-tier AI synthesis via FreeAgenticAIRouter
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .database import OpenSourceDatabase
from .pedagogy import analyze_source_material, extract_key_concepts
from .providers import FreeAgenticAIRouter


def _ensure_notebook_table(db: OpenSourceDatabase) -> None:
    if db.backend == "postgresql":
        with db._connect_pg() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS notebooks (
                        id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        sources_json TEXT NOT NULL,
                        studio_json TEXT NOT NULL,
                        created_at TEXT
                    );
                    """
                )
            conn.commit()
        return

    with db._connect_sqlite() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS notebooks (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                sources_json TEXT NOT NULL,
                studio_json TEXT NOT NULL,
                created_at TEXT
            );
            """
        )
        conn.commit()


def chunk_sources(sources: List[Dict[str, str]], chunk_size: int = 420) -> List[Dict[str, Any]]:
    """Split source documents into citable chunks for grounded synthesis."""
    chunks: List[Dict[str, Any]] = []
    cid = 1
    for src in sources:
        label = src.get("title", f"Source {cid}")
        text = re.sub(r"\s+", " ", src.get("content", "")).strip()
        if not text:
            continue
        for start in range(0, len(text), chunk_size):
            piece = text[start : start + chunk_size].strip()
            if len(piece) < 25:
                continue
            chunks.append({"citation_id": f"S{cid}", "source_title": label, "excerpt": piece})
            cid += 1
    return chunks


def generate_notebooklm_studio(
    title: str,
    sources: List[Dict[str, str]],
    persist: bool = True,
    db: Optional[OpenSourceDatabase] = None,
    router: Optional[FreeAgenticAIRouter] = None,
) -> Dict[str, Any]:
    """Build a complete NotebookLM-style Studio pack from one or more source documents."""
    router = router or FreeAgenticAIRouter()
    combined = "\n\n".join(f"## {s.get('title', 'Source')}\n{s.get('content', '')}" for s in sources)
    chunks = chunk_sources(sources)
    analysis = analyze_source_material(combined)
    concepts = extract_key_concepts(combined, limit=8) or ["foundations", "framework", "execution"]
    sections = analysis["detected_sections"][:5] or [f"Core Pillar {i}" for i in range(1, 4)]

    # Attempt AI-enhanced two-host script & FAQ using free router
    ai_prompt = (
        f"You are producing a NotebookLM-style Studio Pack for '{title}'.\n"
        f"Grounded strictly in these sources:\n{combined[:3600]}\n\n"
        "Return strict JSON with keys:\n"
        "- briefing_summary (string)\n"
        "- dialogue (array of {speaker: 'Nashmi'|'Petra', line: string, citation: string})\n"
        "- faq (array of {question, answer, citation})\n"
        "- study_guide_bullets (string[])\n"
        "- glossary (array of {term, definition})"
    )
    ai_pack = router.generate_json(
        prompt=ai_prompt,
        system="You are an academic audio producer creating source-grounded NotebookLM study packs. Return ONLY valid JSON.",
    )

    if ai_pack and isinstance(ai_pack.get("dialogue"), list) and ai_pack["dialogue"]:
        mode = "agentic_ai"
        studio_pack = {
            "briefing_summary": ai_pack.get("briefing_summary", ""),
            "audio_overview": {
                "hosts": ["Nashmi", "Petra"],
                "estimated_minutes": max(2, round(len(ai_pack["dialogue"]) * 0.45)),
                "dialogue": ai_pack["dialogue"],
            },
            "faq": ai_pack.get("faq", []),
            "study_guide": ai_pack.get("study_guide_bullets", []),
            "glossary": ai_pack.get("glossary", []),
        }
    else:
        mode = "deterministic_fallback"
        c0 = chunks[0]["citation_id"] if chunks else "S1"
        c1 = chunks[1]["citation_id"] if len(chunks) > 1 else c0
        c2 = chunks[2]["citation_id"] if len(chunks) > 2 else c0
        dialogue = [
            {"speaker": "Nashmi", "line": f"Welcome to LMDpro Deep Dive! Today we're unpacking '{title}' directly from {len(sources)} source document(s).", "citation": c0},
            {"speaker": "Petra", "line": f"Right—what stands out immediately is how it organizes core ideas around {', '.join(concepts[:3])} at roughly a Level {analysis['metrics']['recommended_tier']} pace.", "citation": c0},
            {"speaker": "Nashmi", "line": f"Let's zoom in on '{sections[0]}'. Why should a learner prioritize this first?", "citation": c1},
            {"speaker": "Petra", "line": f"Because without that foundation, it's hard to evaluate trade-offs or execute reliably. The source specifically walks through {concepts[0]} before advancing.", "citation": c1},
            {"speaker": "Nashmi", "line": f"And for anyone applying this on the job tomorrow, what's the single best next step?", "citation": c2},
            {"speaker": "Petra", "line": "Complete the guided mastery check at 80%+, map one real workflow in your team, and revisit the glossary & explainer video below to reinforce recall.", "citation": c2},
        ]
        studio_pack = {
            "briefing_summary": f"Source-grounded briefing for '{title}' ({analysis['metrics']['word_count']} words, ~{analysis['metrics']['estimated_reading_minutes']} min study). Core concepts: {', '.join(concepts[:5])}.",
            "audio_overview": {
                "hosts": ["Nashmi", "Petra"],
                "estimated_minutes": 3,
                "dialogue": dialogue,
            },
            "faq": [
                {
                    "question": f"What is the primary goal of {title}?",
                    "answer": f"To build practical competency around {', '.join(concepts[:3])} aligned with Bloom's {', '.join(analysis['bloom_alignment']['primary_levels'][:2])} levels.",
                    "citation": c0,
                },
                {
                    "question": "How long should I budget to complete this module?",
                    "answer": f"Approximately {analysis['metrics']['estimated_reading_minutes']} minutes of focused reading plus applied reflection and quiz review.",
                    "citation": c1,
                },
                {
                    "question": "Which prerequisite knowledge helps most?",
                    "answer": f"Comfort with foundational concepts related to {concepts[0]} and structured problem-solving.",
                    "citation": c2,
                },
            ],
            "study_guide": [
                f"Core section focus: {sec}" for sec in sections
            ] + [f"Self-check: Explain '{c}' in one practical workplace example." for c in concepts[:3]],
            "glossary": [
                {"term": c.replace("-", " ").title(), "definition": f"Key concept referenced in '{title}' — review chunk [{chunks[min(i, len(chunks)-1)]['citation_id'] if chunks else 'S1'}]."}
                for i, c in enumerate(concepts[:6])
            ],
        }

    notebook_id = f"nb_{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc).isoformat()
    result: Dict[str, Any] = {
        "status": "success",
        "notebook_id": notebook_id,
        "title": title,
        "generation_mode": mode,
        "source_count": len(sources),
        "citation_chunks_count": len(chunks),
        "citations": chunks[:12],
        "notebooklm_export_hint": "Import the generated Markdown Briefing Doc directly into Google NotebookLM (https://notebooklm.google.com) for interactive voice chat.",
        "studio": studio_pack,
        "created_at": now,
    }

    if persist:
        db = db or OpenSourceDatabase()
        _ensure_notebook_table(db)
        if db.backend == "postgresql":
            with db._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO notebooks (id, title, sources_json, studio_json, created_at) VALUES (%s,%s,%s,%s,%s)",
                        (notebook_id, title, json.dumps(sources, ensure_ascii=False), json.dumps(result, ensure_ascii=False), now),
                    )
                conn.commit()
        else:
            with db._connect_sqlite() as conn:
                conn.execute(
                    "INSERT INTO notebooks (id, title, sources_json, studio_json, created_at) VALUES (?,?,?,?,?)",
                    (notebook_id, title, json.dumps(sources, ensure_ascii=False), json.dumps(result, ensure_ascii=False), now),
                )
                conn.commit()
        db.log_agent_run("notebooklm_studio", mode, "ok", {"notebook_id": notebook_id, "title": title})

    return result


def ask_notebook(
    question: str,
    sources: List[Dict[str, str]],
    router: Optional[FreeAgenticAIRouter] = None,
) -> Dict[str, Any]:
    """Answer a question strictly grounded in provided sources with inline [S#] citations."""
    router = router or FreeAgenticAIRouter()
    chunks = chunk_sources(sources)
    q_terms = set(re.findall(r"[A-Za-z0-9]{3,}", question.lower()))
    ranked = sorted(
        chunks,
        key=lambda ch: sum(1 for t in q_terms if t in ch["excerpt"].lower()),
        reverse=True,
    )[:4]

    if not ranked:
        return {"status": "success", "answer": "No grounded source excerpts matched your question.", "citations": []}

    context = "\n".join(f"[{c['citation_id']}] ({c['source_title']}): {c['excerpt']}" for c in ranked)
    res = router.generate(
        prompt=f"Answer the question strictly using the excerpts below. Cite sources inline as [S1], [S2].\n\n{context}\n\nQuestion: {question}",
        system="You are a grounded research tutor resembling Google NotebookLM. Cite every claim.",
    )
    if res and res.text:
        return {
            "status": "success",
            "mode": f"agentic_ai:{res.provider}",
            "answer": res.text,
            "citations": ranked,
        }

    top = ranked[0]
    return {
        "status": "success",
        "mode": "extractive_grounded_fallback",
        "answer": f"Based on [{top['citation_id']}] ({top['source_title']}): \"{top['excerpt']}\"",
        "citations": ranked,
    }

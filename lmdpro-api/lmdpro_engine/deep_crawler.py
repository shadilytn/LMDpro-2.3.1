"""Autonomous Deep-Crawl, Web Scrape, Research & Open-Data LMS Ingestion Engine.

Default preset covers 20 open-source & enterprise LMS ecosystems:
Moodle, Chamilo, Open edX, Totara Learn, Canvas, Forma, Effectus, ILIAS, OpenOLAT,
Opigno, .LRN, ATutor, Edu-Sharing, LatitudeLearning, eFront, NexusComply,
SolutionOLAT, Opentute, Percolate, and Sakai.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .connectors import fetch_web_markdown
from .database import OpenSourceDatabase
from .pedagogy import analyze_source_material, generate_tiered_curriculum
from .providers import FreeAgenticAIRouter

OPEN_LMS_PRESETS: List[Dict[str, Any]] = [
    {"id": "moodle", "name": "Moodle", "url": "https://moodle.org/", "license": "GPLv3", "category": "Open-Source LMS", "standards": ["SCORM", "LTI 1.3", "xAPI", "H5P", "QTI"], "strengths": "Plugin ecosystem, competencies, quizzes, global university adoption."},
    {"id": "chamilo", "name": "Chamilo", "url": "https://chamilo.org/", "license": "GPLv3", "category": "Open-Source LMS", "standards": ["SCORM", "LTI", "AIC"], "strengths": "Lightweight UX, rapid course authoring, multilingual/RTL support."},
    {"id": "openedx", "name": "Open edX", "url": "https://openedx.org/", "license": "AGPLv3", "category": "MOOC / Higher Ed LMS", "standards": ["LTI", "xAPI", "SCORM", "OLX"], "strengths": "Modular XBlocks, MicroMasters scale, analytics, verified certificates."},
    {"id": "totara", "name": "Totara Learn", "url": "https://www.totara.com/", "license": "Open Core / GPL", "category": "Enterprise LMS / LXP", "standards": ["SCORM", "xAPI", "LTI", "cmi5"], "strengths": "Org hierarchies, compliance programs, adaptive talent workflows."},
    {"id": "canvas", "name": "Canvas LMS", "url": "https://www.instructure.com/canvas", "license": "AGPLv3", "category": "Higher Ed / K-12 LMS", "standards": ["LTI 1.3", "QTI", "SCORM", "Common Cartridge"], "strengths": "SpeedGrader, outcomes rubrics, REST API, developer extensibility."},
    {"id": "forma", "name": "Forma LMS", "url": "https://www.formalms.org/", "license": "GPLv2", "category": "Corporate Open-Source LMS", "standards": ["SCORM", "AIC"], "strengths": "Corporate training catalogs, multi-tenant org charts, certification rules."},
    {"id": "effectus", "name": "Effectus", "url": "https://www.effectus.co/", "license": "Commercial / Open Data", "category": "Corporate Learning", "standards": ["SCORM", "xAPI"], "strengths": "Structured corporate onboarding and skills competency mapping."},
    {"id": "ilias", "name": "ILIAS", "url": "https://www.ilias.de/", "license": "GPLv3", "category": "Open-Source LMS", "standards": ["SCORM", "LTI", "QTI", "cmi5"], "strengths": "Fine-grained RBAC, adaptive assessments, European university governance."},
    {"id": "openolat", "name": "OpenOLAT", "url": "https://www.openolat.com/", "license": "Apache 2.0", "category": "Open-Source LMS", "standards": ["SCORM", "LTI 1.3", "QTI 2.1"], "strengths": "Flexible course editor, e-assessments, portfolio workflows."},
    {"id": "opigno", "name": "Opigno", "url": "https://www.opigno.org/", "license": "GPLv2 (Drupal)", "category": "Open-Source LMS", "standards": ["SCORM", "xAPI", "H5P"], "strengths": "Learning paths, Drupal CMS integration, adaptive branching rules."},
    {"id": "dotlrn", "name": ".LRN", "url": "https://dotlrn.org/", "license": "GPLv2", "category": "Academic Community LMS", "standards": ["SCORM", "IMS LD"], "strengths": "Collaborative research portals, academic communities, modular packages."},
    {"id": "atutor", "name": "ATutor", "url": "https://atutor.github.io/", "license": "GPL", "category": "Accessibility-First LMS", "standards": ["SCORM", "IMS CP", "WCAG"], "strengths": "WCAG accessibility leadership, lightweight social learning."},
    {"id": "edu_sharing", "name": "Edu-Sharing", "url": "https://edu-sharing.com/", "license": "GPLv3", "category": "OER Repository & LMS Bridge", "standards": ["LTI", "LOM", "OAI-PMH"], "strengths": "Open Educational Resources (OER) federation, metadata indexing, cross-LMS sharing."},
    {"id": "latitude", "name": "LatitudeLearning", "url": "https://www.latitudelearning.com/", "license": "Open API / Enterprise", "category": "Partner Training LMS", "standards": ["SCORM", "xAPI", "AICC"], "strengths": "Extended enterprise partner certification and role-based catalogs."},
    {"id": "efront", "name": "eFront", "url": "https://www.efrontlearning.com/", "license": "Enterprise / Open Heritage", "category": "Enterprise LMS", "standards": ["SCORM", "xAPI", "CMI5"], "strengths": "Enterprise portals, skills gap analytics, gamification, custom reporting."},
    {"id": "nexuscomply", "name": "NexusComply", "url": "https://www.nexuscomply.com/", "license": "Enterprise Compliance", "category": "Compliance Learning", "standards": ["SCORM", "Audit Logs"], "strengths": "Regulatory compliance tracking, policy attestations, audit readiness."},
    {"id": "solutionolat", "name": "SolutionOLAT", "url": "https://www.openolat.com/", "license": "Apache 2.0 Heritage", "category": "Hosted OLAT Variant", "standards": ["SCORM", "LTI", "QTI"], "strengths": "Managed OpenOLAT hosting, exam delivery, institutional SSO."},
    {"id": "opentute", "name": "Opentute", "url": "https://www.opentute.com/", "license": "Open API / SaaS", "category": "Social Learning Platform", "standards": ["xAPI", "LTI", "REST"], "strengths": "Social cohort learning, peer coaching, challenge-based assessments."},
    {"id": "percolate", "name": "Percolate", "url": "https://www.percolate.com/", "license": "Enterprise Content Ops", "category": "Knowledge & Marketing Ops", "standards": ["REST", "Brand Governance"], "strengths": "Structured content taxonomy, editorial workflows, multi-channel publishing."},
    {"id": "sakai", "name": "Sakai", "url": "https://www.sakailms.org/", "license": "ECL 2.0", "category": "Open-Source Academic LMS", "standards": ["LTI 1.3", "SCORM", "QTI", "Common Cartridge"], "strengths": "Community-driven higher education LMS, gradebook, research collaboration."},
]


def _ensure_research_tables(db: OpenSourceDatabase) -> None:
    if db.backend == "postgresql":
        with db._connect_pg() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS lms_sources (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        url TEXT,
                        license TEXT,
                        category TEXT,
                        standards_json TEXT,
                        strengths TEXT,
                        crawled_title TEXT,
                        crawled_excerpt TEXT,
                        bloom_json TEXT,
                        last_researched_at TEXT
                    );
                    CREATE TABLE IF NOT EXISTS researched_paths (
                        id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        major TEXT,
                        source_ids_json TEXT,
                        package_json TEXT,
                        created_at TEXT
                    );
                    """
                )
            conn.commit()
        return

    with db._connect_sqlite() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS lms_sources (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                url TEXT,
                license TEXT,
                category TEXT,
                standards_json TEXT,
                strengths TEXT,
                crawled_title TEXT,
                crawled_excerpt TEXT,
                bloom_json TEXT,
                last_researched_at TEXT
            );
            CREATE TABLE IF NOT EXISTS researched_paths (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                major TEXT,
                source_ids_json TEXT,
                package_json TEXT,
                created_at TEXT
            );
            """
        )
        conn.commit()


def run_autonomous_lms_research(
    db: Optional[OpenSourceDatabase] = None,
    router: Optional[FreeAgenticAIRouter] = None,
    live_crawl: bool = False,
    limit: int = 20,
    extra_urls: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Deep-crawl/index all preset open-source LMS sources, analyze with Bloom/AI reasoning,
    store structured records in the live open-source DB, and synthesize Learning Paths.
    """
    db = db or OpenSourceDatabase()
    router = router or FreeAgenticAIRouter()
    _ensure_research_tables(db)

    now = datetime.now(timezone.utc).isoformat()
    targets = list(OPEN_LMS_PRESETS[: max(1, min(limit, len(OPEN_LMS_PRESETS)))])
    if extra_urls:
        for i, u in enumerate(extra_urls, 1):
            targets.append(
                {
                    "id": f"custom_{i}",
                    "name": f"Custom Source {i}",
                    "url": u,
                    "license": "Public Web",
                    "category": "External Preset",
                    "standards": ["HTML/Markdown"],
                    "strengths": "Externally supplied web research source.",
                }
            )

    indexed: List[Dict[str, Any]] = []
    crawled_live_ok = 0

    for item in targets:
        crawled_title = item["name"]
        crawled_excerpt = (
            f"{item['name']} ({item['category']}, license: {item['license']}). "
            f"Supported standards: {', '.join(item['standards'])}. "
            f"Key capabilities: {item['strengths']}"
        )
        if live_crawl and item["url"].startswith("http"):
            try:
                page = fetch_web_markdown(item["url"], max_chars=2400)
                if page.get("content"):
                    crawled_title = page.get("title") or item["name"]
                    crawled_excerpt = f"{crawled_excerpt}\n\nLive excerpt:\n{page['content'][:1600]}"
                    crawled_live_ok += 1
            except Exception:
                # Graceful fallback to structured preset metadata
                pass

        analysis = analyze_source_material(crawled_excerpt)
        rec = {
            **item,
            "crawled_title": crawled_title,
            "crawled_excerpt": crawled_excerpt[:2000],
            "bloom_json": json.dumps(analysis["bloom_alignment"]),
            "last_researched_at": now,
        }
        indexed.append(rec)

        if db.backend == "postgresql":
            with db._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO lms_sources (id, name, url, license, category, standards_json, strengths, crawled_title, crawled_excerpt, bloom_json, last_researched_at)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (id) DO UPDATE SET
                            crawled_title=EXCLUDED.crawled_title,
                            crawled_excerpt=EXCLUDED.crawled_excerpt,
                            bloom_json=EXCLUDED.bloom_json,
                            last_researched_at=EXCLUDED.last_researched_at
                        """,
                        (
                            rec["id"], rec["name"], rec["url"], rec["license"], rec["category"],
                            json.dumps(rec["standards"]), rec["strengths"],
                            rec["crawled_title"], rec["crawled_excerpt"], rec["bloom_json"], now,
                        ),
                    )
                conn.commit()
        else:
            with db._connect_sqlite() as conn:
                conn.execute(
                    """
                    INSERT INTO lms_sources (id, name, url, license, category, standards_json, strengths, crawled_title, crawled_excerpt, bloom_json, last_researched_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(id) DO UPDATE SET
                        crawled_title=excluded.crawled_title,
                        crawled_excerpt=excluded.crawled_excerpt,
                        bloom_json=excluded.bloom_json,
                        last_researched_at=excluded.last_researched_at
                    """,
                    (
                        rec["id"], rec["name"], rec["url"], rec["license"], rec["category"],
                        json.dumps(rec["standards"]), rec["strengths"],
                        rec["crawled_title"], rec["crawled_excerpt"], rec["bloom_json"], now,
                    ),
                )
                conn.commit()

    # Synthesize 3 integrated academic Learning Paths from the researched LMS open data
    bundles = [
        (
            "lp_open_lms_architect",
            "Open-Source LMS Architecture & Interoperability (LTI 1.3, SCORM, xAPI)",
            "Information Technology",
            ["moodle", "openedx", "canvas", "ilias", "openolat", "sakai"],
        ),
        (
            "lp_corporate_compliance_lxp",
            "Enterprise Corporate LXP, Compliance & Talent Systems",
            "Business Administration",
            ["totara", "forma", "effectus", "latitude", "efront", "nexuscomply"],
        ),
        (
            "lp_oer_social_learning",
            "OER Repositories, Accessibility, Social & Content-Driven Learning",
            "AI & Data Science",
            ["chamilo", "opigno", "dotlrn", "atutor", "edu_sharing", "solutionolat", "opentute", "percolate"],
        ),
    ]

    synthesized: List[Dict[str, Any]] = []
    for pid, title, major, sids in bundles:
        seed = "\n".join(
            f"- {r['name']} ({r['category']}): {r['strengths']} Standards: {', '.join(r['standards'])}"
            for r in indexed
            if r["id"] in sids
        )
        pkg = generate_tiered_curriculum(f"# {title}\n\n{seed}", major=major, router=router)
        pkg["id"] = pid
        pkg["source_lms_ids"] = sids
        synthesized.append(pkg)

        if db.backend == "postgresql":
            with db._connect_pg() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO researched_paths (id, title, major, source_ids_json, package_json, created_at)
                        VALUES (%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (id) DO UPDATE SET package_json=EXCLUDED.package_json, created_at=EXCLUDED.created_at
                        """,
                        (pid, title, major, json.dumps(sids), json.dumps(pkg, ensure_ascii=False), now),
                    )
                conn.commit()
        else:
            with db._connect_sqlite() as conn:
                conn.execute(
                    """
                    INSERT INTO researched_paths (id, title, major, source_ids_json, package_json, created_at)
                    VALUES (?,?,?,?,?,?)
                    ON CONFLICT(id) DO UPDATE SET package_json=excluded.package_json, created_at=excluded.created_at
                    """,
                    (pid, title, major, json.dumps(sids), json.dumps(pkg, ensure_ascii=False), now),
                )
                conn.commit()

    db.log_agent_run(
        "autonomous_lms_research",
        "free_agentic_ai_router",
        "ok",
        {"sources_indexed": len(indexed), "live_crawls_ok": crawled_live_ok, "paths_created": len(synthesized)},
    )

    return {
        "status": "success",
        "sources_indexed": len(indexed),
        "live_crawls_ok": crawled_live_ok,
        "learning_paths_synthesized": len(synthesized),
        "database_backend": db.backend,
        "sources": [
            {"id": r["id"], "name": r["name"], "category": r["category"], "license": r["license"], "standards": r["standards"]}
            for r in indexed
        ],
        "learning_paths": [{"id": p["id"], "title": p["title"], "major": p["major"], "total_xp": p.get("total_xp")} for p in synthesized],
    }

"""Reusable SEO Blog Post & Editorial Resource Package Generator for LMDpro."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from .database import OpenSourceDatabase
from .pedagogy import analyze_source_material, extract_key_concepts


def _slugify(text: str, suffix: str | int = "") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:58]
    if not slug:
        slug = "article"
    return f"{slug}-{suffix}" if suffix != "" else slug


def generate_seo_blog_record(
    title: str,
    body_text: str,
    category: str = "eLearning",
    course_url: str = "/slides",
    resource_url: str = "/docs",
    slug_suffix: str | int = "",
) -> Dict[str, Any]:
    """Generate a structured, SEO/GEO-optimized blog record with JSON-LD schema & keywords."""
    analysis = analyze_source_material(body_text)
    concepts = extract_key_concepts(f"{title} {body_text}", limit=8)
    keywords = list(dict.fromkeys(["LMDpro", "eLearning", category] + concepts))[:10]
    slug = _slugify(title, slug_suffix)
    plain_body = re.sub(r"<[^>]+>", " ", body_text)
    summary = re.sub(r"\s+", " ", plain_body).strip()[:160]
    ld_json = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": title,
        "description": summary,
        "keywords": ",".join(keywords),
        "author": {"@type": "Organization", "name": "LMDpro Editorial Team"},
        "publisher": {"@type": "Organization", "name": "LMDpro", "url": "https://lmdpro.app"},
        "mainEntityOfPage": f"https://lmdpro.app/blog/{slug}",
    }
    return {
        "slug": slug,
        "url": f"/blog/{slug}",
        "title": title,
        "category": category,
        "summary": summary,
        "keywords": keywords,
        "reading_minutes": analysis["metrics"]["estimated_reading_minutes"],
        "word_count": analysis["metrics"]["word_count"],
        "has_arabic_rtl": analysis["metrics"]["has_arabic_rtl"],
        "course_url": course_url,
        "resource_url": resource_url,
        "json_ld": ld_json,
    }


def export_blog_catalog_from_db(
    db: Optional[OpenSourceDatabase] = None,
    limit: int = 60,
) -> Dict[str, Any]:
    """Export SEO-ready blog post packages directly from courses stored in the open-source DB."""
    db = db or OpenSourceDatabase()
    courses = db.list_courses(limit=limit)
    posts: List[Dict[str, Any]] = []
    for c in courses:
        posts.append(
            generate_seo_blog_record(
                title=f"{c['name']} — Complete Guide & Resources",
                body_text=c.get("description") or c["name"],
                category="Course Guide",
                course_url=c.get("website_url") or "/slides",
                resource_url="/docs",
                slug_suffix=c["id"],
            )
        )
    return {
        "status": "success",
        "backend": db.backend,
        "count": len(posts),
        "posts": posts,
    }

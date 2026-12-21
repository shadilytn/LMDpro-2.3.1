"""Typed Python SDK for LMDpro (local engine, REST API, and Odoo 19 JSON-2)."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import httpx

from lmdpro_engine.database import OpenSourceDatabase
from lmdpro_engine.odoo_connector import OdooELearningConnector
from lmdpro_engine.pedagogy import (
    analyze_source_material,
    generate_assessment,
    generate_explainer_diagram,
    generate_skill_path,
    generate_tiered_curriculum,
    run_agentic_automation,
)
from lmdpro_engine.providers import FreeAgenticAIRouter
from lmdpro_engine.skills_loader import get_skill, list_skills


class LMDproClient:
    """Unified SDK to orchestrate LMDpro eLearning generation locally or via REST/Odoo APIs."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        odoo_url: Optional[str] = None,
        odoo_api_key: Optional[str] = None,
        timeout: float = 30.0,
    ):
        self.api_key = api_key or os.getenv("LMDPRO_API_KEY", "")
        self.base_url = (base_url or os.getenv("LMDPRO_API_URL", "")).rstrip("/")
        self.timeout = timeout
        self.router = FreeAgenticAIRouter(timeout=timeout)
        self.odoo = OdooELearningConnector(odoo_url=odoo_url, api_key=odoo_api_key, timeout=timeout)
        self.db = OpenSourceDatabase()

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}{path}", json=payload, headers=self._headers())
            resp.raise_for_status()
            return resp.json()

    def analyze(self, source_text: str) -> Dict[str, Any]:
        if self.base_url:
            return self._post("/v1/analyze", {"source_text": source_text})
        return analyze_source_material(source_text)

    def build_curriculum(
        self, source_text: str, academic_level: str = "all-tiers", major: str = "General"
    ) -> Dict[str, Any]:
        if self.base_url:
            return self._post(
                "/v1/curriculum",
                {"source_text": source_text, "academic_level": academic_level, "major": major},
            )
        return generate_tiered_curriculum(
            source_text, academic_level=academic_level, major=major, router=self.router
        )

    def build_assessment(
        self,
        source_text: str,
        num_questions: int = 5,
        bloom_levels: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        if self.base_url:
            return self._post(
                "/v1/assessments",
                {
                    "source_text": source_text,
                    "num_questions": num_questions,
                    "bloom_levels": bloom_levels,
                },
            )
        return generate_assessment(
            source_text, num_questions=num_questions, bloom_levels=bloom_levels, router=self.router
        )

    def build_diagram(
        self, topic: str, diagram_type: str = "learning_path", steps: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        if self.base_url:
            return self._post(
                "/v1/diagrams",
                {"topic": topic, "diagram_type": diagram_type, "steps": steps},
            )
        return generate_explainer_diagram(topic, diagram_type=diagram_type, steps=steps)

    def build_skill_path(self, role_goal: str, current_level: int = 1) -> Dict[str, Any]:
        if self.base_url:
            return self._post(
                "/v1/skill-paths", {"role_goal": role_goal, "current_level": current_level}
            )
        return generate_skill_path(role_goal, current_level=current_level)

    def automate(
        self,
        source_text: str,
        major: str = "AI & Data Science",
        goal: str = "Build a complete tiered course package",
    ) -> Dict[str, Any]:
        if self.base_url:
            return self._post(
                "/v1/automate", {"source_text": source_text, "major": major, "goal": goal}
            )
        return run_agentic_automation(source_text, major=major, goal=goal, router=self.router)

    def list_skills(self) -> List[Dict[str, Any]]:
        if self.base_url:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(f"{self.base_url}/v1/skills", headers=self._headers())
                resp.raise_for_status()
                return resp.json().get("skills", [])
        return list_skills()

    def get_skill(self, name: str) -> Optional[Dict[str, Any]]:
        return get_skill(name)

    def provider_status(self) -> Dict[str, Any]:
        return {
            "preferred_order": self.router.preferred_order,
            "providers": self.router.available_providers(),
            "odoo_configured": self.odoo.configured,
        }

    def db_stats(self) -> Dict[str, Any]:
        return self.db.stats()

    def db_courses(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        return self.db.list_courses(limit=limit, offset=offset)

    def db_search(self, query: str, limit: int = 25) -> List[Dict[str, Any]]:
        return self.db.search_courses(query, limit=limit)

    def db_query(self, sql: str, limit: int = 50) -> Dict[str, Any]:
        return self.db.read_only_query(sql, limit=limit)

    def sync_odoo_to_db(self) -> Dict[str, Any]:
        courses = self.odoo.list_courses(published_only=False, limit=200)
        n_courses = self.db.upsert_courses(courses)
        n_skills = self.db.upsert_skills(self.list_skills())
        self.db.log_agent_run("sync_odoo_to_db", "odoo_19", "ok", {"courses": n_courses, "skills": n_skills})
        return {"status": "ok", "courses_synced": n_courses, "skills_synced": n_skills, "backend": self.db.backend}

    def create_course_asset(self, raw_markdown: str, output_format: str = "assessment") -> Dict[str, Any]:
        """Backward-compatible helper from v1 SDK."""
        if output_format == "curriculum":
            return self.build_curriculum(raw_markdown)
        if output_format == "diagram":
            return self.build_diagram(raw_markdown[:60])
        if output_format == "automate":
            return self.automate(raw_markdown)
        return self.build_assessment(raw_markdown)

    def notebooklm_studio(self, title: str, sources: List[Dict[str, str]], persist: bool = True) -> Dict[str, Any]:
        from lmdpro_engine.notebooklm_studio import generate_notebooklm_studio
        if self.base_url:
            return self._post("/v1/notebooklm/studio", {"title": title, "sources": sources, "persist": persist})
        return generate_notebooklm_studio(title, sources, persist=persist, db=self.db, router=self.router)

    def notebooklm_ask(self, question: str, sources: List[Dict[str, str]]) -> Dict[str, Any]:
        from lmdpro_engine.notebooklm_studio import ask_notebook
        if self.base_url:
            return self._post("/v1/notebooklm/ask", {"question": question, "sources": sources})
        return ask_notebook(question, sources, router=self.router)

    def video_storyboard(self, title: str, source_text: str, target_seconds: int = 45) -> Dict[str, Any]:
        from lmdpro_engine.video_explainer import generate_video_storyboard
        if self.base_url:
            return self._post("/v1/video/storyboard", {"title": title, "source_text": source_text, "target_seconds": target_seconds})
        return generate_video_storyboard(title, source_text, target_seconds=target_seconds, router=self.router)

    def sandbox_status(self) -> Dict[str, Any]:
        from lmdpro_engine.sandbox import sandbox_status
        if self.base_url:
            with httpx.Client(timeout=self.timeout) as client:
                r = client.get(f"{self.base_url}/v1/sandbox/status", headers=self._headers())
                r.raise_for_status()
                return r.json()
        return sandbox_status()

    def sandbox_execute(self, code: str, timeout_sec: float = 5.0, memory_mb: int = 128) -> Dict[str, Any]:
        from lmdpro_engine.sandbox import execute_python_sandboxed
        if self.base_url:
            return self._post("/v1/sandbox/execute", {"code": code, "timeout_sec": timeout_sec, "memory_mb": memory_mb})
        return execute_python_sandboxed(code, timeout_sec=timeout_sec, memory_mb=memory_mb)

    def colab_status(self) -> Dict[str, Any]:
        from lmdpro_engine.colab_connector import colab_status
        if self.base_url:
            with httpx.Client(timeout=self.timeout) as client:
                r = client.get(f"{self.base_url}/v1/colab/status", headers=self._headers())
                r.raise_for_status()
                return r.json()
        return colab_status()

    def colab_notebook(self, title: str, source_text: str, output_path: Optional[str] = None) -> Dict[str, Any]:
        from lmdpro_engine.colab_connector import generate_colab_notebook
        if self.base_url:
            return self._post("/v1/colab/notebook", {"title": title, "source_text": source_text, "output_path": output_path})
        return generate_colab_notebook(title, source_text, output_path=output_path, router=self.router)

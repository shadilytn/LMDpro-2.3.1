"""FastAPI Open-Source REST & MCP-over-HTTP API for LMDpro."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from lmdpro_engine import __version__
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
from mcp_server.server import LMDproMCPServer

app = FastAPI(
    title="LMDpro Open-Source eLearning API",
    version=__version__,
    description=(
        "Autonomous eLearning REST API, MCP JSON-RPC 2.0 gateway, skills.sh registry, "
        "and free multi-provider agentic AI router inspired by Coursera, edX, Microsoft Learn, and Google Skills Boost."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

router = FreeAgenticAIRouter()
mcp_server = LMDproMCPServer(router=router)
odoo_connector = OdooELearningConnector()


class AnalyzeRequest(BaseModel):
    source_text: str = Field(..., min_length=1)


class CurriculumRequest(BaseModel):
    source_text: str = Field(..., min_length=1)
    academic_level: str = "all-tiers"
    major: str = "General"


class AssessmentRequest(BaseModel):
    source_text: str = Field(..., min_length=1)
    num_questions: int = Field(5, ge=1, le=20)
    bloom_levels: Optional[List[str]] = None


class DiagramRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    diagram_type: str = Field("learning_path", pattern="^(learning_path|concept_map|sequence)$")
    steps: Optional[List[str]] = None


class SkillPathRequest(BaseModel):
    role_goal: str = Field(..., min_length=1)
    current_level: int = Field(1, ge=1, le=5)


class AutomateRequest(BaseModel):
    source_text: str = Field(..., min_length=1)
    major: str = "AI & Data Science"
    goal: str = "Build a complete tiered course package"


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "lmdpro-elearning-api",
        "version": __version__,
        "providers": router.available_providers(),
        "odoo_configured": odoo_connector.configured,
        "mcp_tools": len(mcp_server.tools),
        "skills_count": len(list_skills()),
    }


@app.post("/v1/analyze")
def api_analyze(req: AnalyzeRequest) -> Dict[str, Any]:
    return analyze_source_material(req.source_text)


@app.post("/v1/curriculum")
def api_curriculum(req: CurriculumRequest) -> Dict[str, Any]:
    return generate_tiered_curriculum(
        req.source_text,
        academic_level=req.academic_level,
        major=req.major,
        router=router,
    )


@app.post("/v1/assessments")
def api_assessments(req: AssessmentRequest) -> Dict[str, Any]:
    return generate_assessment(
        req.source_text,
        num_questions=req.num_questions,
        bloom_levels=req.bloom_levels,
        router=router,
    )


@app.post("/v1/diagrams")
def api_diagrams(req: DiagramRequest) -> Dict[str, Any]:
    return generate_explainer_diagram(req.topic, diagram_type=req.diagram_type, steps=req.steps)


@app.post("/v1/skill-paths")
def api_skill_paths(req: SkillPathRequest) -> Dict[str, Any]:
    return generate_skill_path(req.role_goal, current_level=req.current_level)


@app.post("/v1/automate")
def api_automate(req: AutomateRequest) -> Dict[str, Any]:
    return run_agentic_automation(req.source_text, major=req.major, goal=req.goal, router=router)


@app.get("/v1/skills")
def api_list_skills() -> Dict[str, Any]:
    return {"status": "success", "skills": list_skills()}


@app.get("/v1/skills/{name}")
def api_get_skill(name: str) -> Dict[str, Any]:
    skill = get_skill(name)
    if not skill:
        raise HTTPException(status_code=404, detail=f"Skill '{name}' not found")
    return skill


@app.get("/v1/odoo/courses")
def api_odoo_courses(published_only: bool = True) -> Dict[str, Any]:
    if not odoo_connector.configured:
        raise HTTPException(
            status_code=503,
            detail="Odoo connector not configured. Set ODOO_URL and ODOO_API_KEY.",
        )
    return {"status": "success", "courses": odoo_connector.list_courses(published_only=published_only)}


@app.post("/mcp")
def api_mcp(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    resp = mcp_server.handle_jsonrpc(payload)
    return resp or {"jsonrpc": "2.0", "id": None, "result": {}}

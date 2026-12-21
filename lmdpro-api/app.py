"""FastAPI Open-Source REST & MCP-over-HTTP API for LMDpro."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from lmdpro_engine import __version__
from lmdpro_engine.blog_engine import export_blog_catalog_from_db
from lmdpro_engine.colab_connector import colab_status, generate_colab_notebook
from lmdpro_engine.connectors import (
    connector_registry_status,
    fetch_web_markdown,
    inspect_github_repo,
)
from lmdpro_engine.database import OpenSourceDatabase
from lmdpro_engine.deep_crawler import OPEN_LMS_PRESETS, run_autonomous_lms_research
from lmdpro_engine.notebooklm_studio import ask_notebook, generate_notebooklm_studio
from lmdpro_engine.odoo_connector import OdooELearningConnector
from lmdpro_engine.sandbox import execute_python_sandboxed, sandbox_status
from lmdpro_engine.video_explainer import generate_video_storyboard, render_explainer_mp4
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
db = OpenSourceDatabase()
mcp_server = LMDproMCPServer(router=router, db=db)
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


class QueryRequest(BaseModel):
    sql: str = Field(..., min_length=6)
    limit: int = Field(50, ge=1, le=200)


class FetchRequest(BaseModel):
    url: str = Field(..., min_length=8)
    max_chars: int = Field(6000, ge=200, le=20000)


class DeepResearchRequest(BaseModel):
    live_crawl: bool = False
    limit: int = Field(20, ge=1, le=20)
    extra_urls: Optional[List[str]] = None


class NotebookStudioRequest(BaseModel):
    title: str = Field(..., min_length=1)
    sources: List[Dict[str, str]] = Field(..., min_length=1)
    persist: bool = True


class NotebookAskRequest(BaseModel):
    question: str = Field(..., min_length=1)
    sources: List[Dict[str, str]] = Field(..., min_length=1)


class VideoStoryboardRequest(BaseModel):
    title: str = Field(..., min_length=1)
    source_text: str = Field(..., min_length=1)
    target_seconds: int = Field(45, ge=10, le=300)


class VideoRenderRequest(VideoStoryboardRequest):
    output_mp4: str = Field("exports/explainer.mp4", min_length=5)


class SandboxExecuteRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=16_384)
    timeout_sec: float = Field(5.0, ge=0.5, le=15.0)
    memory_mb: int = Field(128, ge=32, le=512)


class ColabNotebookRequest(BaseModel):
    title: str = Field(..., min_length=1)
    source_text: str = Field(..., min_length=1)
    output_path: Optional[str] = None


@app.get("/health")
def health() -> Dict[str, Any]:
    db_stats = db.stats()
    return {
        "status": "ok",
        "service": "lmdpro-api",
        "version": __version__,
        "providers": router.available_providers(),
        "database": db_stats,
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


@app.get("/v1/db/stats")
def api_db_stats() -> Dict[str, Any]:
    return {"status": "success", **db.stats()}


@app.get("/v1/db/courses")
def api_db_courses(limit: int = 100, offset: int = 0) -> Dict[str, Any]:
    return {"status": "success", "backend": db.backend, "courses": db.list_courses(limit=limit, offset=offset)}


@app.get("/v1/db/search")
def api_db_search(q: str, limit: int = 25) -> Dict[str, Any]:
    return {"status": "success", "backend": db.backend, "results": db.search_courses(q, limit=limit)}


@app.post("/v1/db/query")
def api_db_query(req: QueryRequest) -> Dict[str, Any]:
    try:
        return {"status": "success", **db.read_only_query(req.sql, limit=req.limit)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/v1/connectors")
def api_connectors() -> Dict[str, Any]:
    return connector_registry_status(db.stats(), odoo_connector.configured, router.available_providers())


@app.get("/v1/connectors/github/{owner}/{repo}")
def api_github_repo(owner: str, repo: str) -> Dict[str, Any]:
    return {"status": "success", "repo": inspect_github_repo(f"{owner}/{repo}")}


@app.post("/v1/connectors/fetch")
def api_fetch_url(req: FetchRequest) -> Dict[str, Any]:
    return {"status": "success", **fetch_web_markdown(req.url, max_chars=req.max_chars)}


@app.get("/v1/lms/presets")
def api_lms_presets() -> Dict[str, Any]:
    return {"status": "success", "count": len(OPEN_LMS_PRESETS), "presets": OPEN_LMS_PRESETS}


@app.post("/v1/research/deep-crawl")
def api_deep_research(req: DeepResearchRequest) -> Dict[str, Any]:
    return run_autonomous_lms_research(
        db=db,
        router=router,
        live_crawl=req.live_crawl,
        limit=req.limit,
        extra_urls=req.extra_urls,
    )


@app.get("/v1/blog/export")
def api_blog_export(limit: int = 60) -> Dict[str, Any]:
    return export_blog_catalog_from_db(db=db, limit=min(max(1, limit), 200))


@app.post("/v1/notebooklm/studio")
def api_notebooklm_studio(req: NotebookStudioRequest) -> Dict[str, Any]:
    return generate_notebooklm_studio(req.title, req.sources, persist=req.persist, db=db, router=router)


@app.post("/v1/notebooklm/ask")
def api_notebooklm_ask(req: NotebookAskRequest) -> Dict[str, Any]:
    return ask_notebook(req.question, req.sources, router=router)


@app.post("/v1/video/storyboard")
def api_video_storyboard(req: VideoStoryboardRequest) -> Dict[str, Any]:
    return generate_video_storyboard(req.title, req.source_text, target_seconds=req.target_seconds, router=router)


@app.post("/v1/video/render")
def api_video_render(req: VideoRenderRequest) -> Dict[str, Any]:
    sb = generate_video_storyboard(req.title, req.source_text, target_seconds=req.target_seconds, router=router)
    vtt_path = req.output_mp4.rsplit(".", 1)[0] + ".vtt"
    return render_explainer_mp4(sb, output_mp4_path=req.output_mp4, vtt_output_path=vtt_path)


@app.get("/v1/sandbox/status")
def api_sandbox_status() -> Dict[str, Any]:
    return sandbox_status()


@app.post("/v1/sandbox/execute")
def api_sandbox_execute(req: SandboxExecuteRequest) -> Dict[str, Any]:
    import os
    import httpx
    remote = os.getenv("SANDBOX_SERVER_URL", "").rstrip("/")
    if remote:
        headers = {"Content-Type": "application/json"}
        tok = os.getenv("SANDBOX_TOKEN", "")
        if tok:
            headers["Authorization"] = f"Bearer {tok}"
        with httpx.Client(timeout=req.timeout_sec + 5.0) as client:
            resp = client.post(
                f"{remote}/execute",
                json={"code": req.code, "timeout_sec": req.timeout_sec, "memory_mb": req.memory_mb},
                headers=headers,
            )
            resp.raise_for_status()
            return resp.json()
    return execute_python_sandboxed(code=req.code, timeout_sec=req.timeout_sec, memory_mb=req.memory_mb)


@app.get("/v1/colab/status")
def api_colab_status() -> Dict[str, Any]:
    return colab_status()


@app.post("/v1/colab/notebook")
def api_colab_notebook(req: ColabNotebookRequest) -> Dict[str, Any]:
    return generate_colab_notebook(req.title, req.source_text, output_path=req.output_path, router=router)


@app.post("/mcp")
def api_mcp(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    resp = mcp_server.handle_jsonrpc(payload)
    return resp or {"jsonrpc": "2.0", "id": None, "result": {}}

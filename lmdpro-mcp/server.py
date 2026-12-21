"""Model Context Protocol (MCP) JSON-RPC 2.0 Server for LMDpro.

Supports standard stdio transport (Claude Code, Gemini CLI, Cursor, Windsurf, VS Code)
as well as programmatic invocation from the FastAPI HTTP `/mcp` endpoint.
"""

from __future__ import annotations

import json
import sys
from typing import Any, Callable, Dict, List, Optional

from lmdpro_engine import __version__
from lmdpro_engine.colab_connector import colab_status, generate_colab_notebook
from lmdpro_engine.connectors import (
    connector_registry_status,
    fetch_web_markdown,
    inspect_github_repo,
    list_public_drive_folder,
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


class LMDproMCPServer:
    """Standards-compliant MCP server exposing LMDpro's eLearning automation tools."""

    PROTOCOL_VERSION = "2024-11-05"

    def __init__(self, router: Optional[FreeAgenticAIRouter] = None, db: Optional[OpenSourceDatabase] = None):
        self.router = router or FreeAgenticAIRouter()
        self.odoo = OdooELearningConnector()
        self.db = db or OpenSourceDatabase()
        self.tools: Dict[str, Dict[str, Any]] = {}
        self._register_default_tools()

    def register_tool(
        self,
        name: str,
        description: str,
        input_schema: Dict[str, Any],
        handler: Callable[[Dict[str, Any]], Dict[str, Any]],
    ) -> None:
        self.tools[name] = {
            "name": name,
            "description": description,
            "inputSchema": input_schema,
            "handler": handler,
        }

    def _register_default_tools(self) -> None:
        self.register_tool(
            name="analyze_source_material",
            description="Analyze raw educational text/markdown for word count, academic tier, reading time, RTL Arabic detection, key concepts, and Bloom's Taxonomy alignment.",
            input_schema={
                "type": "object",
                "properties": {"source_text": {"type": "string", "description": "Raw Markdown or prose content."}},
                "required": ["source_text"],
            },
            handler=lambda args: analyze_source_material(args.get("source_text", "")),
        )
        self.register_tool(
            name="generate_tiered_curriculum",
            description="Generate a Levels 1–5 tiered academic curriculum inspired by Coursera, edX, Microsoft Learn, and Google Skills Boost (uses free agentic AI router with local fallback).",
            input_schema={
                "type": "object",
                "properties": {
                    "source_text": {"type": "string"},
                    "academic_level": {"type": "string", "default": "all-tiers"},
                    "major": {"type": "string", "default": "General"},
                },
                "required": ["source_text"],
            },
            handler=lambda args: generate_tiered_curriculum(
                args.get("source_text", ""),
                academic_level=args.get("academic_level", "all-tiers"),
                major=args.get("major", "General"),
                router=self.router,
            ),
        )
        self.register_tool(
            name="generate_assessment",
            description="Generate Bloom's-Taxonomy mapped formative quiz questions and a 3-tier grading rubric grounded in course material.",
            input_schema={
                "type": "object",
                "properties": {
                    "source_text": {"type": "string"},
                    "num_questions": {"type": "integer", "default": 5},
                    "bloom_levels": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["source_text"],
            },
            handler=lambda args: generate_assessment(
                args.get("source_text", ""),
                num_questions=int(args.get("num_questions", 5)),
                bloom_levels=args.get("bloom_levels"),
                router=self.router,
            ),
        )
        self.register_tool(
            name="generate_explainer_diagram",
            description="Generate Mermaid.js learning path, concept map, or sequence explainer diagrams for programmatic SVG rendering.",
            input_schema={
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "diagram_type": {
                        "type": "string",
                        "enum": ["learning_path", "concept_map", "sequence"],
                        "default": "learning_path",
                    },
                    "steps": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["topic"],
            },
            handler=lambda args: generate_explainer_diagram(
                args.get("topic", "LMDpro Track"),
                diagram_type=args.get("diagram_type", "learning_path"),
                steps=args.get("steps"),
            ),
        )
        self.register_tool(
            name="generate_skill_path",
            description="Generate a role-based skill path with XP, estimated hours, and tiered micro-credentials (Microsoft Learn / Google Skills Boost style).",
            input_schema={
                "type": "object",
                "properties": {
                    "role_goal": {"type": "string"},
                    "current_level": {"type": "integer", "default": 1, "minimum": 1, "maximum": 5},
                },
                "required": ["role_goal"],
            },
            handler=lambda args: generate_skill_path(
                args.get("role_goal", "AI Solutions Architect"),
                current_level=int(args.get("current_level", 1)),
            ),
        )
        self.register_tool(
            name="agentic_automate",
            description="Run the autonomous multi-step eLearning pipeline: Analyze -> Curriculum -> Assessment -> Mermaid Diagram -> Skill Path -> QA Bloom Audit.",
            input_schema={
                "type": "object",
                "properties": {
                    "source_text": {"type": "string"},
                    "major": {"type": "string", "default": "AI & Data Science"},
                    "goal": {"type": "string", "default": "Build a complete tiered course package"},
                },
                "required": ["source_text"],
            },
            handler=lambda args: run_agentic_automation(
                args.get("source_text", ""),
                major=args.get("major", "AI & Data Science"),
                goal=args.get("goal", "Build a complete tiered course package"),
                router=self.router,
            ),
        )
        self.register_tool(
            name="list_skills",
            description="List all skills.sh-compatible Agent Skills bundled in LMDpro.",
            input_schema={"type": "object", "properties": {}},
            handler=lambda _args: {"status": "success", "skills": list_skills()},
        )
        self.register_tool(
            name="get_skill",
            description="Load full SKILL.md instructions for a named LMDpro agent skill (progressive disclosure).",
            input_schema={
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
            handler=lambda args: get_skill(args.get("name", ""))
            or {"error": f"Skill '{args.get('name')}' not found"},
        )
        self.register_tool(
            name="provider_status",
            description="Inspect configured free/open-source agentic AI providers (Groq, Gemini, OpenRouter, Cloudflare Workers AI, Ollama).",
            input_schema={"type": "object", "properties": {}},
            handler=lambda _args: {
                "status": "success",
                "preferred_order": self.router.preferred_order,
                "providers": self.router.available_providers(),
                "odoo_configured": self.odoo.configured,
            },
        )
        self.register_tool(
            name="odoo_list_courses",
            description="List courses from a connected Odoo 19 Website Slides instance (requires ODOO_URL and ODOO_API_KEY env vars).",
            input_schema={
                "type": "object",
                "properties": {"published_only": {"type": "boolean", "default": True}},
            },
            handler=lambda args: (
                {"status": "success", "courses": self.odoo.list_courses(published_only=args.get("published_only", True))}
                if self.odoo.configured
                else {"error": "Odoo connector not configured. Set ODOO_URL and ODOO_API_KEY."}
            ),
        )
        # Open-Source Database (SQLite / PostgreSQL) & mcpservers.org Connectors
        self.register_tool(
            name="db_stats",
            description="Inspect the live open-source database (SQLite or PostgreSQL via DATABASE_URL): tables, course count, slides indexed, skills, and agent runs.",
            input_schema={"type": "object", "properties": {}},
            handler=lambda _args: {"status": "success", **self.db.stats()},
        )
        self.register_tool(
            name="db_list_courses",
            description="List indexed courses directly from the open-source database.",
            input_schema={
                "type": "object",
                "properties": {"limit": {"type": "integer", "default": 25}, "offset": {"type": "integer", "default": 0}},
            },
            handler=lambda args: {
                "status": "success",
                "backend": self.db.backend,
                "courses": self.db.list_courses(limit=int(args.get("limit", 25)), offset=int(args.get("offset", 0))),
            },
        )
        self.register_tool(
            name="db_search_courses",
            description="Search indexed courses in the open-source database by keyword.",
            input_schema={
                "type": "object",
                "properties": {"query": {"type": "string"}, "limit": {"type": "integer", "default": 20}},
                "required": ["query"],
            },
            handler=lambda args: {
                "status": "success",
                "backend": self.db.backend,
                "results": self.db.search_courses(args.get("query", ""), limit=int(args.get("limit", 20))),
            },
        )
        self.register_tool(
            name="db_query_readonly",
            description="Run a strictly read-only SELECT/WITH SQL query against the open-source database (mcpservers.org safety standard).",
            input_schema={
                "type": "object",
                "properties": {"sql": {"type": "string"}, "limit": {"type": "integer", "default": 50}},
                "required": ["sql"],
            },
            handler=lambda args: {"status": "success", **self.db.read_only_query(args.get("sql", ""), limit=int(args.get("limit", 50)))},
        )
        self.register_tool(
            name="connector_status",
            description="Inspect all mcpservers.org-aligned connectors (Database, Odoo 19, GitHub, Web Fetch, Google Drive, Free Agentic AI).",
            input_schema={"type": "object", "properties": {}},
            handler=lambda _args: connector_registry_status(self.db.stats(), self.odoo.configured, self.router.available_providers()),
        )
        self.register_tool(
            name="github_repo_info",
            description="Inspect a GitHub repository's metadata, default branch, language, topics, and latest push timestamp.",
            input_schema={
                "type": "object",
                "properties": {"owner_repo": {"type": "string", "description": "Format: owner/repo"}},
                "required": ["owner_repo"],
            },
            handler=lambda args: {"status": "success", "repo": inspect_github_repo(args.get("owner_repo", ""))},
        )
        self.register_tool(
            name="fetch_web_page",
            description="Fetch a public URL and extract clean, token-efficient Markdown/text for educational ingestion.",
            input_schema={
                "type": "object",
                "properties": {"url": {"type": "string"}, "max_chars": {"type": "integer", "default": 6000}},
                "required": ["url"],
            },
            handler=lambda args: {"status": "success", **fetch_web_markdown(args.get("url", ""), max_chars=int(args.get("max_chars", 6000)))},
        )
        self.register_tool(
            name="drive_list_folder",
            description="List files and subfolders inside a public Google Drive folder.",
            input_schema={
                "type": "object",
                "properties": {"folder_id": {"type": "string"}},
                "required": ["folder_id"],
            },
            handler=lambda args: {"status": "success", **list_public_drive_folder(args.get("folder_id", ""))},
        )
        self.register_tool(
            name="lms_preset_catalog",
            description="Return the default open-data preset of 20 LMS platforms (Moodle, Chamilo, Open edX, Totara Learn, Canvas, Forma, Effectus, ILIAS, OpenOLAT, Opigno, .LRN, ATutor, Edu-Sharing, LatitudeLearning, eFront, NexusComply, SolutionOLAT, Opentute, Percolate, Sakai).",
            input_schema={"type": "object", "properties": {}},
            handler=lambda _args: {"status": "success", "count": len(OPEN_LMS_PRESETS), "presets": OPEN_LMS_PRESETS},
        )
        self.register_tool(
            name="autonomous_deep_research",
            description="Autonomously deep-crawl/index the 20 preset open-source LMS ecosystems (plus optional custom URLs), run Bloom & AI analysis, persist to SQLite/PostgreSQL DB, and synthesize tiered Learning Paths.",
            input_schema={
                "type": "object",
                "properties": {
                    "live_crawl": {"type": "boolean", "default": False},
                    "limit": {"type": "integer", "default": 20},
                    "extra_urls": {"type": "array", "items": {"type": "string"}},
                },
            },
            handler=lambda args: run_autonomous_lms_research(
                db=self.db,
                router=self.router,
                live_crawl=bool(args.get("live_crawl", False)),
                limit=int(args.get("limit", 20)),
                extra_urls=args.get("extra_urls"),
            ),
        )
        # NotebookLM-Style Studio & Video Explainer Engine
        self.register_tool(
            name="notebooklm_studio",
            description="Generate a source-grounded NotebookLM-style Studio Pack: two-host Nashmi/Petra Audio Overview script, FAQ, Briefing Doc, Study Guide, Glossary, and inline [S#] citations saved to the open-source DB.",
            input_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "sources": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"title": {"type": "string"}, "content": {"type": "string"}},
                            "required": ["content"],
                        },
                    },
                    "persist": {"type": "boolean", "default": True},
                },
                "required": ["title", "sources"],
            },
            handler=lambda args: generate_notebooklm_studio(
                title=args.get("title", "LMDpro Notebook"),
                sources=args.get("sources") or [],
                persist=bool(args.get("persist", True)),
                db=self.db,
                router=self.router,
            ),
        )
        self.register_tool(
            name="notebooklm_ask",
            description="Ask a question strictly grounded in provided notebook sources with inline [S#] citations.",
            input_schema={
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "sources": {"type": "array", "items": {"type": "object"}},
                },
                "required": ["question", "sources"],
            },
            handler=lambda args: ask_notebook(args.get("question", ""), args.get("sources") or [], router=self.router),
        )
        self.register_tool(
            name="generate_video_explainer",
            description="Generate a multi-scene Video Explainer Storyboard JSON and synchronized WebVTT (.vtt) captions from any educational content.",
            input_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "source_text": {"type": "string"},
                    "target_seconds": {"type": "integer", "default": 45},
                },
                "required": ["title", "source_text"],
            },
            handler=lambda args: generate_video_storyboard(
                title=args.get("title", "LMDpro Explainer"),
                source_text=args.get("source_text", ""),
                target_seconds=int(args.get("target_seconds", 45)),
                router=self.router,
            ),
        )
        self.register_tool(
            name="render_explainer_video",
            description="Render a real 1280x720 H.264 MP4 explainer video + WebVTT captions using Pillow and ffmpeg.",
            input_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "source_text": {"type": "string"},
                    "output_mp4": {"type": "string"},
                    "target_seconds": {"type": "integer", "default": 30},
                },
                "required": ["title", "source_text", "output_mp4"],
            },
            handler=lambda args: render_explainer_mp4(
                generate_video_storyboard(
                    title=args["title"],
                    source_text=args["source_text"],
                    target_seconds=int(args.get("target_seconds", 30)),
                    router=self.router,
                ),
                output_mp4_path=args["output_mp4"],
            ),
        )
        # Hardened Isolated Sandbox Server Tools
        self.register_tool(
            name="sandbox_status",
            description="Inspect LMDpro's isolated execution sandbox policy, allowed stdlib modules, resource caps, and remote container status.",
            input_schema={"type": "object", "properties": {}},
            handler=lambda _args: sandbox_status(),
        )
        self.register_tool(
            name="sandbox_execute_python",
            description="Execute untrusted Python code inside LMDpro's AST-checked, secret-free, resource-limited isolated sandbox subprocess.",
            input_schema={
                "type": "object",
                "properties": {
                    "code": {"type": "string"},
                    "timeout_sec": {"type": "number", "default": 5.0},
                    "memory_mb": {"type": "integer", "default": 128},
                },
                "required": ["code"],
            },
            handler=lambda args: execute_python_sandboxed(
                code=args.get("code", ""),
                timeout_sec=float(args.get("timeout_sec", 5.0)),
                memory_mb=int(args.get("memory_mb", 128)),
            ),
        )
        # Google Colab CLI / MCP / API Integration Tools
        self.register_tool(
            name="colab_status",
            description="Inspect Google Colab integration readiness, GPU hint, and Open-in-Colab base URL.",
            input_schema={"type": "object", "properties": {}},
            handler=lambda _args: colab_status(),
        )
        self.register_tool(
            name="colab_generate_notebook",
            description="Generate a valid Jupyter/Google Colab (.ipynb, nbformat 4.5) interactive lab notebook with concept cells, Gradient Descent explorer, and self-check assertions.",
            input_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "source_text": {"type": "string"},
                    "output_path": {"type": "string"},
                },
                "required": ["title", "source_text"],
            },
            handler=lambda args: generate_colab_notebook(
                title=args.get("title", "LMDpro Colab Lab"),
                source_text=args.get("source_text", ""),
                output_path=args.get("output_path"),
                router=self.router,
            ),
        )

    def execute_tool(self, tool_name: str, args: Dict[str, Any]) -> str:
        if tool_name not in self.tools:
            return json.dumps({"error": f"Tool '{tool_name}' not registered in MCP catalog."}, indent=2)
        try:
            return json.dumps(self.tools[tool_name]["handler"](args), indent=2, ensure_ascii=False)
        except Exception as exc:
            return json.dumps({"error": str(exc)}, indent=2)

    def handle_jsonrpc(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        req_id = request.get("id")
        method = request.get("method", "")
        params = request.get("params") or {}

        if method == "notifications/initialized":
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": self.PROTOCOL_VERSION,
                    "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                    "serverInfo": {"name": "lmdpro-mcp", "version": __version__},
                },
            }

        if method == "tools/list":
            tools_list: List[Dict[str, Any]] = [
                {
                    "name": t["name"],
                    "description": t["description"],
                    "inputSchema": t["inputSchema"],
                }
                for t in self.tools.values()
            ]
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools_list}}

        if method == "tools/call":
            tool_name = params.get("name", "")
            arguments = params.get("arguments") or {}
            if tool_name not in self.tools:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": f"Unknown tool: {tool_name}"},
                }
            try:
                result = self.tools[tool_name]["handler"](arguments)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [
                            {"type": "text", "text": json.dumps(result, indent=2, ensure_ascii=False)}
                        ],
                        "isError": bool(isinstance(result, dict) and "error" in result),
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                        "isError": True,
                    },
                }

        if method == "resources/list":
            skills = list_skills()
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "resources": [
                        {
                            "uri": f"lmdpro://skills/{s['name']}",
                            "name": s["name"],
                            "description": s["description"],
                            "mimeType": "text/markdown",
                        }
                        for s in skills
                    ]
                },
            }

        if method == "resources/read":
            uri = params.get("uri", "")
            if uri.startswith("lmdpro://skills/"):
                name = uri.split("lmdpro://skills/", 1)[1]
                skill = get_skill(name)
                if skill:
                    return {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "contents": [
                                {"uri": uri, "mimeType": "text/markdown", "text": skill["raw"]}
                            ]
                        },
                    }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32002, "message": f"Resource not found: {uri}"},
            }

        if method == "prompts/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "prompts": [
                        {
                            "name": "build_tiered_course",
                            "description": "Design a Coursera/edX/MS Learn-aligned Levels 1–5 course from source content.",
                            "arguments": [
                                {"name": "topic", "required": True},
                                {"name": "major", "required": False},
                            ],
                        }
                    ]
                },
            }

        if method == "prompts/get":
            name = params.get("name", "")
            pargs = params.get("arguments") or {}
            if name == "build_tiered_course":
                topic = pargs.get("topic", "Autonomous AI Systems")
                major = pargs.get("major", "AI & Data Science")
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "messages": [
                            {
                                "role": "user",
                                "content": {
                                    "type": "text",
                                    "text": (
                                        f"Use LMDpro's agentic_automate tool to transform '{topic}' into a complete "
                                        f"Levels 1–5 tiered curriculum in {major}, complete with Bloom's-mapped "
                                        "assessments, grading rubric, Mermaid diagram, and micro-credential badges."
                                    ),
                                },
                            }
                        ]
                    },
                }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown prompt: {name}"},
            }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def serve_stdio(self) -> None:
        """Run the MCP JSON-RPC 2.0 server over stdin/stdout."""
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError as exc:
                err = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
                sys.stdout.write(json.dumps(err) + "\n")
                sys.stdout.flush()
                continue
            resp = self.handle_jsonrpc(req)
            if resp is not None:
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()


if __name__ == "__main__":
    LMDproMCPServer().serve_stdio()

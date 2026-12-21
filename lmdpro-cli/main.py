"""LMDpro Open-Source CLI (`lmdpro`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from lmdpro_engine import __version__
from mcp_server.server import LMDproMCPServer
from sdk.client import LMDproClient


def _read_source(file_path: Optional[str], text: Optional[str]) -> str:
    if file_path:
        return Path(file_path).read_text(encoding="utf-8")
    if text:
        return text
    if not sys.stdin.isatty():
        return sys.stdin.read()
    raise SystemExit("Provide --file, --text, or pipe content via stdin.")


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="lmdpro",
        description="LMDpro Open-Source eLearning CLI, MCP Server, SDK & Agentic Automation Tool",
    )
    parser.add_argument("--version", action="version", version=f"lmdpro {__version__}")
    parser.add_argument("--api-url", default=None, help="Optional LMDpro REST API URL (defaults to local engine)")
    parser.add_argument("--api-key", default=None, help="Optional API bearer token (or LMDPRO_API_KEY env var)")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Inspect free AI providers, skills, and Odoo connector status")

    p_analyze = sub.add_parser("analyze", help="Analyze source markdown for Bloom alignment & academic tier")
    p_analyze.add_argument("--file", "-f")
    p_analyze.add_argument("--text", "-t")

    p_curr = sub.add_parser("curriculum", help="Generate a Levels 1–5 tiered academic curriculum")
    p_curr.add_argument("--file", "-f")
    p_curr.add_argument("--text", "-t")
    p_curr.add_argument("--level", default="all-tiers")
    p_curr.add_argument("--major", default="AI & Data Science")

    p_quiz = sub.add_parser("quiz", help="Generate a Bloom-mapped quiz & grading rubric")
    p_quiz.add_argument("--file", "-f")
    p_quiz.add_argument("--text", "-t")
    p_quiz.add_argument("--count", type=int, default=5)

    p_diag = sub.add_parser("diagram", help="Generate a Mermaid explainer diagram")
    p_diag.add_argument("--topic", required=True)
    p_diag.add_argument("--type", choices=["learning_path", "concept_map", "sequence"], default="learning_path")

    p_path = sub.add_parser("path", help="Generate a role-based skill path with XP & badges")
    p_path.add_argument("--role", required=True)
    p_path.add_argument("--start-level", type=int, default=1)

    p_auto = sub.add_parser("automate", help="Run full autonomous eLearning generation pipeline + QA audit")
    p_auto.add_argument("--file", "-f")
    p_auto.add_argument("--text", "-t")
    p_auto.add_argument("--major", default="AI & Data Science")
    p_auto.add_argument("--goal", default="Build a complete tiered course package")

    p_skills = sub.add_parser("skills", help="List or inspect skills.sh-compatible Agent Skills")
    p_skills.add_argument("--show", default=None, help="Display full SKILL.md for a skill name")

    sub.add_parser("serve-mcp", help="Run the MCP JSON-RPC 2.0 server over stdio")

    p_api = sub.add_parser("serve-api", help="Run the FastAPI Open-Source REST & MCP-HTTP server")
    p_api.add_argument("--host", default="0.0.0.0")
    p_api.add_argument("--port", type=int, default=8080)

    p_odoo = sub.add_parser("odoo-list", help="List courses from a configured Odoo 19 instance")
    p_odoo.add_argument("--all", action="store_true", help="Include unpublished courses")

    sub.add_parser("db-stats", help="Show live open-source database stats (SQLite / PostgreSQL)")
    sub.add_parser("db-sync", help="Sync live Odoo 19 courses & skills.sh skills into the open-source database")
    p_dbs = sub.add_parser("db-search", help="Search courses stored in the open-source database")
    p_dbs.add_argument("--query", "-q", required=True)
    sub.add_parser("connectors", help="Inspect all mcpservers.org-aligned connectors")
    p_res = sub.add_parser("research-lms", help="Autonomously index & research the 20 preset open-source LMS platforms")
    p_res.add_argument("--live", action="store_true", help="Attempt live HTTP crawl of each preset homepage")
    p_res.add_argument("--limit", type=int, default=20)
    p_blog = sub.add_parser("export-blog", help="Export SEO-optimized blog post JSON packages from the open-source DB")
    p_blog.add_argument("--limit", type=int, default=60)
    p_nblm = sub.add_parser("notebooklm", help="Generate a NotebookLM-style Studio Pack (Nashmi & Petra dialogue, FAQ, Glossary)")
    p_nblm.add_argument("--title", required=True)
    p_nblm.add_argument("--file", "-f")
    p_nblm.add_argument("--text", "-t")
    p_vid = sub.add_parser("video-render", help="Render a real 1280x720 MP4 explainer video + WebVTT captions with ffmpeg")
    p_vid.add_argument("--title", required=True)
    p_vid.add_argument("--file", "-f")
    p_vid.add_argument("--text", "-t")
    p_vid.add_argument("--out", default="exports/lmdpro_explainer.mp4")
    p_vid.add_argument("--seconds", type=int, default=30)
    sub.add_parser("sandbox-status", help="Inspect isolated sandbox policy and limits")
    p_sbx = sub.add_parser("sandbox-run", help="Run Python code inside the hardened isolated sandbox")
    p_sbx.add_argument("--code", "-c", required=True)
    p_sbx.add_argument("--timeout", type=float, default=5.0)
    sub.add_parser("colab-status", help="Inspect Google Colab integration readiness & badge URL")
    p_col = sub.add_parser("colab-notebook", help="Generate a runnable Google Colab .ipynb interactive lab")
    p_col.add_argument("--title", required=True)
    p_col.add_argument("--file", "-f")
    p_col.add_argument("--text", "-t")
    p_col.add_argument("--out", default="exports/colab/lmdpro_ai_agents_lab.ipynb")

    args = parser.parse_args(argv)
    client = LMDproClient(api_key=args.api_key, base_url=args.api_url)

    if args.command == "doctor":
        data = client.provider_status()
        data["skills"] = [s["name"] for s in client.list_skills()]
        print(json.dumps(data, indent=2))
        return 0
    if args.command == "analyze":
        print(json.dumps(client.analyze(_read_source(args.file, args.text)), indent=2, ensure_ascii=False))
        return 0
    if args.command == "curriculum":
        print(json.dumps(client.build_curriculum(_read_source(args.file, args.text), args.level, args.major), indent=2, ensure_ascii=False))
        return 0
    if args.command == "quiz":
        print(json.dumps(client.build_assessment(_read_source(args.file, args.text), args.count), indent=2, ensure_ascii=False))
        return 0
    if args.command == "diagram":
        print(json.dumps(client.build_diagram(args.topic, args.type), indent=2, ensure_ascii=False))
        return 0
    if args.command == "path":
        print(json.dumps(client.build_skill_path(args.role, args.start_level), indent=2, ensure_ascii=False))
        return 0
    if args.command == "automate":
        print(json.dumps(client.automate(_read_source(args.file, args.text), args.major, args.goal), indent=2, ensure_ascii=False))
        return 0
    if args.command == "skills":
        if args.show:
            s = client.get_skill(args.show)
            if not s:
                print(json.dumps({"error": f"Skill '{args.show}' not found"}))
                return 1
            print(s["raw"])
        else:
            print(json.dumps({"skills": client.list_skills()}, indent=2))
        return 0
    if args.command == "serve-mcp":
        LMDproMCPServer().serve_stdio()
        return 0
    if args.command == "serve-api":
        import uvicorn
        uvicorn.run("api.app:app", host=args.host, port=args.port)
        return 0
    if args.command == "odoo-list":
        print(json.dumps(client.odoo.list_courses(published_only=not args.all), indent=2, ensure_ascii=False))
        return 0
    if args.command == "db-stats":
        print(json.dumps(client.db_stats(), indent=2))
        return 0
    if args.command == "db-sync":
        print(json.dumps(client.sync_odoo_to_db(), indent=2))
        return 0
    if args.command == "db-search":
        print(json.dumps(client.db_search(args.query), indent=2, ensure_ascii=False))
        return 0
    if args.command == "connectors":
        from lmdpro_engine.connectors import connector_registry_status
        print(json.dumps(connector_registry_status(client.db_stats(), client.odoo.configured, client.router.available_providers()), indent=2))
        return 0
    if args.command == "research-lms":
        from lmdpro_engine.deep_crawler import run_autonomous_lms_research
        print(json.dumps(run_autonomous_lms_research(db=client.db, router=client.router, live_crawl=args.live, limit=args.limit), indent=2, ensure_ascii=False))
        return 0
    if args.command == "export-blog":
        from lmdpro_engine.blog_engine import export_blog_catalog_from_db
        print(json.dumps(export_blog_catalog_from_db(db=client.db, limit=args.limit), indent=2, ensure_ascii=False))
        return 0
    if args.command == "notebooklm":
        from lmdpro_engine.notebooklm_studio import generate_notebooklm_studio
        content = _read_source(args.file, args.text)
        print(json.dumps(generate_notebooklm_studio(args.title, [{"title": args.title, "content": content}], db=client.db, router=client.router), indent=2, ensure_ascii=False))
        return 0
    if args.command == "video-render":
        from lmdpro_engine.video_explainer import generate_video_storyboard, render_explainer_mp4
        content = _read_source(args.file, args.text)
        sb = generate_video_storyboard(args.title, content, target_seconds=args.seconds, router=client.router)
        vtt = args.out.rsplit(".", 1)[0] + ".vtt"
        print(json.dumps(render_explainer_mp4(sb, output_mp4_path=args.out, vtt_output_path=vtt), indent=2))
        return 0
    if args.command == "sandbox-status":
        from lmdpro_engine.sandbox import sandbox_status
        print(json.dumps(sandbox_status(), indent=2))
        return 0
    if args.command == "sandbox-run":
        from lmdpro_engine.sandbox import execute_python_sandboxed
        print(json.dumps(execute_python_sandboxed(args.code, timeout_sec=args.timeout), indent=2))
        return 0
    if args.command == "colab-status":
        from lmdpro_engine.colab_connector import colab_status
        print(json.dumps(colab_status(), indent=2))
        return 0
    if args.command == "colab-notebook":
        from lmdpro_engine.colab_connector import generate_colab_notebook
        content = _read_source(args.file, args.text)
        res = generate_colab_notebook(args.title, content, github_path=args.out, output_path=args.out, router=client.router)
        res.pop("notebook", None)
        print(json.dumps(res, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Google Colab CLI, MCP & API Integration Engine for LMDpro.

Aligned with official Google Colab Release Notes
(https://colab.research.google.com/notebooks/relnotes.ipynb):
- Official Hosted Colab MCP endpoint: https://colaboratory.googleapis.com/mcp
- Official Colab CLI (`google-colab-cli`) & VS Code / Open VSX IDE integration
- In-notebook `google.colab.ai`, `google.colab.userdata` (Secrets), and `google.colab.drive`
- Valid Jupyter nbformat 4.5 (.ipynb) interactive labs (Brilliant.org active-learning style)
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .pedagogy import analyze_source_material, extract_key_concepts
from .providers import FreeAgenticAIRouter

COLAB_RELNOTES_URL = "https://colab.research.google.com/notebooks/relnotes.ipynb"
COLAB_HOSTED_MCP_URL = "https://colaboratory.googleapis.com/mcp"
COLAB_CLI_PACKAGE = "google-colab-cli"


def colab_status() -> Dict[str, Any]:
    """Return Google Colab integration readiness aligned with official release notes."""
    in_colab = bool(os.getenv("COLAB_RELEASE_TAG") or os.getenv("COLAB_GPU"))
    has_colab_pkg = importlib.util.find_spec("google.colab") is not None
    github_repo = os.getenv("LMDPRO_GITHUB_REPO", "shadilytn/lmdpro-mcp")
    branch = os.getenv("LMDPRO_GITHUB_BRANCH", "main")
    return {
        "status": "ok",
        "release_notes_url": COLAB_RELNOTES_URL,
        "running_inside_colab": in_colab,
        "google_colab_module_available": has_colab_pkg,
        "colab_release_tag": os.getenv("COLAB_RELEASE_TAG") or None,
        "gpu_hint": os.getenv("COLAB_GPU") or "CPU / runtime-detected",
        "official_hosted_mcp": COLAB_HOSTED_MCP_URL,
        "official_cli_package": COLAB_CLI_PACKAGE,
        "ide_integrations": ["VS Code", "Cursor", "Windsurf", "Antigravity (Open VSX)"],
        "python_helpers": ["google.colab.ai", "google.colab.userdata", "google.colab.drive"],
        "github_repo": github_repo,
        "branch": branch,
        "colab_base_url": f"https://colab.research.google.com/github/{github_repo}/blob/{branch}/",
        "nbformat_version": "4.5",
        "supported_interfaces": ["cli", "mcp", "hosted-mcp", "fastapi", "python-sdk", "ts-sdk"],
    }


def _md_cell(text: str) -> Dict[str, Any]:
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(keepends=True)}


def _code_cell(code: str) -> Dict[str, Any]:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": code.splitlines(keepends=True),
    }


def generate_colab_notebook(
    title: str,
    source_text: str,
    github_path: str = "exports/colab/lmdpro_ai_agents_lab.ipynb",
    output_path: Optional[str | Path] = None,
    router: Optional[FreeAgenticAIRouter] = None,
) -> Dict[str, Any]:
    """Build a valid nbformat 4.5 Colab notebook using `userdata`, `google.colab.ai`, and active labs."""
    _ = router
    analysis = analyze_source_material(source_text)
    concepts = extract_key_concepts(source_text, limit=6) or ["vectors", "probability", "gradient", "tokens"]
    headings = analysis["detected_sections"][:3]
    repo = os.getenv("LMDPRO_GITHUB_REPO", "shadilytn/lmdpro-mcp")
    branch = os.getenv("LMDPRO_GITHUB_BRANCH", "main")
    colab_url = f"https://colab.research.google.com/github/{repo}/blob/{branch}/{github_path.lstrip('/')}"

    cells: List[Dict[str, Any]] = [
        _md_cell(
            f"# {title}\n\n"
            f"[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({colab_url})\n\n"
            f"**LMDpro Interactive Lab** · Level {analysis['metrics']['recommended_tier']} · "
            f"Est. Study: ~{analysis['metrics']['estimated_reading_minutes']} min · "
            f"Bloom Focus: `{', '.join(analysis['bloom_alignment']['primary_levels'][:2])}`\n\n"
            "Aligned with [Google Colab Release Notes](https://colab.research.google.com/notebooks/relnotes.ipynb): "
            "uses `google.colab.userdata` for Secrets, optional `google.colab.ai` tutoring, and hosted MCP compatibility (`https://colaboratory.googleapis.com/mcp`)."
        ),
        _md_cell(
            "## 1. Secure Setup & Colab Secrets (`google.colab.userdata`)\n\n"
            "Never hardcode API keys in notebooks. Store optional keys (`OPENROUTER_API_KEY`, `GROQ_API_KEY`, `ODOO_API_KEY`) in Colab's **Secrets** panel (key icon in the left sidebar)."
        ),
        _code_cell(
            "import os, sys, json\n\n"
            "def load_secret(name: str) -> str:\n"
            "    try:\n"
            "        from google.colab import userdata\n"
            "        val = userdata.get(name)\n"
            "        if val:\n"
            "            os.environ[name] = val\n"
            "            return val\n"
            "    except Exception:\n"
            "        pass\n"
            "    return os.getenv(name, '')\n\n"
            "status = {k: bool(load_secret(k)) for k in ['OPENROUTER_API_KEY', 'GROQ_API_KEY', 'GEMINI_API_KEY', 'ODOO_API_KEY']}\n"
            "print('Python:', sys.version.split()[0], '| Secrets loaded:', status)\n"
        ),
        _md_cell(
            "## 2. Optional In-Notebook AI Tutor (`google.colab.ai`)\n\n"
            f"**Key concepts in this lab:** {', '.join(f'`{c}`' for c in concepts[:5])}\n\n"
            + (f"**Detected outline:** " + " → ".join(headings) + "\n\n" if headings else "")
            + "Run this cell inside Google Colab to ask the built-in `google.colab.ai` tutor for an intuitive analogy (safely skips outside Colab)."
        ),
        _code_cell(
            f"prompt = 'Give a clear 3-sentence intuition analogy for: {title} focusing on {', '.join(concepts[:3])}.'\n"
            "try:\n"
            "    from google.colab import ai\n"
            "    print(ai.generate_text(prompt))\n"
            "except Exception as exc:\n"
            "    print('google.colab.ai unavailable in this runtime (expected outside Colab):', exc)\n"
        ),
        _md_cell(
            "## 3. Interactive Visual Intuition — Gradient Descent Step Explorer\n\n"
            "Experiment with `learning_rate` below on $L(x) = (x - 3)^2$. Compare smooth convergence (`0.2`) vs. overshoot divergence (`1.2`)."
        ),
        _code_cell(
            "def loss(x): return (x - 3.0) ** 2\n"
            "def grad(x): return 2.0 * (x - 3.0)\n\n"
            "def run_gd(start_x=-5.0, learning_rate=0.2, steps=10):\n"
            "    x, hist = start_x, []\n"
            "    for s in range(steps):\n"
            "        hist.append((s, round(x, 4), round(loss(x), 4)))\n"
            "        x -= learning_rate * grad(x)\n"
            "    return hist\n\n"
            "for step, x_val, l_val in run_gd(learning_rate=0.2, steps=8):\n"
            "    print(f'step={step:2d}  x={x_val:8.4f}  loss={l_val:8.4f}')\n"
        ),
        _md_cell("## 4. Instant Self-Check Checkpoint (+50 XP)"),
        _code_cell(
            "test_hist = run_gd(start_x=-5.0, learning_rate=1.2, steps=6)\n"
            "assert test_hist[-1][2] > test_hist[0][2], 'At lr=1.2 quadratic GD must overshoot and diverge!'\n"
            "print('CHECKPOINT PASSED! (+50 XP) — Overshooting demonstrated cleanly.')\n"
        ),
        _md_cell(
            "## 5. LMDpro Ecosystem & Hosted Colab MCP\n\n"
            "- **Hosted Colab MCP:** `https://colaboratory.googleapis.com/mcp`\n"
            "- **Colab CLI:** `google-colab-cli` (VS Code, Cursor, Windsurf, Antigravity via Open VSX)\n"
            "- **Interactive Lab:** https://www.lmdpro.app/lab\n"
            "- **61 Courses:** https://www.lmdpro.app/slides · **60 Blog Guides:** https://www.lmdpro.app/blog · **Docs:** https://www.lmdpro.app/docs\n"
        ),
    ]

    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.12"},
            "colab": {"name": re.sub(r"[^A-Za-z0-9._-]+", "_", title)[:48] + ".ipynb", "provenance": []},
        },
        "cells": cells,
    }

    saved_path = None
    if output_path:
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(notebook, indent=2, ensure_ascii=False), encoding="utf-8")
        saved_path = str(p)

    return {
        "status": "success",
        "title": title,
        "nbformat": "4.5",
        "cell_count": len(cells),
        "official_hosted_mcp": COLAB_HOSTED_MCP_URL,
        "open_in_colab_url": colab_url,
        "output_path": saved_path,
        "notebook": notebook,
    }

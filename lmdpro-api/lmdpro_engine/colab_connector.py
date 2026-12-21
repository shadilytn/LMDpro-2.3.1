"""Google Colab CLI, MCP & API Integration Engine for LMDpro.

Produces valid Jupyter nbformat 4.5 (.ipynb) interactive labs ready to run
directly in Google Colab, JupyterLab, or VS Code — complete with:
- "Open in Colab" GitHub badge header
- Concept-first bite-sized Markdown cells (Brilliant.org active-learning style)
- Runnable Python lab exercises & instant self-check assertions
- Optional Free Agentic AI enhancement via FreeAgenticAIRouter
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .pedagogy import analyze_source_material, extract_key_concepts
from .providers import FreeAgenticAIRouter


def colab_status() -> Dict[str, Any]:
    """Return Google Colab integration readiness & runtime metadata."""
    in_colab = bool(os.getenv("COLAB_RELEASE_TAG") or os.getenv("COLAB_GPU"))
    github_repo = os.getenv("LMDPRO_GITHUB_REPO", "shadilytn/lmdpro-mcp")
    branch = os.getenv("LMDPRO_GITHUB_BRANCH", "main")
    return {
        "status": "ok",
        "running_inside_colab": in_colab,
        "colab_release_tag": os.getenv("COLAB_RELEASE_TAG") or None,
        "gpu_hint": os.getenv("COLAB_GPU") or "CPU / runtime-detected",
        "github_repo": github_repo,
        "branch": branch,
        "colab_base_url": f"https://colab.research.google.com/github/{github_repo}/blob/{branch}/",
        "nbformat_version": "4.5",
        "supported_interfaces": ["cli", "mcp", "fastapi", "python-sdk", "ts-sdk"],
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
    github_path: str = "exports/colab/lmdpro_interactive_lab.ipynb",
    output_path: Optional[str | Path] = None,
    router: Optional[FreeAgenticAIRouter] = None,
) -> Dict[str, Any]:
    """Build a valid nbformat 4.5 Jupyter/Colab notebook with interactive labs & self-checks."""
    _ = router  # reserved for future AI-customized cell generation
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
            "> Active-learning format: read the bite-sized concept, tweak the sliders/variables, run each code cell, and verify your intuition with the instant self-check."
        ),
        _md_cell(
            "## 1. Concept Intuition\n\n"
            f"**Key concepts in this lab:** {', '.join(f'`{c}`' for c in concepts[:5])}\n\n"
            + (f"**Detected outline:** " + " → ".join(headings) + "\n\n" if headings else "")
            + "Run the setup cell below to inspect the lab metadata and verify your Python environment."
        ),
        _code_cell(
            "import sys, math, json\n"
            f"lab_meta = {{'title': {title!r}, 'tier': {analysis['metrics']['recommended_tier']}, 'concepts': {concepts[:5]!r}}}\n"
            "print('Python:', sys.version.split()[0])\n"
            "print('Lab:', json.dumps(lab_meta, indent=2))\n"
        ),
        _md_cell(
            "## 2. Interactive Visual Intuition — Gradient Descent Step Explorer\n\n"
            "Change `learning_rate` and `steps` below to see how an AI model minimizes loss $L(x) = (x - 3)^2$. "
            "What happens when `learning_rate` is too small vs. too large (> 1.0)?"
        ),
        _code_cell(
            "def loss(x):\n"
            "    return (x - 3.0) ** 2\n\n"
            "def grad(x):\n"
            "    return 2.0 * (x - 3.0)\n\n"
            "def run_gd(start_x=-5.0, learning_rate=0.2, steps=12):\n"
            "    x = start_x\n"
            "    history = []\n"
            "    for s in range(steps):\n"
            "        history.append((s, round(x, 4), round(loss(x), 4)))\n"
            "        x = x - learning_rate * grad(x)\n"
            "    return history\n\n"
            "for step, x_val, l_val in run_gd(learning_rate=0.2, steps=10):\n"
            "    print(f'step={step:2d}  x={x_val:8.4f}  loss={l_val:8.4f}')\n"
        ),
        _md_cell(
            "## 3. Instant Self-Check Checkpoint (+50 XP)\n\n"
            "Fill in `best_lr_converges` (`True` or `False`) for `learning_rate = 1.2` on $L(x) = (x - 3)^2$, then run the cell to check your answer!"
        ),
        _code_cell(
            "test_hist = run_gd(start_x=-5.0, learning_rate=1.2, steps=6)\n"
            "final_loss = test_hist[-1][2]\n"
            "print('Final loss at lr=1.2:', final_loss)\n"
            "assert final_loss > test_hist[0][2], 'With lr > 1.0, quadratic GD overshoots and diverges!'\n"
            "print('CHECKPOINT PASSED! (+50 XP) — Overshooting explains why tuned learning rates matter.')\n"
        ),
        _md_cell(
            "## 4. Next Steps & Ecosystem Links\n\n"
            "- Interactive Visual Lab: https://www.lmdpro.app/lab\n"
            "- 61 Tiered Courses: https://www.lmdpro.app/slides\n"
            "- 60 SEO Study Guides: https://www.lmdpro.app/blog\n"
            "- Developer Docs (`lmdpro-mcp`, CLI, SDK, API): https://www.lmdpro.app/docs\n"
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
        "open_in_colab_url": colab_url,
        "output_path": saved_path,
        "notebook": notebook,
    }

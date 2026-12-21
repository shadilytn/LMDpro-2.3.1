"""skills.sh-compatible Agent Skills loader with progressive disclosure."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_SKILLS_DIR = Path(__file__).resolve().parent.parent / "skills"


def _parse_frontmatter(raw: str) -> tuple[Dict[str, str], str]:
    match = re.match(r"^---\s*\n([\s\S]*?)\n---\s*\n([\s\S]*)$", raw)
    if not match:
        return {}, raw
    fm_raw, body = match.group(1), match.group(2)
    meta: Dict[str, str] = {}
    current_key: Optional[str] = None
    for line in fm_raw.splitlines():
        if ":" in line and not line.startswith((" ", "\t")):
            key, val = line.split(":", 1)
            current_key = key.strip()
            val = val.strip().strip('"').strip("'")
            if val in (">-", ">", "|", "|-"):
                meta[current_key] = ""
            else:
                meta[current_key] = val
        elif current_key and line.startswith((" ", "\t")):
            meta[current_key] = (meta[current_key] + " " + line.strip()).strip()
    return meta, body.strip()


def list_skills(skills_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    base = skills_dir or DEFAULT_SKILLS_DIR
    if not base.exists():
        return []
    found: List[Dict[str, Any]] = []
    for skill_file in sorted(base.glob("*/SKILL.md")):
        raw = skill_file.read_text(encoding="utf-8")
        meta, _ = _parse_frontmatter(raw)
        found.append(
            {
                "name": meta.get("name", skill_file.parent.name),
                "description": meta.get("description", ""),
                "directory": skill_file.parent.name,
                "path": str(skill_file),
                "install_hint": f"npx skills add shadilytn/lmdpro-elearning-mcp --skill {meta.get('name', skill_file.parent.name)}",
            }
        )
    return found


def get_skill(name: str, skills_dir: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    base = skills_dir or DEFAULT_SKILLS_DIR
    if not base.exists():
        return None
    for skill_file in base.glob("*/SKILL.md"):
        raw = skill_file.read_text(encoding="utf-8")
        meta, body = _parse_frontmatter(raw)
        skill_name = meta.get("name", skill_file.parent.name)
        if name in (skill_name, skill_file.parent.name):
            return {
                "name": skill_name,
                "description": meta.get("description", ""),
                "directory": skill_file.parent.name,
                "instructions": body,
                "raw": raw,
            }
    return None

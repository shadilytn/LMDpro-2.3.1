"""External ecosystem connectors aligned with mcpservers.org reference servers.

Includes:
- GitHub REST connector (repo metadata & files; GITHUB_TOKEN optional)
- Web Fetch-to-Markdown connector (clean HTML extraction for educational ingestion)
- Google Drive public folder enumerator
- Unified connector status registry
"""

from __future__ import annotations

import html as htmllib
import os
import re
from typing import Any, Dict, List

import httpx


def inspect_github_repo(owner_repo: str) -> Dict[str, Any]:
    """Fetch public or token-authenticated GitHub repository metadata."""
    clean = owner_repo.strip().strip("/")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "lmdpro-mcp"}
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(f"https://api.github.com/repos/{clean}", headers=headers)
        resp.raise_for_status()
        d = resp.json()
    return {
        "full_name": d.get("full_name"),
        "description": d.get("description"),
        "default_branch": d.get("default_branch"),
        "language": d.get("language"),
        "stars": d.get("stargazers_count"),
        "forks": d.get("forks_count"),
        "topics": d.get("topics", []),
        "html_url": d.get("html_url"),
        "pushed_at": d.get("pushed_at"),
    }


def fetch_web_markdown(url: str, max_chars: int = 8000) -> Dict[str, Any]:
    """Fetch a public web page and convert main content into clean, token-efficient text/markdown."""
    if not url.startswith(("https://", "http://")):
        raise ValueError("URL must start with https:// or http://")
    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        resp = client.get(url, headers={"User-Agent": "lmdpro-mcp/2.5"})
        resp.raise_for_status()
        raw = resp.text
    title_m = re.search(r"<title[^>]*>([\s\S]*?)</title>", raw, re.IGNORECASE)
    title = htmllib.unescape(re.sub(r"\s+", " ", title_m.group(1)).strip()) if title_m else ""
    body = re.sub(r"<(script|style|noscript|svg)[\s\S]*?</\1>", " ", raw, flags=re.IGNORECASE)
    body = re.sub(r"</?(h[1-6]|p|li|br|div|section|article)[^>]*>", "\n", body, flags=re.IGNORECASE)
    body = re.sub(r"<[^>]+>", " ", body)
    body = htmllib.unescape(body)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in body.splitlines()]
    cleaned = "\n".join(ln for ln in lines if ln)
    return {
        "url": str(resp.url),
        "status_code": resp.status_code,
        "title": title,
        "length_chars": len(cleaned),
        "content": cleaned[:max_chars],
    }


def list_public_drive_folder(folder_id: str) -> Dict[str, Any]:
    """List files and subfolders in a publicly shared Google Drive folder."""
    fid = folder_id.strip()
    url = f"https://drive.google.com/embeddedfolderview?id={fid}#list"
    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        resp = client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        raw = resp.text
    entries = re.findall(
        r'id="entry-([^"]+)"[\s\S]*?<a href="([^"]+)"[\s\S]*?<div class="flip-entry-title">([^<]+)</div>',
        raw,
    )
    items: List[Dict[str, str]] = []
    for eid, href, title in entries:
        items.append(
            {
                "id": eid,
                "title": htmllib.unescape(title).strip(),
                "type": "folder" if "drive/folders/" in href else "file",
                "url": href,
            }
        )
    return {"folder_id": fid, "count": len(items), "items": items}


def connector_registry_status(db_stats: Dict[str, Any], odoo_configured: bool, providers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Return unified health/configuration status for all LMDpro MCP connectors."""
    return {
        "status": "ok",
        "directory_standard": "https://mcpservers.org/",
        "connectors": [
            {
                "id": "database",
                "name": f"Open-Source Database ({db_stats['backend']})",
                "configured": True,
                "courses_indexed": db_stats["courses_count"],
                "read_only_sql": True,
            },
            {
                "id": "odoo_19",
                "name": "Odoo 19 Website Slides (JSON-2 API)",
                "configured": odoo_configured,
            },
            {
                "id": "github",
                "name": "GitHub REST Connector",
                "configured": True,
                "authenticated": bool(os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")),
            },
            {
                "id": "web_fetch",
                "name": "Web Fetch to Markdown Connector",
                "configured": True,
            },
            {
                "id": "google_drive",
                "name": "Google Drive Public Folder Connector",
                "configured": True,
            },
            {
                "id": "free_agentic_ai",
                "name": "Free Agentic AI Router",
                "configured": any(p["configured"] for p in providers),
                "providers_available": [p["id"] for p in providers],
            },
        ],
    }

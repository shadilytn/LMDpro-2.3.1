"""Odoo 19+ JSON-2 eLearning connector (configured purely via environment variables)."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import httpx


class OdooELearningConnector:
    """Connects to an Odoo Website Slides (eLearning) instance using JSON-2 bearer authentication."""

    def __init__(
        self,
        odoo_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: float = 25.0,
    ):
        self.odoo_url = (odoo_url or os.getenv("ODOO_URL", "")).rstrip("/")
        self.api_key = api_key or os.getenv("ODOO_API_KEY", "")
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self.odoo_url and self.api_key)

    def _call(self, model: str, method: str, payload: Dict[str, Any]) -> Any:
        if not self.configured:
            raise RuntimeError(
                "Odoo connector not configured. Set ODOO_URL and ODOO_API_KEY environment variables."
            )
        url = f"{self.odoo_url}/json/2/{model}/{method}"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"bearer {self.api_key}",
        }
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()

    def list_courses(self, published_only: bool = True, limit: int = 50) -> List[Dict[str, Any]]:
        domain = [["is_published", "=", True]] if published_only else []
        return self._call(
            "slide.channel",
            "search_read",
            {
                "domain": domain,
                "fields": [
                    "id",
                    "name",
                    "is_published",
                    "total_slides",
                    "total_time",
                    "website_url",
                    "description",
                    "tag_ids",
                ],
                "limit": limit,
            },
        )

    def upsert_article_slide(
        self,
        channel_id: int,
        title: str,
        html_content: str,
        sequence: int = 10,
        completion_time: float = 0.5,
        is_preview: bool = False,
        is_published: bool = True,
    ) -> int:
        existing = self._call(
            "slide.slide",
            "search_read",
            {
                "domain": [["channel_id", "=", channel_id], ["name", "=", title]],
                "fields": ["id"],
                "limit": 1,
            },
        )
        vals = {
            "name": title,
            "channel_id": channel_id,
            "slide_category": "article",
            "is_category": False,
            "is_published": is_published,
            "is_preview": is_preview,
            "sequence": sequence,
            "completion_time": completion_time,
            "html_content": html_content,
        }
        if existing:
            sid = existing[0]["id"]
            self._call("slide.slide", "write", {"ids": [sid], "vals": vals})
            return sid
        return self._call("slide.slide", "create", {"vals_list": [vals]})[0]

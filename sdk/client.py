import requests
from typing import Dict, Any, Optional

class LMDproClient:
    """
    Enhanced Enterprise SDK to interface with LMDpro APIs and orchestrate educational materials production.
    """
    def __init__(self, api_key: str, base_url: str = "https://LMDpro.app/api/v1", custom_headers: Optional[Dict[str, str]] = None):
        self.api_key = api_key
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        if custom_headers:
            self.headers.update(custom_headers)

    def create_course_asset(self, raw_markdown: str, output_format: str = "assessment") -> Dict[str, Any]:
        payload = {
            "content": raw_markdown,
            "format": output_format
        }
        try:
            response = requests.post(f"{self.base_url}/assets/generate", json=payload, headers=self.headers, timeout=15)
            if response.status_code == 200:
                return response.json()
            return {"error": f"API request failed with code {response.status_code}", "detail": response.text}
        except Exception as e:
            return {"error": "Connection error", "detail": str(e)}

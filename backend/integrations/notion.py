"""
Corenexus AI — Notion Integration

Creates pages in Notion databases with workflow results and reports.
"""

import json
import logging
import aiohttp
from typing import Any, Dict, Optional

from backend.config import settings

logger = logging.getLogger(__name__)


class NotionIntegration:
    """Create and update Notion pages with workflow outputs."""

    def __init__(self):
        self._api_key = settings.notion_api_key
        self._database_id = settings.notion_database_id
        self._base_url = "https://api.notion.com/v1"
        self._headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Notion-Version": "2022-06-28",
            "Content-Type": "application/json",
        }

    @property
    def is_configured(self) -> bool:
        return bool(
            self._api_key
            and self._database_id
            and "ntn_" in str(self._api_key)
        )

    async def create_workflow_page(
        self,
        title: str,
        content: str,
        properties: Optional[Dict] = None,
    ) -> Optional[str]:
        """Create a new page in the Notion database."""
        if not self.is_configured:
            logger.info("Notion not configured — skipping page creation")
            return None

        page_data = {
            "parent": {"database_id": self._database_id},
            "properties": {
                "title": {
                    "title": [{"text": {"content": title[:100]}}],
                },
                **(properties or {}),
            },
            "children": [
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": content[:2000]}}],
                    },
                }
            ],
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self._base_url}/pages",
                    headers=self._headers,
                    json=page_data,
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        page_id = data.get("id", "")
                        logger.info(f"Notion page created: {page_id}")
                        return page_id
                    else:
                        error = await response.text()
                        logger.error(f"Notion API error: {response.status} — {error}")
                        return None
        except Exception as e:
            logger.error(f"Notion integration error: {e}")
            return None

    async def save_workflow_result(self, workflow_id: str, result: Dict[str, Any]) -> Optional[str]:
        """Save a complete workflow result to Notion."""
        title = result.get("final_output", {}).get("title", f"Workflow {workflow_id[:8]}")
        output = result.get("final_output", {}).get("outputs", {})

        # Format content
        content_parts = [f"**Workflow ID:** {workflow_id}"]
        content_parts.append(f"**Status:** {result.get('status', 'unknown')}")
        content_parts.append(f"**Execution Time:** {result.get('execution_time', 0)}s")
        content_parts.append(f"**Agents Used:** {', '.join(output.keys())}")

        # Add agent outputs
        for agent_name, agent_output in output.items():
            if isinstance(agent_output, dict):
                summary = agent_output.get("summary", agent_output.get("content", str(agent_output)[:500]))
                content_parts.append(f"\n**{agent_name.title()}:** {summary}")

        return await self.create_workflow_page(
            title=f"Corenexus AI — {title}",
            content="\n".join(content_parts),
            properties={
                "Status": {
                    "select": {"name": result.get("status", "completed").title()},
                },
            },
        )


# Singleton
notion_integration = NotionIntegration()

"""
Corenexus AI — Slack Integration

Sends workflow results and notifications to Slack via webhook.
"""

import json
import logging
import aiohttp
from typing import Dict, Any, Optional

from backend.config import settings

logger = logging.getLogger(__name__)


class SlackIntegration:
    """Send messages to Slack channels via incoming webhook."""

    def __init__(self):
        self._webhook_url = settings.slack_webhook_url

    @property
    def is_configured(self) -> bool:
        return bool(self._webhook_url and "hooks.slack.com" in str(self._webhook_url))

    async def send_message(self, text: str, blocks: Optional[list] = None) -> bool:
        """Send a message to Slack."""
        if not self.is_configured:
            logger.info("Slack not configured — skipping message send")
            return False

        payload = {"text": text}
        if blocks:
            payload["blocks"] = blocks

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self._webhook_url,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    if response.status == 200:
                        logger.info("Message sent to Slack successfully")
                        return True
                    else:
                        logger.error(f"Slack webhook failed: {response.status}")
                        return False
        except Exception as e:
            logger.error(f"Slack integration error: {e}")
            return False

    async def send_workflow_result(self, workflow_id: str, result: Dict[str, Any]):
        """Send a formatted workflow result to Slack."""
        title = result.get("final_output", {}).get("title", "Workflow")
        status = result.get("status", "unknown")
        time_taken = result.get("execution_time", 0)

        blocks = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": "🤖 Corenexus AI — Workflow Complete"},
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Workflow:*\n{title}"},
                    {"type": "mrkdwn", "text": f"*Status:*\n{status}"},
                    {"type": "mrkdwn", "text": f"*Time:*\n{time_taken}s"},
                    {"type": "mrkdwn", "text": f"*Agents Used:*\n{', '.join(result.get('final_output', {}).get('agents_used', []))}"},
                ],
            },
        ]

        await self.send_message(
            f"Corenexus AI workflow '{title}' completed in {time_taken}s",
            blocks=blocks,
        )


# Singleton
slack_integration = SlackIntegration()

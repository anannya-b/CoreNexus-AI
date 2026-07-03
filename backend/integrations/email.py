"""
Corenexus AI — Email Integration

Sends emails via Resend API (free tier).
Used by the Communication Agent to actually send drafted emails.
"""

import json
import logging
import aiohttp
from typing import Any, Dict, Optional, List

from backend.config import settings

logger = logging.getLogger(__name__)


class EmailIntegration:
    """Send emails via Resend API."""

    def __init__(self):
        self._api_key = settings.resend_api_key
        self._base_url = "https://api.resend.com"
        self._from_email = "corenexus-ai@onrender.com"  # Update with verified domain

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key and "re_" in str(self._api_key))

    async def send_email(
        self,
        to: List[str],
        subject: str,
        html_content: str,
        from_email: Optional[str] = None,
        reply_to: Optional[str] = None,
    ) -> Optional[str]:
        """
        Send an email via Resend API.

        Returns the email ID on success, None on failure.
        """
        if not self.is_configured:
            logger.info("Email (Resend) not configured — skipping email send")
            return None

        payload = {
            "from": from_email or self._from_email,
            "to": to,
            "subject": subject,
            "html": html_content,
        }

        if reply_to:
            payload["reply_to"] = reply_to

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self._base_url}/emails",
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as response:
                    if response.status in (200, 201):
                        data = await response.json()
                        email_id = data.get("id", "")
                        logger.info(f"Email sent: {email_id}")
                        return email_id
                    else:
                        error = await response.text()
                        logger.error(f"Resend API error: {response.status} — {error}")
                        return None
        except Exception as e:
            logger.error(f"Email integration error: {e}")
            return None

    async def send_workflow_report(
        self,
        to_email: str,
        workflow_title: str,
        report_html: str,
    ) -> Optional[str]:
        """Send a workflow report as email."""
        return await self.send_email(
            to=[to_email],
            subject=f"Corenexus AI Report: {workflow_title}",
            html_content=report_html,
        )


# Singleton
email_integration = EmailIntegration()

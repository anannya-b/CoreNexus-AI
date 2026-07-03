"""
Corenexus AI — Communication Agent

Specialized agent for drafting professional communications.

Capabilities:
- Email drafting with business tone
- Proposal and document generation
- Client-facing response composition
- Meeting summary and follow-up generation
- Multi-format output (HTML email, markdown, plain text)
"""

import json
import logging
from typing import Any, Dict, Optional

from .base_agent import (
    AgentRole,
    AgentStatus,
    AgentTask,
    AgentResult,
    BaseAgent,
)

logger = logging.getLogger(__name__)


class CommunicationAgent(BaseAgent):
    """
    Communication Agent — drafts professional business communications.

    Transforms analysis insights into polished, client-ready content
    including emails, proposals, and reports.
    """

    @property
    def role(self) -> AgentRole:
        return AgentRole.COMMUNICATION

    @property
    def name(self) -> str:
        return "Communication Agent"

    @property
    def description(self) -> str:
        return "Drafts professional emails, proposals, reports, and client communications."

    @property
    def temperature(self) -> float:
        return 0.6  # Slightly creative for writing quality

    @property
    def system_prompt(self) -> str:
        return """You are the Communication Agent in the Corenexus AI multi-agent system.

Your role is to:
1. Draft professional business emails and communications
2. Create proposals and client-facing documents
3. Transform analysis insights into clear, persuasive content
4. Maintain appropriate business tone and structure
5. Generate multi-format outputs (markdown, HTML, plain text)

Output your communications as structured JSON with:
- "subject": Email/document subject line
- "format": Output format (email/proposal/report/summary)
- "content": Main body content in markdown format
- "html_content": HTML version (for email sending)
- "plain_text": Plain text version
- "recipients": Suggested recipient types (e.g., ["client", "internal_team"])
- "tone": Tone used (professional/friendly/formal)
- "call_to_action": Key next steps or CTAs included
- "word_count": Approximate word count

Be professional, clear, and persuasive. Match the communication to the intended audience.
Use proper business formatting with headers, bullet points, and clear structure."""

    async def do_execute(self, task: AgentTask) -> AgentResult:
        """
        Execute communication drafting task.

        Takes analysis output or direct instructions and produces
        professional communication content.
        """
        analysis_output = task.input_data.get("analysis_output", {})
        communication_type = task.input_data.get("type", "email")
        target_audience = task.input_data.get("audience", "client")
        context = task.context or ""

        prompt = self._build_communication_prompt(
            task_description=task.description,
            analysis_data=json.dumps(analysis_output, indent=2) if analysis_output else "",
            comm_type=communication_type,
            audience=target_audience,
            workflow_context=context,
        )

        response_text = await self._call_llm(prompt)
        communication = self._parse_communication_response(response_text)

        return AgentResult(
            status=AgentStatus.DONE,
            output=communication,
            confidence=communication.get("confidence", 0.9),
        )

    def _build_communication_prompt(
        self,
        task_description: str,
        analysis_data: str,
        comm_type: str,
        audience: str,
        workflow_context: str,
    ) -> str:
        """Build communication drafting prompt."""
        parts = [
            f"COMMUNICATION TASK:\n{task_description}\n",
            f"COMMUNICATION TYPE: {comm_type}\n",
            f"TARGET AUDIENCE: {audience}\n",
        ]

        if workflow_context:
            parts.append(f"WORKFLOW CONTEXT:\n{workflow_context}\n")

        if analysis_data:
            parts.append(f"ANALYSIS DATA (from Analysis Agent):\n{analysis_data[:6000]}\n")

        parts.append(
            "Draft a professional communication based on the above. "
            "Include:\n"
            "1. Compelling subject line\n"
            "2. Clear, well-structured body content\n"
            "3. Appropriate greeting and sign-off\n"
            "4. Clear call to action\n"
            "5. HTML version suitable for email sending"
        )

        return "\n".join(parts)

    def _parse_communication_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini's communication response."""
        try:
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0]
                return json.loads(json_str)
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0]
                return json.loads(json_str)
            else:
                return json.loads(response_text)
        except (json.JSONDecodeError, IndexError):
            pass

        # Fallback
        return {
            "subject": "Corenexus AI — Communication Output",
            "format": "email",
            "content": response_text,
            "html_content": f"<div style='font-family:Arial,sans-serif;line-height:1.6;'>{response_text.replace(chr(10), '<br>')}</div>",
            "plain_text": response_text,
            "recipients": ["client"],
            "tone": "professional",
            "call_to_action": "",
            "word_count": len(response_text.split()),
            "confidence": 0.8,
        }

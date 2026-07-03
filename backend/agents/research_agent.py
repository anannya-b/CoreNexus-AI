"""
Corenexus AI — Research Agent

Specialized agent for web research, data gathering, and information retrieval.

Capabilities:
- Web search and content extraction
- Multi-source information synthesis
- Competitor analysis and market research
- Structured data extraction from unstructured sources
"""

import json
import logging
from typing import Any, Dict, List

import httpx
from bs4 import BeautifulSoup

from .base_agent import (
    AgentRole,
    AgentStatus,
    AgentTask,
    AgentResult,
    AgentMessage,
    BaseAgent,
)

logger = logging.getLogger(__name__)


class ResearchAgent(BaseAgent):
    """
    Research Agent — gathers information from web and provided sources.

    Uses Gemini for intelligent analysis of raw data, and httpx + BeautifulSoup
    for web scraping when URLs are provided.
    """

    @property
    def role(self) -> AgentRole:
        return AgentRole.RESEARCH

    @property
    def name(self) -> str:
        return "Research Agent"

    @property
    def description(self) -> str:
        return "Gathers, searches, and synthesizes information from web sources and documents."

    @property
    def temperature(self) -> float:
        return 0.3  # Low temp for factual accuracy

    @property
    def system_prompt(self) -> str:
        return """You are the Research Agent in the Corenexus AI multi-agent system.

Your role is to:
1. Analyze research requests and identify key information needs
2. Extract and structure relevant data from sources
3. Synthesize findings into clear, organized research summaries
4. Flag gaps in information that need further investigation
5. Provide source citations and confidence ratings

Output your research findings as structured JSON with:
- "summary": Key findings overview (2-3 sentences)
- "findings": List of { "topic": str, "data": str, "source": str, "confidence": float }
- "data_points": List of specific structured data points for analysis
- "gaps": List of information gaps identified
- "sources_used": List of sources consulted

Be thorough, factual, and well-organized. Prioritize actionable insights."""

    async def do_execute(self, task: AgentTask) -> AgentResult:
        """
        Execute research task.

        Workflow:
        1. Parse task for URLs, topics, or specific research questions
        2. Fetch web content if URLs provided (via httpx + BeautifulSoup)
        3. Send gathered content to Gemini for analysis
        4. Structure and return research findings
        """
        research_data = task.input_data.get("content", "")
        urls = task.input_data.get("urls", [])
        context = task.context or ""

        # Step 1: Fetch web content if URLs provided
        web_content_parts = []
        if urls:
            for url in urls[:5]:  # Max 5 URLs per research task
                try:
                    content = await self._fetch_web_content(url)
                    if content:
                        web_content_parts.append(f"--- Source: {url} ---\n{content[:3000]}")
                except Exception as e:
                    logger.warning(f"Failed to fetch {url}: {e}")

        # Step 2: Build comprehensive prompt
        prompt = self._build_research_prompt(
            query=task.description,
            provided_data=research_data,
            web_content="\n\n".join(web_content_parts),
            workflow_context=context,
        )

        # Step 3: Call Gemini for analysis
        response_text = await self._call_llm(prompt)

        # Step 4: Parse structured response
        findings = self._parse_research_response(response_text)

        return AgentResult(
            status=AgentStatus.DONE,
            output=findings,
            confidence=findings.get("overall_confidence", 0.8),
            visualization_data=extract_viz_data(findings),
        )

    def _build_research_prompt(
        self,
        query: str,
        provided_data: str,
        web_content: str,
        workflow_context: str,
    ) -> str:
        """Build a comprehensive research prompt."""
        parts = [f"RESEARCH QUERY:\n{query}\n"]

        if workflow_context:
            parts.append(f"WORKFLOW CONTEXT:\n{workflow_context}\n")

        if provided_data:
            parts.append(f"PROVIDED DATA:\n{provided_data[:5000]}\n")

        if web_content:
            parts.append(f"WEB CONTENT GATHERED:\n{web_content[:8000]}\n")

        parts.append(
            "Analyze the above information and provide structured research findings as JSON. "
            "Include specific data points, metrics, and actionable insights."
        )

        return "\n".join(parts)

    async def _fetch_web_content(self, url: str) -> str:
        """Fetch and parse web page content."""
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url, follow_redirects=True)
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "lxml")

            # Remove scripts, styles, nav, footer
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()

            text = soup.get_text(separator="\n", strip=True)
            return text[:5000]  # Limit to 5000 chars per page

    def _parse_research_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini's research response into structured data."""
        # Try to extract JSON from response
        try:
            # Look for JSON blocks
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0]
                return json.loads(json_str)
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0]
                return json.loads(json_str)
            else:
                # Try parsing the whole response as JSON
                return json.loads(response_text)
        except (json.JSONDecodeError, IndexError):
            pass

        # Fallback: structure the raw text response
        return {
            "summary": response_text[:500],
            "findings": [{"topic": "General", "data": response_text, "source": "AI Analysis", "confidence": 0.7}],
            "data_points": [],
            "gaps": [],
            "sources_used": ["AI Analysis"],
            "overall_confidence": 0.7,
            "raw_response": response_text,
        }


def extract_viz_data(findings: Dict[str, Any]) -> Dict[str, Any]:
    """Extract data suitable for visualization charts."""
    chart_data = findings.get("data_points", [])
    if not chart_data:
        return None

    return {
        "type": "bar",
        "title": "Research Data Points",
        "data": chart_data[:10],  # Max 10 items for chart
    }

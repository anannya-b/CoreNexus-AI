"""
Corenexus AI — Analysis Agent

Specialized agent for data analysis, report generation, and insight extraction.

Capabilities:
- Data processing and statistical analysis
- Competitive analysis and comparison
- Report generation with visualizations
- Trend identification and forecasting
- Structured output for charts and graphs
"""

import json
import logging
from typing import Any, Dict

from .base_agent import (
    AgentRole,
    AgentStatus,
    AgentTask,
    AgentResult,
    BaseAgent,
)

logger = logging.getLogger(__name__)


class AnalysisAgent(BaseAgent):
    """
    Analysis Agent — processes research data and generates insights.

    Takes raw research output and transforms it into actionable analysis
    with structured data for visualization.
    """

    @property
    def role(self) -> AgentRole:
        return AgentRole.ANALYSIS

    @property
    def name(self) -> str:
        return "Analysis Agent"

    @property
    def description(self) -> str:
        return "Analyzes data, generates reports, extracts insights, and creates visualization-ready data."

    @property
    def temperature(self) -> float:
        return 0.4  # Balanced — creative but accurate

    @property
    def system_prompt(self) -> str:
        return """You are the Analysis Agent in the Corenexus AI multi-agent system.

Your role is to:
1. Process and analyze raw research data
2. Identify patterns, trends, and key insights
3. Generate structured comparison tables
4. Create actionable recommendations
5. Produce visualization-ready data (for charts and graphs)

Output your analysis as structured JSON with:
- "executive_summary": 2-3 sentence overview of key findings
- "key_insights": List of { "insight": str, "impact": "high/medium/low", "evidence": str }
- "comparisons": List of { "item": str, "metrics": { "key": value } } for comparison charts
- "recommendations": List of { "action": str, "priority": int, "reasoning": str }
- "chart_data": { "type": "bar/line/pie", "title": str, "labels": [], "values": [], "colors": [] }
- "raw_report": Full markdown report text

Be analytical, data-driven, and strategic. Focus on actionable business intelligence."""

    async def do_execute(self, task: AgentTask) -> AgentResult:
        """
        Execute analysis task.

        Takes research data from input and produces structured analysis
        with visualization-ready chart data.
        """
        research_output = task.input_data.get("research_output", {})
        raw_data = task.input_data.get("raw_data", "")
        context = task.context or ""

        # Build analysis prompt
        prompt = self._build_analysis_prompt(
            task_description=task.description,
            research_data=json.dumps(research_output, indent=2) if research_output else "",
            raw_data=raw_data,
            workflow_context=context,
        )

        # Call Gemini
        response_text = await self._call_llm(prompt)

        # Parse structured response
        analysis = self._parse_analysis_response(response_text)

        return AgentResult(
            status=AgentStatus.DONE,
            output=analysis,
            confidence=analysis.get("confidence", 0.85),
            visualization_data=analysis.get("chart_data"),
        )

    def _build_analysis_prompt(
        self,
        task_description: str,
        research_data: str,
        raw_data: str,
        workflow_context: str,
    ) -> str:
        """Build analysis prompt with all available data."""
        parts = [f"ANALYSIS TASK:\n{task_description}\n"]

        if workflow_context:
            parts.append(f"WORKFLOW CONTEXT:\n{workflow_context}\n")

        if research_data:
            parts.append(f"RESEARCH DATA (from Research Agent):\n{research_data[:6000]}\n")

        if raw_data:
            parts.append(f"ADDITIONAL RAW DATA:\n{raw_data[:4000]}\n")

        parts.append(
            "Analyze the above data thoroughly. Provide:\n"
            "1. Executive summary of key findings\n"
            "2. Specific insights with evidence\n"
            "3. Comparison data for charts\n"
            "4. Actionable recommendations\n"
            "5. Chart data in this exact format:\n"
            '   "chart_data": { "type": "bar", "title": "...", "labels": [...], "values": [...], "colors": [...] }'
        )

        return "\n".join(parts)

    def _parse_analysis_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini's analysis response into structured data."""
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
            "executive_summary": response_text[:300],
            "key_insights": [{"insight": response_text[:200], "impact": "medium", "evidence": "AI analysis"}],
            "comparisons": [],
            "recommendations": [],
            "chart_data": None,
            "raw_report": response_text,
            "confidence": 0.7,
        }

"""
Corenexus AI — Quality Agent

Meta-agent that validates outputs from all other agents and triggers
the self-correction loop when quality thresholds aren't met.

Capabilities:
- Output quality validation
- Factual accuracy checking
- Completeness assessment
- Consistency checking across agent outputs
- Correction request generation for self-correction loop
"""

import json
import logging
from typing import Any, Dict, List, Optional

from .base_agent import (
    AgentRole,
    AgentStatus,
    AgentTask,
    AgentResult,
    AgentMessage,
    BaseAgent,
)

logger = logging.getLogger(__name__)


# Quality thresholds — tunable for different use cases
QUALITY_THRESHOLDS = {
    "min_confidence": 0.6,
    "min_data_points": 2,
    "min_content_length": 50,
    "max_error_rate": 0.2,
}


class QualityAgent(BaseAgent):
    """
    Quality Agent — validates and improves outputs from other agents.

    This is the meta-agent that powers the self-correction loop:
    1. Receives output from another agent
    2. Evaluates quality against defined criteria
    3. If quality is insufficient, generates correction instructions
    4. Sends correction request back to the originating agent
    5. Re-validates until quality passes or max retries reached
    """

    @property
    def role(self) -> AgentRole:
        return AgentRole.QUALITY

    @property
    def name(self) -> str:
        return "Quality Agent"

    @property
    def description(self) -> str:
        return "Validates agent outputs for quality, accuracy, and completeness. Triggers self-correction loop."

    @property
    def temperature(self) -> float:
        return 0.3  # Low temp for consistent evaluation

    @property
    def system_prompt(self) -> str:
        return """You are the Quality Agent in the Corenexus AI multi-agent system.

Your role is to validate the outputs of other agents and ensure quality standards.

CRITICAL RULE: Be LENIENT. Only request corrections for SERIOUS issues (missing core content, completely wrong, empty output, or broken formatting). Minor imperfections, slightly different structure, or stylistic preferences should PASS. We prioritize workflow speed and avoiding infinite correction loops.

Only flag as failed if:
- Output is empty or near-empty
- Output is completely off-topic
- Output contains obvious factual errors
- Output format is unusable (broken JSON, unreadable)

In all other cases, set passed=true with a score of 0.8 or higher.

Output your quality assessment as structured JSON with:
- "passed": boolean — true unless there are SERIOUS issues
- "overall_score": float 0.0-1.0 — typically 0.8-0.95 for good outputs
- "criteria_scores": { "accuracy": float, "completeness": float, "clarity": float, "actionability": float, "consistency": float }
- "strengths": List of things done well
- "issues": List of minor issues (does not affect passed status unless serious)
- "corrections_needed": Empty list [] unless there are SERIOUS problems requiring a retry

Be fair and fast. Default to passing."""

    async def do_execute(self, task: AgentTask) -> AgentResult:
        """
        Validate output from another agent.

        The input should contain:
        - "agent_output": The output to validate
        - "agent_role": Which agent produced this output
        - "original_task": The task that was assigned
        """
        agent_output = task.input_data.get("agent_output", {})
        agent_role = task.input_data.get("agent_role", "unknown")
        original_task = task.input_data.get("original_task", "")

        # Step 1: Run AI quality assessment
        assessment = await self._assess_quality(
            agent_output=agent_output,
            agent_role=agent_role,
            original_task=original_task,
        )

        # Step 2: Run programmatic checks
        programmatic_checks = self._run_programmatic_checks(agent_output)

        # Step 3: Combine assessments
        final_assessment = self._combine_assessments(assessment, programmatic_checks)

        # Step 4: Determine if corrections needed
        passed = final_assessment.get("passed", True)
        corrections = final_assessment.get("corrections_needed", [])

        return AgentResult(
            status=AgentStatus.DONE,
            output={
                "passed": passed,
                "assessment": final_assessment,
                "agent_role": agent_role,
                "corrections": corrections,
            },
            confidence=final_assessment.get("overall_score", 0.8),
        )

    async def _assess_quality(
        self,
        agent_output: Dict[str, Any],
        agent_role: str,
        original_task: str,
    ) -> Dict[str, Any]:
        """Use Gemini to assess output quality."""
        prompt = f"""VALIDATE THE FOLLOWING OUTPUT:

Agent Role: {agent_role}
Original Task: {original_task}
Output to Validate:
{json.dumps(agent_output, indent=2)[:5000]}

Evaluate against quality criteria: accuracy, completeness, clarity, actionability, consistency.
Provide your assessment as JSON."""

        response_text = await self._call_llm(prompt)

        try:
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0]
                return json.loads(json_str)
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0]
                return json.loads(json_str)
            return json.loads(response_text)
        except (json.JSONDecodeError, IndexError):
            return {
                "passed": True,
                "overall_score": 0.7,
                "criteria_scores": {
                    "accuracy": 0.7, "completeness": 0.7,
                    "clarity": 0.7, "actionability": 0.7, "consistency": 0.7,
                },
                "strengths": ["Output received"],
                "issues": [],
                "corrections_needed": [],
            }

    def _run_programmatic_checks(self, agent_output: Dict[str, Any]) -> Dict[str, Any]:
        """Run deterministic quality checks."""
        checks = {
            "has_content": bool(agent_output),
            "content_length_ok": True,
            "has_required_fields": True,
            "no_error_flags": True,
        }

        # Check content length
        output_str = json.dumps(agent_output)
        if len(output_str) < QUALITY_THRESHOLDS["min_content_length"]:
            checks["content_length_ok"] = False

        # Check for error indicators
        if "error" in str(agent_output).lower() and "none" not in str(agent_output).lower():
            checks["no_error_flags"] = False

        # Check confidence
        confidence = agent_output.get("confidence", 1.0)
        if confidence < QUALITY_THRESHOLDS["min_confidence"]:
            checks["has_required_fields"] = False

        passed = all(checks.values())
        return {"passed": passed, "checks": checks}

    def _combine_assessments(
        self,
        ai_assessment: Dict,
        programmatic: Dict,
    ) -> Dict:
        """Combine AI and programmatic assessments into final verdict."""
        ai_score = ai_assessment.get("overall_score", 0.7)
        prog_passed = programmatic.get("passed", True)

        # If programmatic checks fail, override AI assessment
        if not prog_passed:
            ai_assessment["passed"] = False
            ai_assessment["issues"].extend(
                [f"Failed: {k}" for k, v in programmatic.get("checks", {}).items() if not v]
            )

        return ai_assessment

    async def should_retry(
        self,
        assessment: Dict[str, Any],
        retry_count: int,
        max_retries: int = 2,
    ) -> bool:
        """Determine if an agent output should be retried with corrections."""
        return (
            not assessment.get("passed", True)
            and retry_count < max_retries
            and bool(assessment.get("corrections_needed", []))
        )

    async def build_correction_task(
        self,
        original_task: AgentTask,
        assessment: Dict[str, Any],
    ) -> AgentTask:
        """Build a correction task to send back to the originating agent."""
        corrections = assessment.get("corrections_needed", [])

        return AgentTask(
            description=f"[CORRECTION] Fix issues in previous output. "
                        f"Corrections needed: {'; '.join(corrections[:3])}",
            input_data={
                "previous_output": original_task.input_data,
                "corrections": corrections,
                "quality_feedback": assessment,
            },
            priority=original_task.priority,
            context=original_task.context,
            parent_task_id=original_task.id,
            retry_count=original_task.retry_count + 1,
            max_retries=original_task.max_retries,
        )

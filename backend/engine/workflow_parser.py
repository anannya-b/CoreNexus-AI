"""
Corenexus AI — Workflow Parser

Converts natural language workflow descriptions into structured task pipelines
that the Orchestrator can execute using the agent swarm.

This is the key innovation: users describe workflows in plain English,
and the parser breaks them into sequential/parallel agent tasks.

Example:
    Input:  "Research FlowZint's competitors, analyze their pricing, and draft an email"
    Output: [
        { "agent": "research",  "task": "Research FlowZint's competitors...", "order": 1 },
        { "agent": "analysis",  "task": "Analyze competitor pricing data...", "order": 2, "depends_on": 1 },
        { "agent": "communication", "task": "Draft competitive analysis email...", "order": 3, "depends_on": 2 },
    ]
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional

from google import generativeai as genai

from backend.config import settings

logger = logging.getLogger(__name__)

# Agent capability mapping for the parser
AGENT_CAPABILITIES = {
    "research": {
        "keywords": [
            "research", "search", "find", "gather", "collect", "look up",
            "investigate", "explore", "discover", "scrape", "fetch",
        ],
        "description": "Information gathering and research tasks",
    },
    "analysis": {
        "keywords": [
            "analyze", "analysis", "compare", "evaluate", "assess", "process",
            "summarize", "report", "metrics", "data", "statistics", "chart",
            "visualize", "graph", "calculate", "score",
        ],
        "description": "Data analysis and insight generation",
    },
    "communication": {
        "keywords": [
            "draft", "write", "email", "compose", "message", "proposal",
            "document", "report", "letter", "notify", "inform", "send",
            "communicate", "respond",
        ],
        "description": "Drafting communications and documents",
    },
    "code": {
        "keywords": [
            "code", "generate code", "debug", "program", "develop", "build",
            "implement", "script", "function", "api", "algorithm", "test",
            "deploy", "html", "css", "javascript", "python",
        ],
        "description": "Code generation and technical tasks",
    },
    "quality": {
        "keywords": [
            "review", "check", "validate", "verify", "audit", "proofread",
            "quality", "correct", "improve", "refine",
        ],
        "description": "Quality review and validation",
    },
}

# Task linking phrases
SEQUENTIAL_PHRASES = ["and then", "then", "after that", "next", "followed by"]
PARALLEL_PHRASES = ["and", "also", "while", "simultaneously", "in parallel"]


class WorkflowParser:
    """
    Natural Language Workflow Parser.

    Uses a two-phase approach:
    1. **LLM Phase**: Gemini analyzes the natural language and generates a structured plan
    2. **Validation Phase**: Programmatic validation ensures the plan is valid and executable

    This hybrid approach ensures reliability while maintaining flexibility.
    """

    def __init__(self):
        self._model = None
        self._init_model()

    def _init_model(self):
        """Initialize Gemini model for parsing."""
        if not settings.validate_gemini_key():
            return

        genai.configure(api_key=settings.gemini_api_key)
        self._model = genai.GenerativeModel(
            model_name=settings.gemini_model,
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=4096,
                temperature=0.2,  # Low temp for structured output
            ),
        )

    async def parse(self, user_input: str, context: Optional[str] = None) -> Dict[str, Any]:
        """
        Parse natural language workflow description into executable task plan.

        Returns:
            {
                "title": str,
                "description": str,
                "tasks": [
                    {
                        "id": int,
                        "agent": str,  # agent role name
                        "task": str,  # task description for the agent
                        "input_data": dict,  # expected input
                        "depends_on": list[int],  # task IDs this depends on
                        "parallel_group": int,  # tasks in same group run in parallel
                    }
                ],
                "estimated_agents": list[str],  # which agents are involved
                "estimated_time": str,  # rough time estimate
            }
        """
        if self._model:
            result = await self._llm_parse(user_input, context)
        else:
            result = self._heuristic_parse(user_input)

        # Always validate the result
        validated = self._validate_plan(result)
        return validated

    async def _llm_parse(self, user_input: str, context: Optional[str]) -> Dict[str, Any]:
        """Use Gemini to parse the workflow."""
        prompt = self._build_parse_prompt(user_input, context)

        try:
            response = await self._model.generate_content_async(prompt)
            response_text = response.text.strip() if response.text else ""

            # Extract JSON
            return self._extract_plan_json(response_text)
        except Exception as e:
            logger.error(f"LLM parse failed: {e}, falling back to heuristic")
            return self._heuristic_parse(user_input)

    def _build_parse_prompt(self, user_input: str, context: Optional[str]) -> str:
        """Build the workflow parsing prompt."""
        prompt = f"""You are a workflow planner for an AI multi-agent system called Corenexus AI.

The system has these specialized agents:
1. **Research Agent**: Gathers information, searches the web, collects data, investigates topics
2. **Analysis Agent**: Analyzes data, generates insights, creates comparisons, produces reports and charts
3. **Communication Agent**: Drafts emails, proposals, documents, and professional communications
4. **Code Agent**: Generates code, debugs issues, builds technical solutions, creates documentation
5. **Quality Agent**: Validates outputs, checks quality, reviews and improves content

USER WORKFLOW REQUEST:
{user_input}
"""
        if context:
            prompt += f"\nADDITIONAL CONTEXT:\n{context}\n"

        prompt += """
Break this request into a structured execution plan. Rules:
- Each step should be assigned to the most appropriate agent
- Steps that depend on previous steps should have "depends_on" pointing to the task IDs
- Independent steps should be in the same "parallel_group" if they can run simultaneously
- The Quality Agent should always be the final step to validate the output
- Be specific about what each agent should do in its task description

Output ONLY valid JSON in this exact format:
{
    "title": "Workflow Title",
    "description": "Brief description of the overall goal",
    "tasks": [
        {
            "id": 1,
            "agent": "research",
            "task": "Specific task description for this agent",
            "input_data": {},
            "depends_on": [],
            "parallel_group": 1
        }
    ],
    "estimated_agents": ["research", "analysis", "communication"],
    "estimated_time": "~30 seconds"
}"""

        return prompt

    def _extract_plan_json(self, text: str) -> Dict[str, Any]:
        """Extract JSON plan from Gemini response."""
        try:
            if "```json" in text:
                json_str = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                json_str = text.split("```")[1].split("```")[0]
            else:
                json_str = text

            plan = json.loads(json_str)

            if "tasks" in plan:
                return plan
        except (json.JSONDecodeError, IndexError):
            pass

        # Fallback to heuristic
        logger.warning("LLM output parsing failed, using heuristic parser")
        return self._heuristic_parse(text)

    def _heuristic_parse(self, user_input: str) -> Dict[str, Any]:
        """
        Fallback heuristic parser — keyword-based task extraction.

        Used when Gemini is not available or fails to produce valid output.
        """
        tasks = []
        task_id = 1
        lower_input = user_input.lower()

        # Detect sequential groups
        segments = re.split(r'\b(?:and then|then|after that|next|finally)\b', user_input, flags=re.IGNORECASE)

        if len(segments) <= 1:
            # Try "and" separation for parallel tasks
            segments = re.split(r'\b(?:and)\b', user_input, maxsplit=4, flags=re.IGNORECASE)

        for segment in segments:
            segment = segment.strip()
            if not segment:
                continue

            # Find best matching agent
            best_agent = self._detect_agent(segment)

            tasks.append({
                "id": task_id,
                "agent": best_agent,
                "task": segment.strip(),
                "input_data": {},
                "depends_on": [task_id - 1] if task_id > 1 else [],
                "parallel_group": task_id,
            })
            task_id += 1

        # Always add quality check at the end
        tasks.append({
            "id": task_id,
            "agent": "quality",
            "task": "Validate and review all outputs for quality, accuracy, and completeness",
            "input_data": {},
            "depends_on": list(range(1, task_id)),
            "parallel_group": task_id,
        })

        return {
            "title": user_input[:80],
            "description": f"Parsed workflow: {user_input[:200]}",
            "tasks": tasks,
            "estimated_agents": list(set(t["agent"] for t in tasks)),
            "estimated_time": f"~{len(tasks) * 5} seconds",
        }

    def _detect_agent(self, text: str) -> str:
        """Detect which agent should handle a piece of text based on keywords."""
        lower_text = text.lower()
        scores = {}

        for agent_role, config in AGENT_CAPABILITIES.items():
            score = sum(1 for kw in config["keywords"] if kw in lower_text)
            scores[agent_role] = score

        # Return agent with highest score, default to research
        return max(scores, key=scores.get) if max(scores.values()) > 0 else "research"

    def _validate_plan(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and normalize the parsed plan."""
        tasks = plan.get("tasks", [])

        # Ensure all tasks have required fields
        for task in tasks:
            task.setdefault("id", tasks.index(task) + 1)
            task.setdefault("agent", "research")
            task.setdefault("task", "Execute task")
            task.setdefault("input_data", {})
            task.setdefault("depends_on", [])
            task.setdefault("parallel_group", task["id"])

            # Validate agent name
            valid_agents = set(AGENT_CAPABILITIES.keys())
            if task["agent"] not in valid_agents:
                # Try to auto-correct
                corrected = self._detect_agent(task["task"])
                task["agent"] = corrected

        # Ensure quality agent is last if not present
        agent_names = [t["agent"] for t in tasks]
        if "quality" not in agent_names and len(tasks) > 1:
            tasks.append({
                "id": max(t["id"] for t in tasks) + 1,
                "agent": "quality",
                "task": "Validate all outputs for quality, accuracy, and completeness",
                "input_data": {},
                "depends_on": [t["id"] for t in tasks if t["agent"] != "quality"],
                "parallel_group": len(tasks) + 1,
            })

        plan["tasks"] = tasks
        plan.setdefault("title", "Workflow")
        plan.setdefault("description", "")
        plan.setdefault("estimated_agents", list(set(t["agent"] for t in tasks)))
        plan.setdefault("estimated_time", f"~{len(tasks) * 5} seconds")

        return plan


# Singleton instance
workflow_parser = WorkflowParser()

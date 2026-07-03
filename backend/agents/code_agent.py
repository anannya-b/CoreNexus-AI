"""
Corenexus AI — Code Agent

Specialized agent for code generation, debugging, and technical tasks.

Capabilities:
- Code generation in multiple languages
- Code review and debugging
- Technical documentation generation
- API design and implementation
- Code refactoring suggestions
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


class CodeAgent(BaseAgent):
    """
    Code Agent — generates, reviews, and debugs code.

    Handles technical tasks within workflows such as writing code snippets,
    debugging issues, and generating technical documentation.
    """

    @property
    def role(self) -> AgentRole:
        return AgentRole.CODE

    @property
    def name(self) -> str:
        return "Code Agent"

    @property
    def description(self) -> str:
        return "Generates code, debugs issues, reviews code quality, and creates technical documentation."

    @property
    def temperature(self) -> float:
        return 0.2  # Low temp for code accuracy

    @property
    def system_prompt(self) -> str:
        return """You are the Code Agent in the Corenexus AI multi-agent system.

Your role is to:
1. Generate clean, well-documented code in requested languages
2. Debug and fix code issues
3. Review code for best practices and potential problems
4. Create technical documentation and API references
5. Design efficient algorithms and data structures

Output your code work as structured JSON with:
- "language": Programming language used
- "code": The generated/fixed code block
- "explanation": Brief explanation of the code logic
- "file_name": Suggested filename
- "imports": List of required imports/packages
- "dependencies": List of package dependencies to install
- "tests": Optional test code
- "documentation": Generated documentation or comments
- "complexity": Time/space complexity analysis

Write clean, production-quality code with proper error handling, type hints,
and docstrings. Follow language-specific conventions and best practices."""

    async def do_execute(self, task: AgentTask) -> AgentResult:
        """Execute code-related task."""
        code_context = task.input_data.get("code", "")
        language = task.input_data.get("language", "python")
        code_type = task.input_data.get("code_type", "generate")  # generate, debug, review, document
        context = task.context or ""

        prompt = self._build_code_prompt(
            task_description=task.description,
            code_context=code_context,
            language=language,
            code_type=code_type,
            workflow_context=context,
        )

        response_text = await self._call_llm(prompt)
        code_result = self._parse_code_response(response_text)

        return AgentResult(
            status=AgentStatus.DONE,
            output=code_result,
            confidence=code_result.get("confidence", 0.85),
        )

    def _build_code_prompt(
        self,
        task_description: str,
        code_context: str,
        language: str,
        code_type: str,
        workflow_context: str,
    ) -> str:
        """Build code task prompt."""
        parts = [
            f"CODE TASK ({code_type.upper()}):\n{task_description}\n",
            f"LANGUAGE: {language}\n",
            f"CODE TYPE: {code_type}\n",
        ]

        if workflow_context:
            parts.append(f"WORKFLOW CONTEXT:\n{workflow_context}\n")

        if code_context:
            parts.append(f"EXISTING CODE:\n```\n{code_context[:4000]}\n```\n")

        parts.append(
            "Generate the requested code. Include:\n"
            "1. Complete, runnable code with imports\n"
            "2. Clear comments and docstrings\n"
            "3. Error handling\n"
            "4. Brief explanation of approach"
        )

        return "\n".join(parts)

    def _parse_code_response(self, response_text: str) -> Dict[str, Any]:
        """Parse Gemini's code response."""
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

        # Fallback: extract code blocks manually
        code_blocks = []
        in_block = False
        block_content = []
        block_lang = "python"

        for line in response_text.split("\n"):
            if line.strip().startswith("```"):
                if in_block:
                    code_blocks.append({"language": block_lang, "code": "\n".join(block_content)})
                    block_content = []
                    in_block = False
                else:
                    block_lang = line.strip()[3:].strip() or "python"
                    in_block = True
            elif in_block:
                block_content.append(line)

        return {
            "language": code_blocks[0]["language"] if code_blocks else "python",
            "code": code_blocks[0]["code"] if code_blocks else response_text,
            "explanation": response_text[:200],
            "file_name": "generated_code.py",
            "imports": [],
            "dependencies": [],
            "tests": "",
            "documentation": "",
            "complexity": "",
            "confidence": 0.8,
        }

"""
Corenexus AI — Base Agent

Abstract base class for all AI agents in the Corenexus multi-agent system.
Implements the Abstract Factory pattern and Observer pattern for agent lifecycle.

Each agent is a specialized AI worker with:
- Defined role and capabilities
- Input/output schema validation
- Status tracking (idle → thinking → executing → done/error)
- Callback hooks for the orchestrator to observe
"""

import asyncio
import uuid
import time
import logging
from abc import ABC, abstractmethod
from enum import Enum
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Callable, Awaitable

from google import generativeai as genai

from backend.config import settings

logger = logging.getLogger(__name__)


# ─── Enums ────────────────────────────────────────────────────────────────


class AgentRole(str, Enum):
    """Enumeration of all agent roles in the system."""

    RESEARCH = "research"
    ANALYSIS = "analysis"
    COMMUNICATION = "communication"
    CODE = "code"
    QUALITY = "quality"


class AgentStatus(str, Enum):
    """Agent lifecycle states — displayed on the real-time dashboard."""

    IDLE = "idle"
    THINKING = "thinking"
    EXECUTING = "executing"
    WAITING = "waiting"  # waiting for input from another agent
    DONE = "done"
    ERROR = "error"


class TaskPriority(int, Enum):
    """Priority levels for agent tasks."""

    LOW = 1
    NORMAL = 2
    HIGH = 3
    CRITICAL = 4


# ─── Data Classes ────────────────────────────────────────────────────────


@dataclass
class AgentMessage:
    """Standardized message format between agents and the orchestrator."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender: str = ""  # agent role name
    recipient: str = ""  # target agent role or "orchestrator"
    message_type: str = "task_result"  # task_result, correction_request, status_update, error
    content: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    parent_message_id: Optional[str] = None  # for correction chains


@dataclass
class AgentTask:
    """A unit of work assigned to an agent."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: str = ""
    input_data: Dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    context: str = ""  # broader workflow context
    parent_task_id: Optional[str] = None  # for chained tasks
    retry_count: int = 0
    max_retries: int = 2


@dataclass
class AgentResult:
    """Output from an agent after completing a task."""

    task_id: str = ""
    agent_role: str = ""
    status: AgentStatus = AgentStatus.DONE
    output: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0  # 0.0 to 1.0
    execution_time: float = 0.0
    corrections_made: int = 0
    error: Optional[str] = None
    visualization_data: Optional[Dict[str, Any]] = None  # for chart rendering


# ─── Type Aliases ──────────────────────────────────────────────────────────

StatusCallback = Callable[[str, AgentStatus, str], Awaitable[None]]
MessageCallback = Callable[[AgentMessage], Awaitable[None]]


# ─── Base Agent ───────────────────────────────────────────────────────────


class BaseAgent(ABC):
    """
    Abstract base agent implementing the core agent contract.

    Design Patterns Used:
    - **Template Method**: execute() defines the skeleton; subclasses implement do_execute()
    - **Observer**: Agents notify orchestrator of status changes via callbacks
    - **Strategy**: Each agent encapsulates a different AI strategy (research, analysis, etc.)

    Usage:
        class MyAgent(BaseAgent):
            @property
            def role(self) -> AgentRole:
                return AgentRole.RESEARCH

            async def do_execute(self, task: AgentTask) -> AgentResult:
                # ... custom logic ...
                return AgentResult(...)

        agent = MyAgent(status_callback=my_callback)
        result = await agent.execute(task)
    """

    def __init__(
        self,
        status_callback: Optional[StatusCallback] = None,
        message_callback: Optional[MessageCallback] = None,
    ):
        self.id: str = str(uuid.uuid4())
        self.status: AgentStatus = AgentStatus.IDLE
        self._status_callback = status_callback
        self._message_callback = message_callback
        self._execution_count: int = 0
        self._model = None

        # Lazy-initialize Gemini model
        self._init_model()

    def _init_model(self):
        """Initialize the Gemini model instance."""
        if not settings.validate_gemini_key():
            logger.warning("Gemini API key not configured. Agent will use mock responses.")
            return

        genai.configure(api_key=settings.gemini_api_key)
        self._model = genai.GenerativeModel(
            model_name=settings.gemini_model,
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=settings.gemini_max_tokens,
                temperature=self.temperature,
            ),
        )

    @property
    def role(self) -> AgentRole:
        """Return the agent's specialized role. Override in subclass."""
        raise NotImplementedError("Subclasses must define their role.")

    @property
    def name(self) -> str:
        """Human-readable agent name for the dashboard."""
        return self.role.value.replace("_", " ").title() + " Agent"

    @property
    def description(self) -> str:
        """Short description of what this agent does. Override in subclass."""
        raise NotImplementedError("Subclasses must define their description.")

    @property
    def temperature(self) -> float:
        """LLM temperature for this agent. Override to customize."""
        return settings.gemini_temperature

    @property
    def system_prompt(self) -> str:
        """System prompt for the LLM. Override in subclass."""
        return f"You are a specialized AI agent for the {self.name}. Be precise and actionable."

    # ── Observer Pattern: Status Notifications ──────────────────────────

    async def _notify_status(self, message: str = ""):
        """Notify the orchestrator of a status change."""
        self.status_message = getattr(self, "status_message", message)
        if self._status_callback:
            await self._status_callback(self.role.value, self.status, message)

    async def _send_message(self, msg: AgentMessage):
        """Send a message to another agent or orchestrator."""
        msg.sender = self.role.value
        if self._message_callback:
            await self._message_callback(msg)

    # ── Template Method: execute() ─────────────────────────────────────

    async def execute(self, task: AgentTask) -> AgentResult:
        """
        Template method for executing a task.

        Lifecycle: IDLE → THINKING → EXECUTING → DONE/ERROR
        The actual work is done in do_execute() which subclasses implement.
        """
        start_time = time.time()
        self._execution_count += 1

        try:
            # Phase 1: Thinking
            self.status = AgentStatus.THINKING
            await self._notify_status(f"Analyzing task: {task.description[:80]}...")

            # Brief pause for dashboard animation (demo-friendly)
            await asyncio.sleep(0.5)

            # Phase 2: Executing
            self.status = AgentStatus.EXECUTING
            await self._notify_status(f"Working on: {task.description[:80]}...")

            result = await self.do_execute(task)

            # Phase 3: Done
            execution_time = time.time() - start_time
            result.task_id = task.id
            result.agent_role = self.role.value
            result.execution_time = round(execution_time, 2)

            self.status = AgentStatus.DONE
            await self._notify_status("Task completed successfully")

            return result

        except Exception as e:
            logger.error(f"Agent {self.role.value} error: {str(e)}")
            self.status = AgentStatus.ERROR
            await self._notify_status(f"Error: {str(e)[:100]}")

            return AgentResult(
                task_id=task.id,
                agent_role=self.role.value,
                status=AgentStatus.ERROR,
                error=str(e),
                execution_time=round(time.time() - start_time, 2),
            )

    # ── Abstract Method ───────────────────────────────────────────────

    @abstractmethod
    async def do_execute(self, task: AgentTask) -> AgentResult:
        """
        Execute the agent's specialized logic.

        This is the core method each agent subclass must implement.
        Called by the template execute() method after status transitions.
        """
        ...

    # ── LLM Helper ───────────────────────────────────────────────────

    async def _call_llm(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        Call the Gemini LLM with a prompt.

        Includes automatic retry with exponential backoff for rate limits (429)
        and graceful fallback to a mock response if all retries fail.

        Args:
            prompt: User prompt to send to the model
            system_prompt: Optional system prompt override

        Returns:
            Model response as string
        """
        if not self._model:
            return self._mock_response(prompt)

        full_prompt = (system_prompt or self.system_prompt) + "\n\n" + prompt

        # Retry with exponential backoff for rate limits
        max_retries = 3
        base_delay = 5  # seconds

        for attempt in range(max_retries + 1):
            try:
                response = await asyncio.to_thread(
                    self._model.generate_content, full_prompt
                )
                if response and response.text:
                    return response.text.strip()
                return ""

            except Exception as e:
                error_str = str(e)

                # Check if it's a rate limit error (429)
                if "429" in error_str and attempt < max_retries:
                    # Parse retry delay from error if available, else use backoff
                    delay = base_delay * (2 ** attempt)
                    logger.warning(
                        f"{self.role.value}: Rate limited, retrying in {delay}s "
                        f"(attempt {attempt + 1}/{max_retries})"
                    )
                    await self._notify_status(
                        f"Rate limited by API, waiting {delay}s before retry..."
                    )
                    await asyncio.sleep(delay)
                    continue

                # Check if it's a quota exceeded (daily limit)
                if "quota" in error_str.lower() and "exceeded" in error_str.lower():
                    logger.error(f"{self.role.value}: Daily quota exceeded")
                    return self._mock_response(prompt)

                # Other errors — log and fall back to mock
                logger.error(
                    f"{self.role.value}: LLM call failed (attempt {attempt + 1}): "
                    f"{error_str[:200]}"
                )
                if attempt < max_retries:
                    await asyncio.sleep(2)
                    continue

                return self._mock_response(prompt)

        return self._mock_response(prompt)

    def _mock_response(self, prompt: str) -> str:
        """Fallback response when no API key is configured."""
        return (
            f"[{self.name}] Mock response for demo mode. "
            f"Configure GEMINI_API_KEY in .env for real AI responses. "
            f"Received prompt about: {prompt[:100]}..."
        )

    # ── Direct Chat Mode ──────────────────────────────────────────────

    async def chat(self, user_message: str, history: Optional[List[Dict]] = None) -> str:
        """
        Direct chat interface for talking to this agent one-on-one.

        Used in the Agent Chat Mode feature.
        """
        self.status = AgentStatus.EXECUTING
        await self._notify_status("Responding to chat message...")

        chat_prompt = self._build_chat_prompt(user_message, history or [])

        try:
            response = await self._call_llm(chat_prompt)
            self.status = AgentStatus.IDLE
            return response
        except Exception as e:
            self.status = AgentStatus.ERROR
            return f"Sorry, I encountered an error: {str(e)}"

    def _build_chat_prompt(self, user_message: str, history: List[Dict]) -> str:
        """Build a chat prompt with conversation history context."""
        context = f"{self.system_prompt}\n\n"

        if history:
            context += "Previous conversation:\n"
            for msg in history[-6:]:  # Last 6 messages for context window
                role = msg.get("role", "user")
                text = msg.get("content", "")
                context += f"{role}: {text}\n"
            context += "\n"

        context += f"User: {user_message}\n\nRespond as the {self.name}:"
        return context

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} role={self.role.value} status={self.status.value}>"

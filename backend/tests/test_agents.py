"""
Corenexus AI — Agent Tests

Unit tests for all agents and engine components.
Run: pytest backend/tests/test_agents.py -v
"""

import asyncio
import json
import pytest

from backend.agents.base_agent import (
    BaseAgent,
    AgentRole,
    AgentStatus,
    AgentTask,
    AgentResult,
    AgentMessage,
    TaskPriority,
)


# ─── Test Base Agent ──────────────────────────────────────────────────────


class DummyAgent(BaseAgent):
    """Test implementation of BaseAgent."""

    @property
    def role(self):
        return AgentRole.RESEARCH

    @property
    def name(self):
        return "Dummy Agent"

    @property
    def description(self):
        return "A test agent"

    async def do_execute(self, task):
        return AgentResult(
            status=AgentStatus.DONE,
            output={"result": "dummy output", "task": task.description},
            confidence=0.9,
        )


class ErrorAgent(BaseAgent):
    """Test agent that always raises an error."""

    @property
    def role(self):
        return AgentRole.ANALYSIS

    @property
    def name(self):
        return "Error Agent"

    @property
    def description(self):
        return "An agent that errors"

    async def do_execute(self, task):
        raise ValueError("Test error")


class TestBaseAgent:
    """Tests for the BaseAgent abstract class."""

    @pytest.mark.asyncio
    async def test_agent_execute_returns_result(self):
        """Agent execute() should return AgentResult."""
        agent = DummyAgent()
        task = AgentTask(description="Test task")

        result = await agent.execute(task)

        assert isinstance(result, AgentResult)
        assert result.status == AgentStatus.DONE
        assert result.task_id == task.id
        assert result.agent_role == AgentRole.RESEARCH.value
        assert "dummy output" in result.output["result"]
        assert result.execution_time > 0

    @pytest.mark.asyncio
    async def test_agent_lifecycle_states(self):
        """Agent should transition through states during execution."""
        agent = DummyAgent()
        statuses = []

        original_notify = agent._notify_status

        async def capture_status(*args):
            statuses.append(agent.status)

        agent._notify_status = capture_status
        task = AgentTask(description="Test task")

        await agent.execute(task)

        # Agent should end in DONE state
        assert agent.status == AgentStatus.DONE

    @pytest.mark.asyncio
    async def test_agent_chat_mode(self):
        """Agent chat() should return a response."""
        agent = DummyAgent()
        response = await agent.chat("Hello!")

        assert isinstance(response, str)
        assert len(response) > 0

    @pytest.mark.asyncio
    async def test_agent_handles_error(self):
        """Agent should return error result on exception."""
        agent = ErrorAgent()
        task = AgentTask(description="Test error task")

        result = await agent.execute(task)

        assert result.status == AgentStatus.ERROR
        assert result.error == "Test error"
        assert result.execution_time > 0

    def test_task_creation(self):
        """AgentTask should have correct defaults."""
        task = AgentTask(description="Test")

        assert task.id  # Auto-generated UUID
        assert task.description == "Test"
        assert task.input_data == {}
        assert task.priority == TaskPriority.NORMAL
        assert task.retry_count == 0

    def test_agent_message_creation(self):
        """AgentMessage should have correct defaults."""
        msg = AgentMessage(sender="research", content={"key": "value"})

        assert msg.id  # Auto-generated UUID
        assert msg.sender == "research"
        assert msg.content == {"key": "value"}
        assert msg.timestamp > 0


# ─── Test Workflow Parser ──────────────────────────────────────────────────


class TestWorkflowParser:
    """Tests for the heuristic workflow parser."""

    def test_detect_agent_research(self):
        """Should detect research agent from keywords."""
        from backend.engine.workflow_parser import WorkflowParser

        parser = WorkflowParser()
        agent = parser._detect_agent("research competitors in the market")
        assert agent == "research"

    def test_detect_agent_analysis(self):
        """Should detect analysis agent from keywords."""
        from backend.engine.workflow_parser import WorkflowParser

        parser = WorkflowParser()
        agent = parser._detect_agent("analyze the data and compare pricing")
        assert agent == "analysis"

    def test_detect_agent_communication(self):
        """Should detect communication agent from keywords."""
        from backend.engine.workflow_parser import WorkflowParser

        parser = WorkflowParser()
        agent = parser._detect_agent("draft an email to the client")
        assert agent == "communication"

    def test_detect_agent_code(self):
        """Should detect code agent from keywords."""
        from backend.engine.workflow_parser import WorkflowParser

        parser = WorkflowParser()
        agent = parser._detect_agent("generate python code for the API")
        assert agent == "code"

    def test_detect_agent_quality(self):
        """Should detect quality agent from keywords."""
        from backend.engine.workflow_parser import WorkflowParser

        parser = WorkflowParser()
        agent = parser._detect_agent("review and validate the output")
        assert agent == "quality"

    @pytest.mark.asyncio
    async def test_heuristic_parse(self):
        """Heuristic parser should create valid task pipeline."""
        from backend.engine.workflow_parser import WorkflowParser

        parser = WorkflowParser()
        result = await parser.parse("research competitors and analyze pricing")

        assert "tasks" in result
        assert "title" in result
        assert "estimated_agents" in result
        assert len(result["tasks"]) >= 2
        assert result["tasks"][0]["agent"] == "research"
        # Last task should always be quality
        assert result["tasks"][-1]["agent"] == "quality"

    @pytest.mark.asyncio
    async def test_validate_plan(self):
        """Plan validation should ensure required fields."""
        from backend.engine.workflow_parser import WorkflowParser

        parser = WorkflowParser()
        plan = {
            "tasks": [
                {"agent": "research", "task": "Test", "depends_on": []},
                {"agent": "analysis", "task": "Test 2", "depends_on": [1]},
            ]
        }

        validated = parser._validate_plan(plan)

        assert all("id" in t for t in validated["tasks"])
        assert all("input_data" in t for t in validated["tasks"])
        # Quality agent should be auto-added
        agents = [t["agent"] for t in validated["tasks"]]
        assert "quality" in agents


# ─── Test Message Bus ─────────────────────────────────────────────────────


class TestMessageBus:
    """Tests for the in-memory message bus."""

    @pytest.mark.asyncio
    async def test_subscribe_and_publish(self):
        """Should deliver messages to subscribers."""
        from backend.engine.message_bus import MessageBus

        bus = MessageBus()
        received = []

        async def callback(topic, data):
            received.append((topic, data))

        await bus.subscribe("agent.status", callback)
        await bus.publish("agent.status", {"agent": "research", "status": "done"})

        assert len(received) == 1
        assert received[0][0] == "agent.status"
        assert received[0][1]["agent"] == "research"

    @pytest.mark.asyncio
    async def test_wildcard_subscription(self):
        """Wildcard subscriptions should match topic patterns."""
        from backend.engine.message_bus import MessageBus

        bus = MessageBus()
        received = []

        async def callback(topic, data):
            received.append(topic)

        # Multi-level wildcard "agent.**" matches "agent.research.done" etc.
        await bus.subscribe("agent.**", callback)
        await bus.publish("agent.research.done", {})
        await bus.publish("agent.analysis.done", {})
        await bus.publish("workflow.done", {})  # Should NOT match

        assert len(received) == 2

    @pytest.mark.asyncio
    async def test_message_history(self):
        """Message bus should store message history."""
        from backend.engine.message_bus import MessageBus

        bus = MessageBus()
        await bus.publish("test.topic", {"data": 1})
        await bus.publish("test.topic", {"data": 2})

        history = bus.get_history("test.topic")
        assert len(history) == 2


# ─── Test Memory Store ────────────────────────────────────────────────────


class TestMemoryStore:
    """Tests for the memory store."""

    def test_create_workflow(self):
        """Should create a workflow record."""
        from backend.engine.memory_store import MemoryStore

        store = MemoryStore()
        workflow = store.create_workflow("Test workflow")

        assert workflow.id
        assert workflow.user_input == "Test workflow"
        assert workflow.status == "pending"

    def test_get_workflow(self):
        """Should retrieve workflow by ID."""
        from backend.engine.memory_store import MemoryStore

        store = MemoryStore()
        created = store.create_workflow("Test")
        retrieved = store.get_workflow(created.id)

        assert retrieved.id == created.id

    def test_get_workflow_history_grows(self):
        """Should return workflow history that grows with new entries."""
        from backend.engine.memory_store import MemoryStore

        store = MemoryStore()
        before = len(store.get_workflows())
        store.create_workflow("Unique Test A")
        store.create_workflow("Unique Test B")
        after = len(store.get_workflows())

        # Two new workflows should have been added
        assert after - before == 2

    def test_get_workflow_detail(self):
        """Should return full workflow detail by ID."""
        from backend.engine.memory_store import MemoryStore

        store = MemoryStore()
        created = store.create_workflow("Detail test")
        detail = store.get_full_workflow(created.id)

        assert detail is not None
        assert detail["id"] == created.id
        assert detail["user_input"] == "Detail test"

    def test_add_chat_message(self):
        """Should store chat messages."""
        from backend.engine.memory_store import MemoryStore

        store = MemoryStore()
        # Use a unique role to avoid collision with prior test runs
        store.add_chat_message("test_role_unique", "user", "Hello")
        store.add_chat_message("test_role_unique", "assistant", "Hi there!")

        history = store.get_chat_history("test_role_unique")
        assert len(history) == 2
        assert history[0]["role"] == "user"


# ─── Test Demo Scenarios ─────────────────────────────────────────────────


class TestDemoScenarios:
    """Tests for FlowZint demo scenarios."""

    def test_get_all_scenarios(self):
        """Should return list of demo scenarios."""
        from backend.demo.flowzint_scenarios import get_all_scenarios

        scenarios = get_all_scenarios()
        assert len(scenarios) == 5
        assert all("id" in s for s in scenarios)
        assert all("input" in s for s in scenarios)
        assert all("agents_used" in s for s in scenarios)

    def test_get_scenario_by_id(self):
        """Should return specific scenario."""
        from backend.demo.flowzint_scenarios import get_scenario

        scenario = get_scenario("flowzint-competitor-analysis")
        assert scenario["id"] == "flowzint-competitor-analysis"
        assert "competitor" in scenario["input"].lower()

    def test_quick_start_scenario(self):
        """Quick start should return competitor analysis."""
        from backend.demo.flowzint_scenarios import get_quick_start_scenario

        scenario = get_quick_start_scenario()
        assert scenario["id"] == "flowzint-competitor-analysis"

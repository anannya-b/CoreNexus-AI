"""
Corenexus AI — Orchestrator

The central brain that coordinates all agents, executes workflows,
and manages the self-correction loop.

Design: Mediator + Chain of Responsibility pattern.
The Orchestrator mediates between agents, chains tasks sequentially,
and routes outputs through the Quality Agent for validation.

Workflow execution:
1. Parse NL input → structured task pipeline (via WorkflowParser)
2. Execute tasks in dependency order
3. After each agent task, route through Quality Agent
4. If quality fails → trigger self-correction loop (retry with corrections)
5. Aggregate final outputs and return
"""

import asyncio
import logging
import time
import uuid
from typing import Any, Callable, Dict, List, Optional, Awaitable

from ..agents.base_agent import (
    AgentRole,
    AgentStatus,
    AgentTask,
    AgentResult,
    BaseAgent,
)
from ..agents.research_agent import ResearchAgent
from ..agents.analysis_agent import AnalysisAgent
from ..agents.communication_agent import CommunicationAgent
from ..agents.code_agent import CodeAgent
from ..agents.quality_agent import QualityAgent
from .message_bus import message_bus, MessageBus
from .memory_store import memory_store, MemoryStore
from .workflow_parser import workflow_parser, WorkflowParser

logger = logging.getLogger(__name__)

# Type for progress callbacks
ProgressCallback = Callable[[Dict[str, Any]], Awaitable[None]]


class Orchestrator:
    """
    Central orchestrator for the Corenexus AI multi-agent system.

    Responsibilities:
    - Initialize and manage all agent instances
    - Parse natural language workflows into task pipelines
    - Execute tasks respecting dependencies and parallel groups
    - Route outputs through Quality Agent for validation
    - Manage self-correction loop
    - Persist results to Memory Store
    - Broadcast real-time status via Message Bus
    """

    def __init__(self):
        self._agents: Dict[str, BaseAgent] = {}
        self._message_bus: MessageBus = message_bus
        self._memory: MemoryStore = memory_store
        self._parser: WorkflowParser = workflow_parser
        self._progress_callback: Optional[ProgressCallback] = None
        self._running_workflows: Dict[str, bool] = {}

        self._init_agents()

    def _init_agents(self):
        """Initialize all agent instances with callbacks."""
        self._agents = {
            AgentRole.RESEARCH.value: ResearchAgent(
                status_callback=self._on_agent_status,
                message_callback=self._on_agent_message,
            ),
            AgentRole.ANALYSIS.value: AnalysisAgent(
                status_callback=self._on_agent_status,
                message_callback=self._on_agent_message,
            ),
            AgentRole.COMMUNICATION.value: CommunicationAgent(
                status_callback=self._on_agent_status,
                message_callback=self._on_agent_message,
            ),
            AgentRole.CODE.value: CodeAgent(
                status_callback=self._on_agent_status,
                message_callback=self._on_agent_message,
            ),
            AgentRole.QUALITY.value: QualityAgent(
                status_callback=self._on_agent_status,
                message_callback=self._on_agent_message,
            ),
        }

        logger.info(f"Initialized {len(self._agents)} agents: {list(self._agents.keys())}")

    def set_progress_callback(self, callback: ProgressCallback):
        """Set callback for real-time workflow progress updates (WebSocket)."""
        self._progress_callback = callback

    # ── Agent Callbacks (Observer Pattern) ─────────────────────────────

    async def _on_agent_status(self, agent_role: str, status: AgentStatus, message: str):
        """Called when an agent changes status."""
        logger.info(f"Agent {agent_role}: {status.value} — {message}")

        await self._message_bus.publish("agent.status", {
            "agent_role": agent_role,
            "status": status.value,
            "message": message,
        })

        await self._emit_progress({
            "type": "agent_status",
            "agent_role": agent_role,
            "status": status.value,
            "message": message,
        })

    async def _on_agent_message(self, message):
        """Called when an agent sends a message."""
        await self._message_bus.publish("agent.message", {
            "sender": message.sender,
            "recipient": message.recipient,
            "type": message.message_type,
            "content": message.content,
        })

    # ── Progress Emission ──────────────────────────────────────────────

    async def _emit_progress(self, data: Dict[str, Any]):
        """Emit progress update via callback (WebSocket)."""
        if self._progress_callback:
            try:
                await self._progress_callback(data)
            except Exception as e:
                logger.error(f"Progress callback error: {e}")

    # ── Workflow Execution ─────────────────────────────────────────────

    async def execute_workflow(self, user_input: str, context: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute a full workflow from natural language input.

        This is the main entry point for workflow execution.

        Args:
            user_input: Natural language workflow description
            context: Optional additional context

        Returns:
            Complete workflow result with all agent outputs
        """
        workflow_id = str(uuid.uuid4())
        start_time = time.time()

        logger.info(f"Starting workflow {workflow_id}: {user_input[:80]}...")

        # Create workflow record
        workflow = self._memory.create_workflow(user_input)
        workflow_id = workflow.id
        self._running_workflows[workflow_id] = True

        try:
            # Phase 1: Parse natural language into task pipeline
            await self._emit_progress({
                "type": "workflow_start",
                "workflow_id": workflow_id,
                "message": "Parsing your workflow...",
            })

            plan = await self._parser.parse(user_input, context)
            self._memory.update_workflow(
                workflow_id,
                parsed_tasks=plan.get("tasks", []),
                status="running",
            )

            await self._emit_progress({
                "type": "workflow_parsed",
                "workflow_id": workflow_id,
                "plan": plan,
                "message": f"Workflow parsed: {len(plan['tasks'])} tasks across {len(plan.get('estimated_agents', []))} agents",
            })

            # Phase 2: Execute task pipeline
            task_results: List[Dict[str, Any]] = []
            agent_outputs: Dict[str, AgentResult] = {}  # agent_role -> result

            for task_def in plan["tasks"]:
                if not self._running_workflows.get(workflow_id, False):
                    break  # Workflow was cancelled

                result_dict, agent_result = await self._execute_task(
                    task_def=task_def,
                    workflow_id=workflow_id,
                    agent_results=agent_outputs,
                    plan=plan,
                )

                task_results.append(result_dict)
                agent_outputs[task_def["agent"]] = agent_result
                self._memory.add_agent_result(workflow_id, result_dict)

            # Phase 3: Aggregate final output
            final_output = self._aggregate_outputs(task_results, plan)

            # Phase 4: Complete
            execution_time = round(time.time() - start_time, 2)
            self._memory.update_workflow(
                workflow_id,
                status="completed",
                final_output=final_output,
                total_execution_time=execution_time,
            )

            await self._emit_progress({
                "type": "workflow_complete",
                "workflow_id": workflow_id,
                "execution_time": execution_time,
                "message": "Workflow completed successfully!",
            })

            return {
                "workflow_id": workflow_id,
                "status": "completed",
                "plan": plan,
                "task_results": task_results,
                "final_output": final_output,
                "execution_time": execution_time,
            }

        except Exception as e:
            logger.error(f"Workflow {workflow_id} failed: {e}")
            execution_time = round(time.time() - start_time, 2)
            self._memory.update_workflow(
                workflow_id,
                status="failed",
                total_execution_time=execution_time,
            )

            return {
                "workflow_id": workflow_id,
                "status": "failed",
                "error": str(e),
                "execution_time": execution_time,
            }
        finally:
            self._running_workflows.pop(workflow_id, None)

    async def _execute_task(
        self,
        task_def: Dict[str, Any],
        workflow_id: str,
        agent_results: Dict[str, AgentResult],
        plan: Dict[str, Any],
    ) -> tuple:
        """
        Execute a single task from the plan.

        Includes dependency resolution (waits for dependent tasks),
        agent execution, and self-correction loop.

        Returns:
            Tuple of (result_dict, agent_result) where result_dict is the
            serializable output and agent_result is the AgentResult object
            used for dependency resolution by subsequent tasks.
        """
        agent_role = task_def["agent"]
        task_description = task_def["task"]

        await self._emit_progress({
            "type": "task_start",
            "workflow_id": workflow_id,
            "task_id": task_def["id"],
            "agent": agent_role,
            "message": f"Starting: {task_description[:80]}...",
        })

        # Resolve input data from dependencies
        input_data = self._resolve_input_data(task_def, agent_results, plan)

        # Create agent task
        agent_task = AgentTask(
            description=task_description,
            input_data=input_data,
            context=f"Workflow: {plan.get('title', '')}\n{plan.get('description', '')}",
        )

        # Get agent instance
        agent = self._agents.get(agent_role)
        if not agent:
            err_result = AgentResult(
                task_id=task_def["id"],
                agent_role=agent_role,
                status=AgentStatus.ERROR,
                error=f"Unknown agent: {agent_role}",
            )
            err_dict = {"agent": agent_role, "status": "error", "error": f"Unknown agent: {agent_role}"}
            return err_dict, err_result

        # Execute with self-correction loop (skip for quality agent to avoid recursion)
        result = await agent.execute(agent_task)

        if agent_role != "quality":
            result = await self._run_quality_check(
                agent_role=agent_role,
                result=result,
                task=agent_task,
                workflow_id=workflow_id,
            )

        await self._emit_progress({
            "type": "task_complete",
            "workflow_id": workflow_id,
            "task_id": task_def["id"],
            "agent": agent_role,
            "status": result.status.value,
            "message": f"Completed: {task_description[:80]}",
        })

        result_dict = {
            "task_id": task_def["id"],
            "agent": agent_role,
            "status": result.status.value,
            "output": result.output,
            "confidence": result.confidence,
            "execution_time": result.execution_time,
            "corrections_made": getattr(result, "corrections_made", 0),
            "visualization_data": result.visualization_data,
            "error": result.error,
        }

        return result_dict, result

    def _resolve_input_data(
        self,
        task_def: Dict[str, Any],
        agent_outputs: Dict[str, AgentResult],
        plan: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Resolve input data for a task by collecting outputs from
        dependency tasks.
        """
        input_data = dict(task_def.get("input_data", {}))

        depends_on = task_def.get("depends_on", [])

        for dep_id in depends_on:
            # Find the task that has this ID
            for dep_task in plan["tasks"]:
                if dep_task["id"] == dep_id:
                    dep_agent = dep_task["agent"]
                    if dep_agent in agent_outputs:
                        dep_result = agent_outputs[dep_agent]

                        # Map agent output to appropriate input key
                        if dep_agent == "research":
                            input_data["research_output"] = dep_result.output
                        elif dep_agent == "analysis":
                            input_data["analysis_output"] = dep_result.output
                        elif dep_agent == "communication":
                            input_data["communication_output"] = dep_result.output
                        elif dep_agent == "code":
                            input_data["code_output"] = dep_result.output

        return input_data

    async def _run_quality_check(
        self,
        agent_role: str,
        result: AgentResult,
        task: AgentTask,
        workflow_id: str,
        max_retries: int = 1,
    ) -> AgentResult:
        """
        Run the self-correction loop.

        1. Send output to Quality Agent for validation
        2. If quality fails, generate correction task
        3. Re-execute original agent with corrections
        4. Repeat until quality passes or max retries reached
        """
        quality_agent = self._agents[AgentRole.QUALITY.value]

        for attempt in range(max_retries + 1):
            # Quality check
            quality_task = AgentTask(
                description=f"Validate output from {agent_role} agent",
                input_data={
                    "agent_output": result.output,
                    "agent_role": agent_role,
                    "original_task": task.description,
                },
            )

            quality_result = await quality_agent.execute(quality_task)
            assessment = quality_result.output.get("assessment", {})

            self._memory.add_quality_report(workflow_id, {
                "agent": agent_role,
                "attempt": attempt + 1,
                "passed": assessment.get("passed", True),
                "score": assessment.get("overall_score", 0),
            })

            if assessment.get("passed", True):
                break  # Quality passed!

            # Quality failed — check if we should retry
            if not await quality_agent.should_retry(assessment, attempt, max_retries):
                break

            # Build correction task and re-execute
            correction_task = await quality_agent.build_correction_task(task, assessment)
            original_agent = self._agents[agent_role]
            result = await original_agent.execute(correction_task)
            result.corrections_made = attempt + 1

            await self._emit_progress({
                "type": "correction",
                "workflow_id": workflow_id,
                "agent": agent_role,
                "attempt": attempt + 1,
                "message": f"Quality Agent requested corrections (attempt {attempt + 1}/{max_retries})",
            })

        return result

    def _aggregate_outputs(
        self, task_results: List[Dict], plan: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Aggregate all task results into a final workflow output."""
        outputs = {}
        chart_data = None

        for result in task_results:
            agent = result["agent"]
            outputs[agent] = result

            # Extract visualization data (for charts)
            if result.get("visualization_data"):
                chart_data = result["visualization_data"]

        return {
            "summary": f"Workflow '{plan.get('title', 'Untitled')}' completed successfully.",
            "title": plan.get("title", ""),
            "agents_used": list(outputs.keys()),
            "total_tasks": len(task_results),
            "total_corrections": sum(r.get("corrections_made", 0) for r in task_results),
            "total_time": sum(r.get("execution_time", 0) for r in task_results),
            "outputs": {k: v.get("output", {}) for k, v in outputs.items()},
            "chart_data": chart_data,
            "confidence": (
                sum(r.get("confidence", 0) for r in task_results) / len(task_results)
                if task_results
                else 0
            ),
        }

    # ── Agent Chat Mode ───────────────────────────────────────────────

    async def chat_with_agent(
        self, agent_role: str, message: str
    ) -> Dict[str, Any]:
        """
        Chat directly with a specific agent.

        Used in the Agent Chat Mode feature where users interact
        with individual agents outside of workflows.
        """
        agent = self._agents.get(agent_role)

        if not agent:
            return {"error": f"Unknown agent: {agent_role}. Available: {list(self._agents.keys())}"}

        # Get chat history from memory
        history = self._memory.get_chat_history(agent_role)

        # Execute chat
        response = await agent.chat(message, history)

        # Store messages
        self._memory.add_chat_message(agent_role, "user", message)
        self._memory.add_chat_message(agent_role, "assistant", response)

        return {
            "agent": agent_role,
            "message": message,
            "response": response,
            "history_length": len(history) + 2,
        }

    # ── Workflow Management ───────────────────────────────────────────

    def get_workflow_history(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        """Get workflow execution history."""
        return self._memory.get_workflows(limit=limit, offset=offset)

    def get_workflow_detail(self, workflow_id: str) -> Optional[Dict]:
        """Get detailed workflow execution data."""
        return self._memory.get_full_workflow(workflow_id)

    def get_stats(self) -> Dict[str, Any]:
        """Get system statistics."""
        return self._memory.get_stats()

    def get_agents_status(self) -> List[Dict[str, Any]]:
        """Get current status of all agents."""
        return [
            {
                "role": agent.role.value,
                "name": agent.name,
                "description": agent.description,
                "status": agent.status.value,
            }
            for agent in self._agents.values()
        ]

    def cancel_workflow(self, workflow_id: str) -> bool:
        """Cancel a running workflow."""
        if workflow_id in self._running_workflows:
            self._running_workflows[workflow_id] = False
            self._memory.update_workflow(workflow_id, status="cancelled")
            return True
        return False


# Singleton instance
orchestrator = Orchestrator()

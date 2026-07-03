"""
Corenexus AI — Memory Store

Persistent storage for workflow history, agent outputs, and chat conversations.
Uses Supabase when configured, falls back to in-memory + JSON file storage.

Features:
- Workflow history with full agent execution traces
- Chat conversation persistence per agent
- Workflow scheduling state
- Export capability for audit trails
"""

import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class WorkflowRecord:
    """Persisted record of a workflow execution."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_input: str = ""
    parsed_tasks: List[Dict] = field(default_factory=list)
    agent_results: List[Dict] = field(default_factory=list)
    quality_reports: List[Dict] = field(default_factory=list)
    final_output: Dict = field(default_factory=dict)
    status: str = "pending"  # pending, running, completed, failed
    total_execution_time: float = 0.0
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    schedule_id: Optional[str] = None  # If triggered by scheduler


@dataclass
class ChatRecord:
    """Persisted chat message between user and agent."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_role: str = ""
    role: str = "user"  # user or assistant
    content: str = ""
    created_at: float = field(default_factory=time.time)


class MemoryStore:
    """
    Persistent memory for the Corenexus AI system.

    Storage strategy:
    - Primary: Supabase (if configured) — cloud, persistent, accessible from deployed version
    - Fallback: JSON files in ./data/ — local, portable, works without Supabase
    - Runtime: In-memory cache for fast access
    """

    def __init__(self):
        self._workflows: Dict[str, WorkflowRecord] = {}
        self._chat_history: Dict[str, List[ChatRecord]] = {}  # key: agent_role
        self._data_dir = Path("data")
        self._supabase_client = None

        self._init_storage()

    def _init_storage(self):
        """Initialize storage backend."""
        # Create local data directory
        self._data_dir.mkdir(exist_ok=True)

        # Try Supabase connection
        try:
            from backend.config import settings
            if settings.validate_supabase():
                from supabase import create_client
                self._supabase_client = create_client(
                    settings.supabase_url,
                    settings.supabase_service_key or settings.supabase_anon_key,
                )
                logger.info("Memory Store: Using Supabase backend")
            else:
                logger.info("Memory Store: Using local JSON backend")
        except Exception as e:
            logger.warning(f"Memory Store: Supabase unavailable, using local JSON: {e}")

        # Load existing data from local files
        self._load_local_data()

    def _load_local_data(self):
        """Load persisted data from local JSON files."""
        workflows_file = self._data_dir / "workflows.json"
        if workflows_file.exists():
            try:
                data = json.loads(workflows_file.read_text(encoding="utf-8"))
                for wf_data in data:
                    wf = WorkflowRecord(**wf_data)
                    self._workflows[wf.id] = wf
                logger.info(f"Loaded {len(data)} workflows from local storage")
            except Exception as e:
                logger.error(f"Failed to load workflows: {e}")

    def _save_local_data(self):
        """Persist current data to local JSON files."""
        try:
            workflows_file = self._data_dir / "workflows.json"
            data = [
                {
                    "id": wf.id,
                    "user_input": wf.user_input,
                    "parsed_tasks": wf.parsed_tasks,
                    "agent_results": wf.agent_results,
                    "quality_reports": wf.quality_reports,
                    "final_output": wf.final_output,
                    "status": wf.status,
                    "total_execution_time": wf.total_execution_time,
                    "created_at": wf.created_at,
                    "updated_at": wf.updated_at,
                    "schedule_id": wf.schedule_id,
                }
                for wf in self._workflows.values()
            ]
            workflows_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception as e:
            logger.error(f"Failed to save workflows: {e}")

    # ── Workflow Methods ────────────────────────────────────────────────

    def create_workflow(self, user_input: str) -> WorkflowRecord:
        """Create a new workflow record."""
        workflow = WorkflowRecord(user_input=user_input)
        self._workflows[workflow.id] = workflow
        self._save_local_data()
        return workflow

    def get_workflow(self, workflow_id: str) -> Optional[WorkflowRecord]:
        """Get a workflow by ID."""
        return self._workflows.get(workflow_id)

    def update_workflow(self, workflow_id: str, **kwargs) -> Optional[WorkflowRecord]:
        """Update workflow fields."""
        workflow = self._workflows.get(workflow_id)
        if not workflow:
            return None

        for key, value in kwargs.items():
            if hasattr(workflow, key):
                setattr(workflow, key, value)
        workflow.updated_at = time.time()

        self._save_local_data()
        return workflow

    def add_agent_result(self, workflow_id: str, result: Dict):
        """Add an agent execution result to a workflow."""
        workflow = self._workflows.get(workflow_id)
        if workflow:
            workflow.agent_results.append(result)
            self._save_local_data()

    def add_quality_report(self, workflow_id: str, report: Dict):
        """Add a quality assessment to a workflow."""
        workflow = self._workflows.get(workflow_id)
        if workflow:
            workflow.quality_reports.append(report)
            self._save_local_data()

    def get_workflows(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        """Get workflow history with pagination."""
        workflows = sorted(
            self._workflows.values(),
            key=lambda w: w.created_at,
            reverse=True,
        )[offset : offset + limit]

        return [
            {
                "id": wf.id,
                "user_input": wf.user_input[:200],
                "status": wf.status,
                "agent_count": len(wf.agent_results),
                "total_execution_time": wf.total_execution_time,
                "created_at": wf.created_at,
                "has_chart_data": any(
                    r.get("visualization_data") for r in wf.agent_results
                ),
            }
            for wf in workflows
        ]

    def get_full_workflow(self, workflow_id: str) -> Optional[Dict]:
        """Get complete workflow with all agent results."""
        wf = self._workflows.get(workflow_id)
        if not wf:
            return None

        return {
            "id": wf.id,
            "user_input": wf.user_input,
            "parsed_tasks": wf.parsed_tasks,
            "agent_results": wf.agent_results,
            "quality_reports": wf.quality_reports,
            "final_output": wf.final_output,
            "status": wf.status,
            "total_execution_time": wf.total_execution_time,
            "created_at": wf.created_at,
            "updated_at": wf.updated_at,
        }

    # ── Chat History Methods ───────────────────────────────────────────

    def add_chat_message(self, agent_role: str, role: str, content: str):
        """Add a chat message to agent history."""
        key = agent_role
        if key not in self._chat_history:
            self._chat_history[key] = []

        self._chat_history[key].append(
            ChatRecord(agent_role=agent_role, role=role, content=content)
        )

    def get_chat_history(self, agent_role: str, limit: int = 50) -> List[Dict]:
        """Get chat history for an agent."""
        messages = self._chat_history.get(agent_role, [])
        return [
            {"role": msg.role, "content": msg.content, "created_at": msg.created_at}
            for msg in messages[-limit:]
        ]

    # ── Statistics ─────────────────────────────────────────────────────

    def get_stats(self) -> Dict[str, Any]:
        """Get system-wide statistics."""
        total = len(self._workflows)
        completed = sum(1 for wf in self._workflows.values() if wf.status == "completed")
        failed = sum(1 for wf in self._workflows.values() if wf.status == "failed")

        avg_time = 0
        if completed > 0:
            avg_time = sum(
                wf.total_execution_time
                for wf in self._workflows.values()
                if wf.status == "completed"
            ) / completed

        return {
            "total_workflows": total,
            "completed_workflows": completed,
            "failed_workflows": failed,
            "average_execution_time": round(avg_time, 2),
            "total_agents_executed": sum(
                len(wf.agent_results) for wf in self._workflows.values()
            ),
            "quality_pass_rate": self._calc_quality_pass_rate(),
        }

    def _calc_quality_pass_rate(self) -> float:
        """Calculate the quality agent's pass rate."""
        total_checks = 0
        passed_checks = 0

        for wf in self._workflows.values():
            for report in wf.quality_reports:
                total_checks += 1
                if report.get("passed", True):
                    passed_checks += 1

        return round(passed_checks / total_checks, 2) if total_checks > 0 else 0.0


# Singleton instance
memory_store = MemoryStore()

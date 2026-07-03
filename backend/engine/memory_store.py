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
                self._load_supabase_data()
            else:
                logger.info("Memory Store: Using local JSON backend")
                self._load_local_data()
        except Exception as e:
            logger.warning(f"Memory Store: Supabase unavailable, using local JSON fallback: {e}")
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

    def _load_supabase_data(self):
        """Pre-load basic workflow records from Supabase to fill in-memory cache."""
        try:
            res = self._supabase_client.table("workflows").select("*").order("created_at", desc=True).limit(100).execute()
            if res.data:
                for item in res.data:
                    # Convert timestamps back from ISO string if needed
                    # Note: We can parse the ISO format or just use the epoch timestamp
                    from datetime import datetime
                    created_at_dt = datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))
                    updated_at_dt = datetime.fromisoformat(item["updated_at"].replace("Z", "+00:00"))
                    
                    wf = WorkflowRecord(
                        id=item["id"],
                        user_input=item["user_input"],
                        parsed_tasks=item.get("parsed_tasks") or [],
                        agent_results=item.get("agent_results") or [],
                        quality_reports=item.get("quality_reports") or [],
                        final_output=item.get("final_output") or {},
                        status=item["status"],
                        total_execution_time=item.get("total_execution_time") or 0.0,
                        created_at=created_at_dt.timestamp(),
                        updated_at=updated_at_dt.timestamp(),
                        schedule_id=item.get("schedule_id"),
                    )
                    self._workflows[wf.id] = wf
                logger.info(f"Loaded {len(res.data)} workflows from Supabase")
        except Exception as e:
            logger.error(f"Failed to load workflows from Supabase: {e}")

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
            logger.error(f"Failed to save workflows locally: {e}")

    # ── Workflow Methods ────────────────────────────────────────────────

    def create_workflow(self, user_input: str) -> WorkflowRecord:
        """Create a new workflow record."""
        workflow = WorkflowRecord(user_input=user_input)
        self._workflows[workflow.id] = workflow
        
        # Save locally
        self._save_local_data()

        # Save to Supabase
        if self._supabase_client:
            try:
                from datetime import datetime
                created_at_iso = datetime.utcfromtimestamp(workflow.created_at).isoformat()
                self._supabase_client.table("workflows").insert({
                    "id": workflow.id,
                    "user_input": workflow.user_input,
                    "status": workflow.status,
                    "created_at": created_at_iso,
                    "updated_at": created_at_iso
                }).execute()
            except Exception as e:
                logger.error(f"Failed to insert workflow to Supabase: {e}")

        return workflow

    def get_workflow(self, workflow_id: str) -> Optional[WorkflowRecord]:
        """Get a workflow by ID."""
        # Check cache/local first
        wf = self._workflows.get(workflow_id)
        if wf:
            return wf
            
        # Try fetching from Supabase if client exists
        if self._supabase_client:
            try:
                res = self._supabase_client.table("workflows").select("*").eq("id", workflow_id).execute()
                if res.data:
                    item = res.data[0]
                    from datetime import datetime
                    created_at_dt = datetime.fromisoformat(item["created_at"].replace("Z", "+00:00"))
                    updated_at_dt = datetime.fromisoformat(item["updated_at"].replace("Z", "+00:00"))
                    wf = WorkflowRecord(
                        id=item["id"],
                        user_input=item["user_input"],
                        parsed_tasks=item.get("parsed_tasks") or [],
                        agent_results=item.get("agent_results") or [],
                        quality_reports=item.get("quality_reports") or [],
                        final_output=item.get("final_output") or {},
                        status=item["status"],
                        total_execution_time=item.get("total_execution_time") or 0.0,
                        created_at=created_at_dt.timestamp(),
                        updated_at=updated_at_dt.timestamp(),
                        schedule_id=item.get("schedule_id"),
                    )
                    self._workflows[wf.id] = wf
                    return wf
            except Exception as e:
                logger.error(f"Failed to fetch workflow from Supabase: {e}")
        return None

    def update_workflow(self, workflow_id: str, **kwargs) -> Optional[WorkflowRecord]:
        """Update workflow fields."""
        workflow = self.get_workflow(workflow_id)
        if not workflow:
            return None

        for key, value in kwargs.items():
            if hasattr(workflow, key):
                setattr(workflow, key, value)
        workflow.updated_at = time.time()

        self._save_local_data()

        if self._supabase_client:
            try:
                from datetime import datetime
                data_to_update = {}
                for key, value in kwargs.items():
                    if key in ["user_input", "parsed_tasks", "agent_results", "quality_reports", "final_output", "status", "total_execution_time", "schedule_id"]:
                        data_to_update[key] = value
                data_to_update["updated_at"] = datetime.utcnow().isoformat()
                
                self._supabase_client.table("workflows").update(data_to_update).eq("id", workflow_id).execute()
            except Exception as e:
                logger.error(f"Failed to update workflow in Supabase: {e}")

        return workflow

    def add_agent_result(self, workflow_id: str, result: Dict):
        """Add an agent execution result to a workflow."""
        workflow = self.get_workflow(workflow_id)
        if workflow:
            workflow.agent_results.append(result)
            self._save_local_data()

            if self._supabase_client:
                try:
                    from datetime import datetime
                    self._supabase_client.table("workflows").update({
                        "agent_results": workflow.agent_results,
                        "updated_at": datetime.utcnow().isoformat()
                    }).eq("id", workflow_id).execute()
                except Exception as e:
                    logger.error(f"Failed to add agent result in Supabase: {e}")

    def add_quality_report(self, workflow_id: str, report: Dict):
        """Add a quality assessment to a workflow."""
        workflow = self.get_workflow(workflow_id)
        if workflow:
            workflow.quality_reports.append(report)
            self._save_local_data()

            if self._supabase_client:
                try:
                    from datetime import datetime
                    self._supabase_client.table("workflows").update({
                        "quality_reports": workflow.quality_reports,
                        "updated_at": datetime.utcnow().isoformat()
                    }).eq("id", workflow_id).execute()
                except Exception as e:
                    logger.error(f"Failed to add quality report in Supabase: {e}")

    def get_workflows(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        """Get workflow history with pagination."""
        if self._supabase_client:
            try:
                res = self._supabase_client.table("workflows").select("id, user_input, status, agent_results, total_execution_time, created_at").order("created_at", desc=True).range(offset, offset + limit - 1).execute()
                if res.data:
                    return [
                        {
                            "id": item["id"],
                            "user_input": item["user_input"][:200],
                            "status": item["status"],
                            "agent_count": len(item.get("agent_results") or []),
                            "total_execution_time": item.get("total_execution_time") or 0.0,
                            "created_at": datetime.fromisoformat(item["created_at"].replace("Z", "+00:00")).timestamp() if isinstance(item["created_at"], str) else time.time(),
                            "has_chart_data": any(
                                r.get("visualization_data") for r in (item.get("agent_results") or [])
                            ),
                        }
                        for item in res.data
                    ]
            except Exception as e:
                logger.error(f"Failed to fetch workflows list from Supabase: {e}")

        # Fallback to local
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
        wf = self.get_workflow(workflow_id)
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

        chat_rec = ChatRecord(agent_role=agent_role, role=role, content=content)
        self._chat_history[key].append(chat_rec)

        if self._supabase_client:
            try:
                from datetime import datetime
                self._supabase_client.table("chat_history").insert({
                    "id": chat_rec.id,
                    "agent_role": chat_rec.agent_role,
                    "role": chat_rec.role,
                    "content": chat_rec.content,
                    "created_at": datetime.utcnow().isoformat()
                }).execute()
            except Exception as e:
                logger.error(f"Failed to save chat message to Supabase: {e}")

    def get_chat_history(self, agent_role: str, limit: int = 50) -> List[Dict]:
        """Get chat history for an agent."""
        if self._supabase_client:
            try:
                res = self._supabase_client.table("chat_history").select("*").eq("agent_role", agent_role).order("created_at", desc=False).limit(limit).execute()
                if res.data:
                    return [
                        {
                            "role": item["role"],
                            "content": item["content"],
                            "created_at": datetime.fromisoformat(item["created_at"].replace("Z", "+00:00")).timestamp() if isinstance(item["created_at"], str) else time.time()
                        }
                        for item in res.data
                    ]
            except Exception as e:
                logger.error(f"Failed to load chat history from Supabase: {e}")

        # Fallback to local
        messages = self._chat_history.get(agent_role, [])
        return [
            {"role": msg.role, "content": msg.content, "created_at": msg.created_at}
            for msg in messages[-limit:]
        ]

    # ── Statistics ─────────────────────────────────────────────────────

    def get_stats(self) -> Dict[str, Any]:
        """Get system-wide statistics."""
        # If using Supabase, we can calculate stats from our cache which mirrors DB.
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

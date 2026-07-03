"""
Corenexus AI — Workflow Scheduler

Manages scheduled/recurring workflows using APScheduler.
Users can set workflows to run at specific intervals (daily, weekly, etc.)
"""

import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger

logger = logging.getLogger(__name__)


class ScheduleFrequency(str, Enum):
    ONCE = "once"
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM_CRON = "custom_cron"


@dataclass
class ScheduledWorkflow:
    """A scheduled workflow configuration."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    workflow_input: str = ""
    frequency: str = ScheduleFrequency.DAILY
    cron_expression: Optional[str] = None  # For custom cron
    next_run: Optional[str] = None
    last_run: Optional[str] = None
    is_active: bool = True
    created_at: str = field(
        default_factory=lambda: datetime.utcnow().isoformat()
    )
    metadata: Dict[str, Any] = field(default_factory=dict)


class WorkflowScheduler:
    """
    Manages scheduled workflows with APScheduler.

    Features:
    - Schedule workflows to run at intervals
    - Store schedule configurations (JSON file)
    - Enable/disable individual schedules
    - Manually trigger scheduled workflows
    """

    def __init__(self):
        self._scheduler = AsyncIOScheduler()
        self._schedules: Dict[str, ScheduledWorkflow] = {}
        self._data_file = Path("data") / "schedules.json"
        self._execute_callback = None  # Set by the API layer

        self._load_schedules()

    def set_execute_callback(self, callback):
        """Set the callback to execute a workflow (from orchestrator)."""
        self._execute_callback = callback

    def start(self):
        """Start the scheduler."""
        if not self._scheduler.running:
            self._scheduler.start()
            logger.info("Workflow scheduler started")

            # Register all active schedules
            for schedule_id, schedule in self._schedules.items():
                if schedule.is_active:
                    self._register_job(schedule)

    def stop(self):
        """Stop the scheduler."""
        if self._scheduler.running:
            self._scheduler.shutdown()
            logger.info("Workflow scheduler stopped")

    def create_schedule(
        self,
        name: str,
        workflow_input: str,
        frequency: str = "daily",
        cron_expression: Optional[str] = None,
        metadata: Optional[Dict] = None,
    ) -> ScheduledWorkflow:
        """Create a new scheduled workflow."""
        schedule = ScheduledWorkflow(
            name=name,
            workflow_input=workflow_input,
            frequency=frequency,
            cron_expression=cron_expression,
            metadata=metadata or {},
        )

        self._schedules[schedule.id] = schedule
        self._save_schedules()

        if schedule.is_active:
            self._register_job(schedule)

        logger.info(f"Created schedule: {schedule.name} ({schedule.frequency})")
        return schedule

    def _register_job(self, schedule: ScheduledWorkflow):
        """Register a job with APScheduler."""
        try:
            workflow_id = schedule.id
            workflow_input = schedule.workflow_input

            async def job_func():
                if self._execute_callback:
                    await self._execute_callback(
                        workflow_input, schedule_id=workflow_id
                    )

            # Build trigger based on frequency
            if schedule.frequency == ScheduleFrequency.ONCE:
                trigger = DateTrigger(
                    run_date=datetime.fromisoformat(schedule.next_run)
                    if schedule.next_run
                    else datetime.utcnow()
                )
            elif schedule.frequency == ScheduleFrequency.CUSTOM_CRON and schedule.cron_expression:
                trigger = CronTrigger.from_crontab(schedule.cron_expression)
            elif schedule.frequency == ScheduleFrequency.HOURLY:
                trigger = IntervalTrigger(hours=1)
            elif schedule.frequency == ScheduleFrequency.DAILY:
                trigger = IntervalTrigger(days=1)
            elif schedule.frequency == ScheduleFrequency.WEEKLY:
                trigger = IntervalTrigger(weeks=1)
            elif schedule.frequency == ScheduleFrequency.MONTHLY:
                trigger = IntervalTrigger(days=30)
            else:
                trigger = IntervalTrigger(days=1)

            self._scheduler.add_job(
                job_func,
                trigger=trigger,
                id=schedule.id,
                replace_existing=True,
            )

            logger.info(f"Registered scheduled job: {schedule.name}")

        except Exception as e:
            logger.error(f"Failed to register schedule {schedule.name}: {e}")

    def toggle_schedule(self, schedule_id: str, active: bool) -> Optional[ScheduledWorkflow]:
        """Enable or disable a scheduled workflow."""
        schedule = self._schedules.get(schedule_id)
        if not schedule:
            return None

        schedule.is_active = active

        if active:
            self._register_job(schedule)
        else:
            try:
                self._scheduler.remove_job(schedule_id)
            except Exception:
                pass

        self._save_schedules()
        return schedule

    def remove_schedule(self, schedule_id: str) -> bool:
        """Remove a scheduled workflow."""
        if schedule_id in self._schedules:
            try:
                self._scheduler.remove_job(schedule_id)
            except Exception:
                pass
            del self._schedules[schedule_id]
            self._save_schedules()
            return True
        return False

    def get_schedules(self) -> List[Dict]:
        """Get all scheduled workflows."""
        return [
            {
                "id": s.id,
                "name": s.name,
                "workflow_input": s.workflow_input[:200],
                "frequency": s.frequency,
                "is_active": s.is_active,
                "next_run": s.next_run,
                "last_run": s.last_run,
                "created_at": s.created_at,
            }
            for s in self._schedules.values()
        ]

    def _load_schedules(self):
        """Load schedules from local JSON file."""
        self._data_file.parent.mkdir(exist_ok=True)
        if self._data_file.exists():
            try:
                data = json.loads(self._data_file.read_text(encoding="utf-8"))
                for s_data in data:
                    schedule = ScheduledWorkflow(**s_data)
                    self._schedules[schedule.id] = schedule
                logger.info(f"Loaded {len(data)} scheduled workflows")
            except Exception as e:
                logger.error(f"Failed to load schedules: {e}")

    def _save_schedules(self):
        """Persist schedules to local JSON file."""
        try:
            data = [
                {
                    "id": s.id,
                    "name": s.name,
                    "workflow_input": s.workflow_input,
                    "frequency": s.frequency,
                    "cron_expression": s.cron_expression,
                    "next_run": s.next_run,
                    "last_run": s.last_run,
                    "is_active": s.is_active,
                    "created_at": s.created_at,
                    "metadata": s.metadata,
                }
                for s in self._schedules.values()
            ]
            self._data_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception as e:
            logger.error(f"Failed to save schedules: {e}")


# Singleton
scheduler = WorkflowScheduler()

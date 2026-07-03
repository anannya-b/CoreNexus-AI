"""
Corenexus AI — REST API Routes

All HTTP endpoints for the Corenexus AI backend.

Endpoints:
- POST /api/workflow/execute    — Execute a new workflow
- GET  /api/workflow/history     — Get workflow history
- GET  /api/workflow/{id}        — Get workflow details
- POST /api/workflow/{id}/cancel — Cancel a running workflow
- POST /api/chat/{agent}         — Chat with a specific agent
- GET  /api/agents               — Get all agent statuses
- GET  /api/stats                — Get system statistics
- GET  /api/demo/scenarios       — Get FlowZint demo scenarios
- POST /api/schedule             — Create a scheduled workflow
- GET  /api/schedules            — Get all schedules
- PUT  /api/schedule/{id}         — Toggle a schedule
- DELETE /api/schedule/{id}       — Remove a scheduled workflow
- POST /api/integrations/slack    — Test Slack integration
- POST /api/integrations/notion   — Test Notion integration
- POST /api/integrations/email    — Send a test email
- GET  /api/health               — Health check
"""

import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, BackgroundTasks, Header
from pydantic import BaseModel, Field

from backend.engine.orchestrator import orchestrator
from backend.scheduler.scheduler import scheduler as workflow_scheduler
from backend.integrations.slack import slack_integration
from backend.integrations.notion import notion_integration
from backend.integrations.email import email_integration

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")


# ── Request/Response Models ──────────────────────────────────────────────


class WorkflowRequest(BaseModel):
    """Request body for workflow execution."""

    input: str = Field(..., min_length=1, description="Natural language workflow description")
    context: str = Field("", description="Additional context for the workflow")
    send_to_slack: bool = Field(False, description="Send results to Slack")
    save_to_notion: bool = Field(False, description="Save results to Notion")
    send_email: bool = Field(False, description="Send results via email")
    email_to: str = Field("", description="Email recipient address")


class ChatRequest(BaseModel):
    """Request body for agent chat."""

    message: str = Field(..., min_length=1, description="Chat message")
    history: list = Field([], description="Chat history for context")


class ScheduleRequest(BaseModel):
    """Request body for creating a scheduled workflow."""

    name: str = Field(..., min_length=1, description="Schedule name")
    workflow_input: str = Field(..., min_length=1, description="Workflow description")
    frequency: str = Field("daily", description="Frequency: once, hourly, daily, weekly, monthly, custom_cron")
    cron_expression: str = Field(None, description="Cron expression for custom_cron frequency")


class IntegrationTestRequest(BaseModel):
    """Request body for testing integrations."""

    test_data: Dict[str, Any] = Field(default_factory=dict)


# ── Workflow Endpoints ───────────────────────────────────────────────────


@router.post("/workflow/execute")
async def execute_workflow(request: WorkflowRequest, background_tasks: BackgroundTasks):
    """
    Execute a new workflow from natural language input.

    This is the main endpoint — it triggers the orchestrator to:
    1. Parse the NL input into a task pipeline
    2. Execute tasks across multiple agents
    3. Run quality validation
    4. Return aggregated results

    Progress is streamed via WebSocket at /ws.
    """
    result = await orchestrator.execute_workflow(
        user_input=request.input,
        context=request.context or None,
    )

    # Background integrations
    if result.get("status") == "completed":
        if request.send_to_slack:
            background_tasks.add_task(
                slack_integration.send_workflow_result,
                result["workflow_id"],
                result,
            )
        if request.save_to_notion:
            background_tasks.add_task(
                notion_integration.save_workflow_result,
                result["workflow_id"],
                result,
            )
        if request.send_email and request.email_to:
            background_tasks.add_task(
                email_integration.send_workflow_report,
                request.email_to,
                result.get("final_output", {}).get("title", "Workflow Report"),
                "<p>Corenexus AI workflow completed. Check your dashboard for details.</p>",
            )

    return result


@router.get("/workflow/history")
async def get_workflow_history(limit: int = 50, offset: int = 0):
    """Get workflow execution history with pagination."""
    return orchestrator.get_workflow_history(limit=limit, offset=offset)


@router.get("/workflow/{workflow_id}")
async def get_workflow_detail(workflow_id: str):
    """Get detailed workflow execution data including all agent results."""
    detail = orchestrator.get_workflow_detail(workflow_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return detail


@router.post("/workflow/{workflow_id}/cancel")
async def cancel_workflow(workflow_id: str):
    """Cancel a running workflow."""
    success = orchestrator.cancel_workflow(workflow_id)
    if not success:
        raise HTTPException(status_code=404, detail="Workflow not found or not running")
    return {"status": "cancelled", "workflow_id": workflow_id}


# ── Agent Chat Endpoints ─────────────────────────────────────────────────


@router.post("/chat/{agent_role}")
async def chat_with_agent(agent_role: str, request: ChatRequest):
    """
    Chat directly with a specific agent.

    Available agents: research, analysis, communication, code, quality
    """
    valid_agents = ["research", "analysis", "communication", "code", "quality"]
    if agent_role not in valid_agents:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid agent. Available: {valid_agents}",
        )

    result = await orchestrator.chat_with_agent(agent_role, request.message)
    return result


@router.get("/chat/{agent_role}/history")
async def get_chat_history(agent_role: str, limit: int = 50):
    """Get chat history for a specific agent."""
    from backend.engine.memory_store import memory_store
    return memory_store.get_chat_history(agent_role, limit)


# ── Demo Scenarios Endpoint ─────────────────────────────────────────────


@router.get("/demo/scenarios")
async def get_demo_scenarios():
    """Get pre-built FlowZint demo scenarios for quick start."""
    from backend.demo.flowzint_scenarios import get_all_scenarios
    return get_all_scenarios()


# ── Agent & System Info Endpoints ───────────────────────────────────────


@router.get("/agents")
async def get_agents():
    """Get current status of all agents."""
    return orchestrator.get_agents_status()


@router.get("/stats")
async def get_stats():
    """Get system-wide statistics."""
    return orchestrator.get_stats()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Corenexus AI",
        "version": "1.0.0",
        "agents": len(orchestrator.get_agents_status()),
        "schedules": len(workflow_scheduler.get_schedules()),
    }


# ── Schedule Endpoints ───────────────────────────────────────────────────


@router.post("/schedule")
async def create_schedule(request: ScheduleRequest):
    """Create a new scheduled workflow."""
    schedule = workflow_scheduler.create_schedule(
        name=request.name,
        workflow_input=request.workflow_input,
        frequency=request.frequency,
        cron_expression=request.cron_expression,
    )
    return {"status": "created", "schedule": schedule}


@router.get("/schedules")
async def get_schedules():
    """Get all scheduled workflows."""
    return workflow_scheduler.get_schedules()


@router.put("/schedule/{schedule_id}")
async def toggle_schedule(schedule_id: str, active: bool = True):
    """Enable or disable a scheduled workflow."""
    schedule = workflow_scheduler.toggle_schedule(schedule_id, active)
    if not schedule:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return {"status": "updated", "schedule": schedule}


@router.delete("/schedule/{schedule_id}")
async def remove_schedule(schedule_id: str):
    """Remove a scheduled workflow."""
    success = workflow_scheduler.remove_schedule(schedule_id)
    if not success:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return {"status": "removed"}


# ── Integration Endpoints ───────────────────────────────────────────────


@router.get("/integrations/status")
async def get_integration_status():
    """Get status of all configured integrations."""
    return {
        "slack": {"configured": slack_integration.is_configured},
        "notion": {"configured": notion_integration.is_configured},
        "email": {"configured": email_integration.is_configured},
    }


@router.post("/integrations/slack/test")
async def test_slack(request: IntegrationTestRequest):
    """Send a test message to Slack."""
    success = await slack_integration.send_message(
        "🤖 Corenexus AI — Test message from integration test"
    )
    return {"status": "sent" if success else "failed", "integration": "slack"}


@router.post("/integrations/notion/test")
async def test_notion():
    """Create a test page in Notion."""
    page_id = await notion_integration.create_workflow_page(
        title="Corenexus AI — Integration Test",
        content="This is a test page created by Corenexus AI to verify the Notion integration.",
    )
    return {
        "status": "created" if page_id else "failed",
        "page_id": page_id,
        "integration": "notion",
    }


@router.post("/integrations/email/test")
async def test_email(request: IntegrationTestRequest):
    """Send a test email."""
    email_to = request.test_data.get("email", "test@example.com")
    email_id = await email_integration.send_email(
        to=[email_to],
        subject="Corenexus AI — Integration Test",
        html_content="<h1>Corenexus AI Test</h1><p>This is a test email from Corenexus AI.</p>",
    )
    return {
        "status": "sent" if email_id else "failed",
        "email_id": email_id,
        "integration": "email",
    }


# ── Authentication Endpoints ─────────────────────────────────────────────


class AuthRequest(BaseModel):
    """Request body for user authentication."""
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="User password")
    name: Optional[str] = Field(None, description="Optional display name for signup")


@router.post("/auth/signup")
async def signup(request: AuthRequest):
    """Sign up a new user using Supabase auth or fallback."""
    from backend.engine.memory_store import memory_store
    
    if memory_store._supabase_client:
        try:
            # We use supabase.auth.sign_up
            res = memory_store._supabase_client.auth.sign_up({
                "email": request.email,
                "password": request.password,
                "options": {
                    "data": {
                        "name": request.name or request.email.split("@")[0]
                    }
                }
            })
            return {
                "status": "success",
                "message": "User registered successfully. Please verify your email.",
                "user": {
                    "id": res.user.id if res.user else "pending",
                    "email": res.user.email if res.user else request.email
                }
            }
        except Exception as e:
            logger.error(f"Supabase signup error: {e}")
            raise HTTPException(status_code=400, detail=str(e))
    else:
        # Fallback local registration
        return {
            "status": "success",
            "message": "User registered successfully (Local Fallback Mode)",
            "user": {
                "id": "local-fallback-user",
                "email": request.email,
                "name": request.name or request.email.split("@")[0]
            }
        }


@router.post("/auth/login")
async def login(request: AuthRequest):
    """Log in a user and retrieve a session token."""
    from backend.engine.memory_store import memory_store
    
    if memory_store._supabase_client:
        try:
            res = memory_store._supabase_client.auth.sign_in_with_password({
                "email": request.email,
                "password": request.password
            })
            if not res.session:
                raise HTTPException(status_code=400, detail="Authentication failed")
            
            user_metadata = res.user.user_metadata or {}
            return {
                "status": "success",
                "access_token": res.session.access_token,
                "user": {
                    "email": res.user.email,
                    "name": user_metadata.get("name", request.email.split("@")[0]),
                    "id": res.user.id
                }
            }
        except Exception as e:
            logger.error(f"Supabase login error: {e}")
            raise HTTPException(status_code=401, detail=str(e))
    else:
        # Local mock login
        # Allow any password to make demo testing straightforward
        return {
            "status": "success",
            "access_token": "mock-jwt-token",
            "user": {
                "email": request.email,
                "name": request.name or request.email.split("@")[0],
                "id": "local-fallback-user"
            }
        }


@router.get("/auth/me")
async def get_me(authorization: Optional[str] = Header(None)):
    """Retrieve current user details based on the Auth token."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    token = authorization.replace("Bearer ", "")
    from backend.engine.memory_store import memory_store
    
    if memory_store._supabase_client and token != "mock-jwt-token":
        try:
            res = memory_store._supabase_client.auth.get_user(token)
            if not res.user:
                raise HTTPException(status_code=401, detail="Invalid token")
            
            user_metadata = res.user.user_metadata or {}
            return {
                "email": res.user.email,
                "name": user_metadata.get("name", res.user.email.split("@")[0]),
                "id": res.user.id
            }
        except Exception as e:
            raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
    else:
        # Local mock me
        if token == "mock-jwt-token":
            return {
                "email": "demo@corenexus.ai",
                "name": "Demo User",
                "id": "local-fallback-user"
            }
        raise HTTPException(status_code=401, detail="Invalid token")


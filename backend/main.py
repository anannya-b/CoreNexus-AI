"""
Corenexus AI — Main Application Entry Point

FastAPI application that ties together:
- REST API routes
- WebSocket real-time updates
- Agent orchestrator
- Workflow scheduler
- External integrations
"""

import logging
import os
import sys

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.api.routes import router as api_router
from backend.api.websocket import websocket_endpoint, ws_manager
from backend.engine.orchestrator import orchestrator
from backend.scheduler.scheduler import scheduler as workflow_scheduler

# ── Logging Setup ─────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("corenexus")


# ── Application Factory ────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""

    app = FastAPI(
        title="Corenexus AI",
        description="""
        **Corenexus AI — Agentic Workflow Co-Pilot**

        A multi-agent AI system that converts natural language descriptions
        into structured workflows executed by specialized AI agents.

        **Features:**
        - 🔍 Research Agent — Web research & data gathering
        - 📊 Analysis Agent — Data analysis & insights generation
        - ✉️ Communication Agent — Email & document drafting
        - 💻 Code Agent — Code generation & debugging
        - ✅ Quality Agent — Output validation & self-correction

        **Built for:** FlowZint AI Hackathon 2026 (Open Innovation Track)
        """,
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ── CORS ───────────────────────────────────────────────────────────

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routers ───────────────────────────────────────────────────────

    app.include_router(api_router)

    @app.websocket("/ws")
    async def ws_endpoint(websocket):
        await websocket_endpoint(websocket)

    # ── Lifecycle Events ───────────────────────────────────────────────

    @app.on_event("startup")
    async def startup_event():
        """Initialize services on application startup."""
        logger.info("=" * 60)
        logger.info("  CORENEXUS AI — Agentic Workflow Co-Pilot")
        logger.info("  FlowZint AI Hackathon 2026 — Open Innovation Track")
        logger.info("=" * 60)

        # Check configuration
        if settings.validate_gemini_key():
            logger.info("✅ Google Gemini API configured")
        else:
            logger.warning("⚠️  Gemini API key not set — agents will use mock mode")

        if settings.validate_supabase():
            logger.info("✅ Supabase database configured")
        else:
            logger.info("ℹ️  Supabase not configured — using local JSON storage")

        # Log integration status
        integrations = []
        from backend.integrations.slack import slack_integration
        from backend.integrations.notion import notion_integration
        from backend.integrations.email import email_integration

        if slack_integration.is_configured:
            integrations.append("Slack")
        if notion_integration.is_configured:
            integrations.append("Notion")
        if email_integration.is_configured:
            integrations.append("Email")

        if integrations:
            logger.info(f"✅ Integrations: {', '.join(integrations)}")
        else:
            logger.info("ℹ️  No external integrations configured")

        # Log agent info
        agents = orchestrator.get_agents_status()
        for agent in agents:
            logger.info(f"  🤖 {agent['name']}: {agent['status']}")

        # Set WebSocket progress callback for orchestrator
        orchestrator.set_progress_callback(ws_manager.broadcast)

        # Start scheduler
        workflow_scheduler.set_execute_callback(
            lambda input, schedule_id=None: orchestrator.execute_workflow(input)
        )
        workflow_scheduler.start()

        logger.info(f"🚀 Corenexus AI ready on port {settings.app_port}")

    @app.on_event("shutdown")
    async def shutdown_event():
        """Cleanup on application shutdown."""
        logger.info("Shutting down Corenexus AI...")
        workflow_scheduler.stop()
        logger.info("Corenexus AI stopped")

    # ── Root Endpoint ──────────────────────────────────────────────────

    @app.get("/")
    async def root():
        return {
            "name": "Corenexus AI",
            "description": "Agentic Workflow Co-Pilot — Multi-Agent AI System",
            "version": "1.0.0",
            "hackathon": "FlowZint AI Hackathon 2026",
            "track": "Open Innovation",
            "docs": "/docs",
            "websocket": "/ws",
            "endpoints": {
                "execute_workflow": "POST /api/workflow/execute",
                "workflow_history": "GET /api/workflow/history",
                "agent_chat": "POST /api/chat/{agent_role}",
                "agent_status": "GET /api/agents",
                "stats": "GET /api/stats",
                "schedules": "GET /api/schedules",
                "health": "GET /api/health",
            },
        }

    return app


# ── Application Instance ──────────────────────────────────────────────────

app = create_app()


# ── Direct Execution ──────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=settings.app_port,
        reload=settings.app_env == "development",
        log_level="info",
    )

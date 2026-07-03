"""
Corenexus AI — WebSocket Handler

Real-time communication channel between backend and frontend.
Streams workflow progress, agent status updates, and system events.

The frontend connects to /ws and receives JSON messages for:
- Workflow start/complete events
- Task start/complete events
- Agent status changes (idle → thinking → executing → done)
- Quality check results
- Correction loop events
"""

import json
import logging
from typing import Dict, Set

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time updates.

    Features:
    - Multiple concurrent clients
    - Broadcast messages to all connected clients
    - Graceful disconnect handling
    """

    def __init__(self):
        self._connections: Set[WebSocket] = set()

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self._connections.add(websocket)
        logger.info(f"WebSocket connected. Total: {self.connection_count}")

        # Send welcome message
        await self.send_to_client(
            websocket,
            {"type": "connected", "message": "Connected to Corenexus AI", "agents": 5},
        )

    def disconnect(self, websocket: WebSocket):
        """Remove a disconnected client."""
        self._connections.discard(websocket)
        logger.info(f"WebSocket disconnected. Total: {self.connection_count}")

    async def send_to_client(self, websocket: WebSocket, data: Dict):
        """Send a message to a specific client."""
        try:
            await websocket.send_json(data)
        except Exception as e:
            logger.error(f"Failed to send WebSocket message: {e}")
            self.disconnect(websocket)

    async def broadcast(self, data: Dict):
        """Broadcast a message to all connected clients."""
        if not self._connections:
            return

        disconnected = []
        for websocket in self._connections:
            try:
                await websocket.send_json(data)
            except Exception:
                disconnected.append(websocket)

        # Clean up disconnected clients
        for ws in disconnected:
            self.disconnect(ws)


# Singleton
ws_manager = ConnectionManager()


async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint handler.

    Receives:
    - Ping messages (keepalive)
    - Workflow execution requests (alternative to REST)

    Sends:
    - Agent status updates
    - Workflow progress events
    - Task completion notifications
    - Quality check results
    """
    await ws_manager.connect(websocket)

    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_text()

            try:
                message = json.loads(data)
                msg_type = message.get("type", "")

                if msg_type == "ping":
                    await ws_manager.send_to_client(websocket, {"type": "pong"})
                elif msg_type == "execute_workflow":
                    # Handle workflow execution via WebSocket
                    from backend.engine.orchestrator import orchestrator

                    workflow_input = message.get("input", "")
                    if workflow_input:
                        # Set progress callback for this connection
                        async def progress_callback(data):
                            await ws_manager.broadcast(data)

                        orchestrator.set_progress_callback(progress_callback)

                        result = await orchestrator.execute_workflow(workflow_input)
                        await ws_manager.broadcast({
                            "type": "workflow_result",
                            **result,
                        })

            except json.JSONDecodeError:
                await ws_manager.send_to_client(
                    websocket,
                    {"type": "error", "message": "Invalid JSON"},
                )

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
        logger.info("WebSocket client disconnected normally")
    except Exception as e:
        ws_manager.disconnect(websocket)
        logger.error(f"WebSocket error: {e}")

# Corenexus AI — API Reference

Base URL: `http://localhost:8000`
Interactive docs: `http://localhost:8000/docs` (Swagger UI)

---

## Workflow Endpoints

### POST `/api/workflow/execute`

Execute a new workflow from natural language input.

**Request Body:**
```json
{
  "input": "Research competitors, analyze pricing, draft email",
  "context": "Focus on Indian web development market",
  "send_to_slack": false,
  "save_to_notion": false,
  "send_email": false,
  "email_to": ""
}
```

**Response (200):**
```json
{
  "workflow_id": "uuid",
  "status": "completed",
  "plan": {
    "title": "...",
    "tasks": [
      {"id": 1, "agent": "research", "task": "..."},
      {"id": 2, "agent": "analysis", "task": "...", "depends_on": [1]},
      {"id": 3, "agent": "communication", "task": "...", "depends_on": [2]},
      {"id": 4, "agent": "quality", "task": "...", "depends_on": [1, 2, 3]}
    ]
  },
  "task_results": [...],
  "final_output": {
    "summary": "...",
    "agents_used": ["research", "analysis", "communication"],
    "chart_data": {...}
  },
  "execution_time": 15.3
}
```

---

### GET `/api/workflow/history`

Get workflow execution history.

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `limit` | int | 50 | Max results to return |
| `offset` | int | 0 | Pagination offset |

**Response (200):**
```json
[
  {
    "id": "uuid",
    "user_input": "Research competitors...",
    "status": "completed",
    "agent_count": 4,
    "total_execution_time": 15.3,
    "created_at": 1751500000,
    "has_chart_data": true
  }
]
```

---

### GET `/api/workflow/{workflow_id}`

Get detailed workflow data including all agent results.

**Response (200):**
```json
{
  "id": "uuid",
  "user_input": "...",
  "parsed_tasks": [...],
  "agent_results": [...],
  "quality_reports": [...],
  "final_output": {...},
  "status": "completed",
  "total_execution_time": 15.3
}
```

---

### POST `/api/workflow/{workflow_id}/cancel`

Cancel a running workflow.

**Response (200):**
```json
{"status": "cancelled", "workflow_id": "uuid"}
```

---

## Agent Chat Endpoints

### POST `/api/chat/{agent_role}`

Chat directly with a specific agent.

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `agent_role` | string | One of: `research`, `analysis`, `communication`, `code`, `quality` |

**Request Body:**
```json
{
  "message": "What are the top web frameworks in 2026?"
}
```

**Response (200):**
```json
{
  "agent": "research",
  "message": "What are the top web frameworks in 2026?",
  "response": "Based on my analysis, the top frameworks are...",
  "history_length": 4
}
```

---

### GET `/api/chat/{agent_role}/history`

Get chat history for an agent.

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `limit` | int | 50 | Max messages to return |

---

## System Endpoints

### GET `/api/agents`

Get current status of all agents.

**Response (200):**
```json
[
  {"role": "research", "name": "Research Agent", "status": "idle"},
  {"role": "analysis", "name": "Analysis Agent", "status": "idle"},
  {"role": "communication", "name": "Communication Agent", "status": "idle"},
  {"role": "code", "name": "Code Agent", "status": "idle"},
  {"role": "quality", "name": "Quality Agent", "status": "idle"}
]
```

---

### GET `/api/stats`

Get system statistics.

**Response (200):**
```json
{
  "total_workflows": 10,
  "completed_workflows": 8,
  "failed_workflows": 1,
  "average_execution_time": 12.5,
  "total_agents_executed": 35,
  "quality_pass_rate": 0.87
}
```

---

### GET `/api/health`

Health check endpoint.

---

## Schedule Endpoints

### POST `/api/schedule`

Create a new scheduled workflow.

**Request Body:**
```json
{
  "name": "Weekly competitor check",
  "workflow_input": "Research competitor pricing updates",
  "frequency": "weekly"
}
```

---

### GET `/api/schedules`

Get all scheduled workflows.

---

### PUT `/api/schedule/{schedule_id}?active=true`

Enable or disable a schedule.

---

### DELETE `/api/schedule/{schedule_id}`

Remove a scheduled workflow.

---

## Integration Endpoints

### GET `/api/integrations/status`

Check which integrations are configured.

---

### POST `/api/integrations/slack/test`

Send a test message to Slack.

---

### POST `/api/integrations/notion/test`

Create a test page in Notion.

---

### POST `/api/integrations/email/test`

Send a test email.

---

## WebSocket `/ws`

Real-time event stream for dashboard updates.

**Connect:**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws');
```

**Messages Received:**
| Event Type | Description |
|------------|-------------|
| `agent_status` | Agent state change (idle/thinking/executing/done/error) |
| `workflow_start` | Workflow execution started |
| `workflow_parsed` | NL parsed into task pipeline |
| `task_start` | Individual task started |
| `task_complete` | Individual task completed |
| `correction` | Quality correction triggered |
| `workflow_complete` | Workflow finished |
| `workflow_result` | Final workflow result |

**Send:**
```json
{"type": "execute_workflow", "input": "Research competitors..."}
```

---

*Document Version: 1.0 | Last Updated: July 2026*

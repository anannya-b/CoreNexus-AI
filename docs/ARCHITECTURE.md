# Corenexus AI — System Architecture Document

## 1. Overview

Corenexus AI is a multi-agent AI system designed to convert natural language workflow descriptions into structured task pipelines executed by specialized AI agents. The system follows a **custom-built architecture** (not based on existing frameworks like CrewAI or LangGraph) to maximize innovation and demonstrate sophisticated software engineering.

### 1.1 System Context

```
┌─────────────┐     ┌─────────────┐     ┌──────────────┐
│   React UI  │────▶│  FastAPI    │────▶│  Google      │
│  Dashboard  │ WS  │  Backend    │ API │  Gemini 1.5  │
└─────────────┘     └──────┬──────┘     └──────────────┘
                           │
                    ┌──────┴──────┐
                    │  Supabase   │
                    │ (PostgreSQL)│
                    └─────────────┘
```

### 1.2 Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Agent Framework | Custom-built | Proves innovation, no framework dependency |
| LLM Provider | Google Gemini 1.5 Flash | Free tier, long context window, good for agents |
| Backend | FastAPI | Async-native, WebSocket support, auto-docs |
| Frontend | React + Vite | Fast build, modern ecosystem |
| Database | Supabase + JSON fallback | Cloud persistent with graceful degradation |
| Deployment | Render.com + Docker | Free tier, auto-deploy from GitHub |

---

## 2. Component Architecture

### 2.1 Agent System

Each agent extends the `BaseAgent` abstract class using the **Template Method** pattern:

```
BaseAgent (Abstract)
    ├── execute()           ← Template Method (handles lifecycle)
    │   ├── THINKING        ← Status notification
    │   ├── EXECUTING       ← Calls do_execute()
    │   └── DONE/ERROR      ← Result handling
    │
    ├── do_execute()        ← Abstract (implemented by each agent)
    ├── chat()              ← Direct chat mode
    └── _call_llm()         ← Gemini API wrapper

Concrete Agents:
    ├── ResearchAgent       — Web research, data gathering
    ├── AnalysisAgent       — Data analysis, insights, charts
    ├── CommunicationAgent  — Email, proposals, documents
    ├── CodeAgent           — Code generation, debugging
    └── QualityAgent        — Validation, quality checking
```

### 2.2 Orchestrator (Mediator Pattern)

The Orchestrator coordinates all agents without them knowing about each other:

```
User Input (NL)
    │
    ▼
┌─── WorkflowParser ───┐
│ NL → Task Pipeline   │
│ (LLM + Heuristic)    │
└──────────┬───────────┘
           │
           ▼
┌─── Orchestrator ──────────────────────────────┐
│                                                │
│  For each task in pipeline:                    │
│    1. Resolve dependencies (get prior outputs) │
│    2. Execute agent task                        │
│    3. Route to Quality Agent for validation    │
│    4. If quality fails:                        │
│       a. Generate correction instructions      │
│       b. Re-execute with corrections           │
│       c. Re-validate (max 2 retries)          │
│    5. Store result in Memory Store             │
│                                                │
│  Aggregate all results → Final Output         │
└────────────────────────────────────────────────┘
```

### 2.3 Self-Correction Loop

```
Agent Output
    │
    ▼
Quality Agent Assessment
    │
    ├── PASSED → Continue to next task
    │
    └── FAILED → Generate corrections
                  │
                  ▼
              Re-execute Agent
              (with correction context)
                  │
                  ▼
              Quality Agent Re-assessment
                  │
                  ├── PASSED → Continue
                  └── FAILED → Retry (max 2)
```

### 2.4 Message Bus (Pub/Sub)

```
Agent A ──publish──▶ Message Bus ──deliver──▶ Agent B
                        │
                        └──deliver──▶ WebSocket Clients
                                        │
                                        ▼
                                  Dashboard UI
```

Topics:
- `agent.status` — Agent lifecycle state changes
- `agent.message` — Inter-agent messages
- `agent.*` — All agent events (wildcard)

---

## 3. Data Flow

### 3.1 Workflow Execution Flow

```
1. User types: "Research competitors, analyze pricing, draft email"

2. POST /api/workflow/execute
   └── Orchestrator.execute_workflow()
       ├── WorkflowParser.parse() → Task Pipeline
       ├── Memory Store: create workflow record
       ├── WebSocket: emit "workflow_start"
       │
       ├── Task 1: ResearchAgent.execute()
       │   ├── Status: IDLE → THINKING → EXECUTING → DONE
       │   ├── QualityAgent validates output
       │   ├── WebSocket: emit status updates
       │   └── Memory Store: store result
       │
       ├── Task 2: AnalysisAgent.execute(research_output)
       │   ├── Receives research data as input
       │   ├── Generates analysis + chart data
       │   └── QualityAgent validates
       │
       ├── Task 3: CommunicationAgent.execute(analysis_output)
       │   ├── Receives analysis as input
       │   ├── Drafts email with insights
       │   └── QualityAgent validates
       │
       ├── Task 4: QualityAgent validates overall workflow
       │
       └── Aggregate → Final Output
           ├── Memory Store: update workflow
           ├── WebSocket: emit "workflow_complete"
           └── Return result to user
```

---

## 4. Scaling Considerations

### Current Design
- Single-process FastAPI server
- In-memory message bus
- Sequential task execution

### Future Scaling
- **Agent Workers**: Separate agent execution to async worker processes (Celery/RQ)
- **Message Queue**: Replace in-memory bus with Redis/RabbitMQ
- **Database**: Supabase handles scaling natively
- **Caching**: Redis cache for frequently used agent responses
- **Rate Limiting**: Per-user rate limits on Gemini API calls

---

## 5. Security

- API keys stored in environment variables (`.env`)
- CORS configuration limits allowed origins
- Input validation via Pydantic models
- No user authentication required for hackathon demo
- Production: Add JWT auth via Supabase Auth

---

*Document Version: 1.0 | Last Updated: July 2026*

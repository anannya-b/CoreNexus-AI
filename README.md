<div align="center">

# 🤖 Corenexus AI

### Agentic Workflow Co-Pilot — Multi-Agent AI System

**Built for [FlowZint AI Hackathon 2026](https://flowzint.in/2026/ai/hackothon/) | Open Innovation Track**

[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18-cyan?logo=react)](https://react.dev)
[![Gemini](https://img.shields.io/badge/Google_Gemini-1.5_Flash-orange?logo=google)](https://ai.google)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

*INNOVATE. BUILD. ELEVATE.*

> **Describe what you need in plain English → Corenexus AI orchestrates specialized AI agents to research, analyze, communicate, and code — all with self-correction built in.**

</div>

---

## 🎯 What is Corenexus AI?

Corenexus AI is a **multi-agent AI system** that converts natural language descriptions into executable workflows. Instead of a single LLM wrapper, it uses a **swarm of 5 specialized AI agents** that collaborate autonomously:

| Agent | Role | Icon |
|-------|------|------|
| **Research Agent** | Gathers information from web & documents | 🔍 |
| **Analysis Agent** | Analyzes data, generates insights & charts | 📊 |
| **Communication Agent** | Drafts emails, proposals & documents | ✉️ |
| **Code Agent** | Generates & debugs code | 💻 |
| **Quality Agent** | Validates outputs & triggers corrections | ✅ |

### 🔥 What Makes It Different?

- **Not a generic LLM wrapper** — Custom multi-agent architecture built from scratch
- **Self-Correction Loop** — Quality Agent validates every output and triggers corrections automatically
- **Natural Language Workflows** — Describe tasks in plain English, agents figure out the rest
- **Real-Time Dashboard** — Watch agents work live via WebSocket
- **Agent Chat Mode** — Talk to individual agents directly
- **Data Visualization** — Analysis Agent generates chart-ready data
- **Scheduled Workflows** — Automate recurring tasks
- **External Integrations** — Slack, Notion, Email (Resend)
- **Cloud Deployed** — Live at [corenexus-ai.onrender.com](https://corenexus-ai.onrender.com)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Corenexus AI Dashboard                       │
│                  (React + Tailwind CSS + Recharts)                │
└────────────────────────┬────────────────────────────────────────┘
                         │ WebSocket + REST API
┌────────────────────────┴────────────────────────────────────────┐
│                    FastAPI Backend                                 │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                    Orchestrator                              │ │
│  │  Parses NL → Assigns Tasks → Manages Execution → Validates  │ │
│  └──────┬──────┬──────┬──────┬──────┬──────────────────────────┘ │
│         │      │      │      │      │                            │
│  ┌──────┴──┐ ┌─┴───┐ ┌┴────┐ ┌─┴──┐ ┌┴──────────┐           │
│  │Research │ │Analy│ │Comm│ │Code│ │Quality    │           │
│  │  Agent  │ │sis  │ │    │ │    │ │  Agent    │           │
│  └────┬────┘ └──┬──┘ └─┬──┘ └─┬──┘ └─────┬─────┘           │
│       │         │      │      │           │                  │
│  ┌────┴─────────┴──────┴──────┴───────────┴──────┐           │
│  │           Message Bus (Pub/Sub)               │           │
│  └──────────────────────────────────────────────┘           │
│  ┌──────────────────────────────────────────────┐           │
│  │        Memory Store (Supabase/JSON)           │           │
│  └──────────────────────────────────────────────┘           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐                       │
│  │  Slack   │ │  Notion  │ │  Email   │  External Integrations │
│  └──────────┘ └──────────┘ └──────────┘                       │
└───────────────────────────────────────────────────────────────┘
```

### Design Patterns Used

| Pattern | Where | Purpose |
|---------|-------|---------|
| **Template Method** | `BaseAgent.execute()` | Standardized agent lifecycle (idle → thinking → executing → done) |
| **Observer** | Agent status callbacks | Decoupled notification of agent state changes |
| **Strategy** | Agent specializations | Each agent encapsulates a different AI strategy |
| **Abstract Factory** | Agent creation in Orchestrator | Centralized agent instantiation |
| **Pub/Sub** | Message Bus | Decoupled inter-agent communication |
| **Mediator** | Orchestrator | Agents don't communicate directly, through orchestrator |
| **Chain of Responsibility** | Quality correction loop | Quality Agent → Correction → Re-execute → Re-validate |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Google Gemini API Key (free at [Google AI Studio](https://aistudio.google.com/apikey))

### 1. Clone & Setup

```bash
git clone https://github.com/YOUR_USERNAME/Corenexus-AI.git
cd Corenexus-AI

# Copy environment config
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 2. Backend Setup

```bash
cd Corenexus-AI
pip install -r requirements.txt
python -m backend.main
# Backend runs at http://localhost:8000
# API docs at http://localhost:8000/docs
```

### 3. Frontend Setup (separate terminal)

```bash
cd frontend
npm install
npm run dev
# Frontend runs at http://localhost:5173
```

### 4. Docker (One Command)

```bash
docker-compose up --build
# Everything runs at http://localhost:8000
```

---

## 📖 Usage

### Execute a Workflow

**Via Dashboard:**
1. Open http://localhost:5173
2. Type your workflow description in plain English
3. Click "Execute Workflow"
4. Watch agents work in real-time!

**Via API:**
```bash
curl -X POST http://localhost:8000/api/workflow/execute \
  -H "Content-Type: application/json" \
  -d '{"input": "Research competitors of FlowZint, analyze their pricing, and draft a comparison email"}'
```

### Chat with an Agent

```bash
curl -X POST http://localhost:8000/api/chat/research \
  -H "Content-Type: application/json" \
  -d '{"message": "What are the top web development frameworks in 2026?"}'
```

### Demo Scenarios

Corenexus AI includes 5 pre-built FlowZint demo scenarios:

1. 🏆 **Competitor Analysis** — Research competitors, analyze pricing, draft client email
2. 📋 **Project Brief Generator** — Auto-generate project briefs from requirements
3. 📝 **Content Strategy** — Marketing strategy and content calendar
4. 🔧 **Tech Stack Evaluation** — Compare technology stacks with analysis
5. 💬 **Support Automation** — Design AI support system with code

---

## 📁 Project Structure

```
Corenexus-AI/
├── backend/
│   ├── main.py              # FastAPI application entry point
│   ├── config.py            # Configuration management
│   ├── agents/              # AI Agent implementations
│   │   ├── base_agent.py    # Abstract base class (Template Method pattern)
│   │   ├── research_agent.py
│   │   ├── analysis_agent.py
│   │   ├── communication_agent.py
│   │   ├── code_agent.py
│   │   └── quality_agent.py
│   ├── engine/              # Core orchestration engine
│   │   ├── orchestrator.py  # Central coordinator (Mediator pattern)
│   │   ├── workflow_parser.py # NL → task pipeline parser
│   │   ├── message_bus.py   # Pub/Sub inter-agent messaging
│   │   └── memory_store.py  # Persistent workflow storage
│   ├── api/                 # HTTP & WebSocket endpoints
│   ├── integrations/        # Slack, Notion, Email integrations
│   ├── scheduler/           # Recurring workflow scheduler
│   └── demo/                # FlowZint demo scenarios
├── frontend/
│   └── src/
│       ├── App.jsx          # Root component
│       ├── components/      # React UI components
│       └── hooks/           # WebSocket, workflow state, auth
├── docs/                    # Architecture & API documentation
├── Dockerfile               # Multi-stage Docker build
├── docker-compose.yml       # Docker Compose config
└── render.yaml              # Render.com deployment config
```

---

## 🧪 Evaluation Criteria Alignment

| FlowZint Criteria | Weight | How Corenexus AI Maximizes It |
|---|---|---|
| **Model Innovation & Novelty** | 30% | Custom multi-agent architecture (NOT a framework), self-correction loop, NL workflow parsing — all built from scratch |
| **Real-World Applicability** | 25% | Solves FlowZint's actual business problems via demo scenarios (competitor analysis, project briefs, client emails) |
| **Technical Architecture** | 25% | 7 design patterns, clean code, async FastAPI, WebSocket, efficient Gemini API usage, Docker-ready |
| **Documentation Clarity** | 20% | 4 dedicated docs (ARCHITECTURE.md, API_REFERENCE.md, AGENT_DESIGN.md, DEMO_GUIDE.md), clean repo structure |

---

## 🔧 Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.11, FastAPI, WebSockets |
| **Frontend** | React 18, Vite, Tailwind CSS |
| **AI/LLM** | Google Gemini 1.5 Flash |
| **Visualization** | Recharts |
| **Database** | Supabase (PostgreSQL) / JSON fallback |
| **Scheduling** | APScheduler |
| **Integrations** | Slack Webhooks, Notion API, Resend |
| **Deployment** | Render.com, Docker |

---

## 📄 License

MIT License — see [LICENSE](LICENSE)

---

<div align="center">

**Built with 🤖 by Corenexus AI Team**<br/>
**For [FlowZint AI Hackathon 2026](https://flowzint.in/2026/ai/hackothon/)**

*"The future of AI starts here."*

</div>

# Corenexus AI — Demo Guide

## How to Run the Demo

This guide walks you through setting up and running the Corenexus AI demo for the FlowZint AI Hackathon judges.

---

## 1. Prerequisites

- [Python 3.11+](https://python.org)
- [Node.js 18+](https://nodejs.org)
- [Google Gemini API Key](https://aistudio.google.com/apikey) (FREE)

## 2. Quick Setup (5 minutes)

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/Corenexus-AI.git
cd Corenexus-AI

# 2. Setup environment
cp .env.example .env
# Edit .env → Add your GEMINI_API_KEY

# 3. Install Python dependencies
pip install -r requirements.txt

# 4. Install frontend dependencies
cd frontend && npm install && cd ..

# 5. Start backend (Terminal 1)
python -m backend.main

# 6. Start frontend (Terminal 2)
cd frontend && npm run dev
```

Open **http://localhost:5173** — you're ready!

---

## 3. Demo Script (Follow This!)

### 🔹 Part 1: Introduction (30 seconds)

**What to say:**
> "This is Corenexus AI — an Agentic Workflow Co-Pilot. It uses 5 specialized AI agents that work together autonomously. You describe a task in plain English, and the system breaks it down and executes it across multiple agents with a self-correction loop."

---

### 🔹 Part 2: Live Demo — Competitor Analysis (2 minutes)

**Step 1:** Open the dashboard. Show the agent panel — 5 agents all in "idle" state.

**Step 2:** Click the **🏆 Competitor Analysis** quick-start button.

**Step 3:** Click **Execute Workflow**.

**Step 4:** Point out the real-time agent visualization:
> "Watch the agents come alive — Research Agent starts thinking, then executing. Each agent lights up as it processes its part of the workflow."

**Step 5:** Show the Live Events feed:
> "You can see every step — the workflow is parsed into tasks, each agent executes, and the Quality Agent validates everything."

**Step 6:** When complete, expand the agent outputs:
> "Here's the research output, the analysis with data points, and the professional email draft — all generated autonomously."

---

### 🔹 Part 3: Agent Chat Mode (30 seconds)

**Step 1:** Switch to the **Agent Chat** tab.

**Step 2:** Select **Research Agent**.

**Step 3:** Type: *"What are the key challenges for Indian SaaS companies in 2026?"*

**Step 4:** Show the chat response.

> "Beyond workflows, you can also chat directly with any agent for quick questions."

---

### 🔹 Part 4: Analytics & Visualization (30 seconds)

**Step 1:** Switch to the **Analytics** tab.

**Step 2:** Show the system stats, agent usage charts, and quality outcomes.

> "The system tracks every execution — agent usage, quality pass rates, and workflow trends."

---

### 🔹 Part 5: Scheduled Workflows (20 seconds)

**Step 1:** Switch to **Schedules** tab.

**Step 2:** Click **New Schedule** and create a quick one.

> "Workflows can be scheduled to run automatically — daily, weekly, or on custom schedules."

---

## 4. FlowZint-Specific Demo Points

When presenting to FlowZint judges, emphasize these points:

### Why Corenexus AI Matters for FlowZint:

1. **Solves FlowZint's Sales Problem:** The competitor analysis workflow directly helps FlowZint sell more services by generating competitive intelligence.

2. **Automates Client Communication:** Drafting proposals, project briefs, and client emails — tasks FlowZint's team does daily — are now automated.

3. **Project Management Aid:** The project brief generator turns client requirements into structured project documents automatically.

4. **Technical Decision Making:** The tech stack evaluation helps FlowZint make informed technology choices.

5. **Scalable Architecture:** Built to handle enterprise workloads — could power FlowZint's own client-facing automation.

---

## 5. Key Talking Points for Judges

| Question | Answer |
|----------|--------|
| "Is this just a ChatGPT wrapper?" | No — it's a custom multi-agent system with 5 specialized agents, a self-correction loop, and workflow orchestration. No frameworks like CrewAI or LangGraph were used. |
| "How is this different from existing tools?" | The self-correction loop ensures quality. The NL workflow parser converts English into multi-step pipelines. The real-time dashboard shows agent collaboration. |
| "Can this scale?" | Yes — async architecture, Supabase for persistence, Docker deployment, and the modular agent system allows adding new agents easily. |
| "What's the technical highlight?" | 7 design patterns (Template Method, Observer, Strategy, Abstract Factory, Pub/Sub, Mediator, Chain of Responsibility) in a clean, extensible architecture. |
| "How does it handle errors?" | Quality Agent validates every output, triggers corrections, and the orchestrator tracks error rates. The system gracefully falls back to heuristic parsing if Gemini fails. |

---

## 6. Troubleshooting

| Issue | Solution |
|-------|----------|
| Backend won't start | Check Python 3.11+, run `pip install -r requirements.txt` |
| Frontend won't start | Check Node.js 18+, run `npm install` in frontend/ |
| Agents give mock responses | Add `GEMINI_API_KEY` to .env file |
| WebSocket not connecting | Ensure backend is running on port 8000 |
| Demo is slow | Reduce task complexity or use mock mode (remove API key) |

---

*Document Version: 1.0 | Last Updated: July 2026*

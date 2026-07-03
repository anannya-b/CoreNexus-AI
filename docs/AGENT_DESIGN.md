# Corenexus AI — Agent Design Document

## 1. Base Agent Architecture

All agents extend `BaseAgent` which implements the **Template Method** design pattern. This ensures a consistent lifecycle while allowing each agent to implement its own specialized logic.

### 1.1 Agent Lifecycle

```
┌──────┐    ┌──────────┐    ┌───────────┐    ┌──────┐
│ IDLE │───▶│ THINKING │───▶│ EXECUTING │───▶│ DONE │
└──────┘    └──────────┘    └───────────┘    └──────┘
                                │
                                ▼ (on error)
                           ┌────────┐
                           │ ERROR  │
                           └────────┘
```

### 1.2 BaseAgent Interface

```python
class BaseAgent(ABC):
    # Properties (override in subclass)
    role: AgentRole           # Unique identifier
    name: str                  # Display name
    description: str           # Short description
    temperature: float         # LLM temperature
    system_prompt: str         # Gemini system prompt

    # Template Method (DO NOT override)
    async def execute(task: AgentTask) -> AgentResult:
        # Handles: IDLE → THINKING → EXECUTING → DONE/ERROR
        # Calls: do_execute() — subclasses implement this

    # Abstract Method (MUST override)
    @abstractmethod
    async def do_execute(task: AgentTask) -> AgentResult:
        # Custom agent logic here

    # Direct Chat Mode
    async def chat(user_message: str, history: List[Dict]) -> str:
        # For Agent Chat Mode feature
```

---

## 2. Agent Specializations

### 2.1 Research Agent

**Role:** Information gathering and research

**How it works:**
1. Receives research query + optional URLs
2. If URLs provided: fetches web pages via `httpx` + parses with `BeautifulSoup`
3. Sends gathered content to Gemini for structured analysis
4. Outputs: summary, findings, data points, gaps, source citations

**Temperature:** 0.3 (factual accuracy > creativity)

**Key Innovation:** Multi-source web research with HTML parsing — not just LLM text generation

**Output Schema:**
```json
{
  "summary": "Key findings overview",
  "findings": [{"topic": "...", "data": "...", "source": "...", "confidence": 0.8}],
  "data_points": [{"name": "Competitor A", "price": 5000, "rating": 4.5}],
  "gaps": ["Pricing for enterprise tier unavailable"],
  "sources_used": ["web search", "AI analysis"],
  "overall_confidence": 0.8
}
```

---

### 2.2 Analysis Agent

**Role:** Data analysis, insight extraction, visualization data generation

**How it works:**
1. Receives research data from Research Agent (or direct input)
2. Sends to Gemini with analysis-specific system prompt
3. Generates: executive summary, key insights, comparisons, recommendations
4. Produces **chart_data** for visualization (Recharts)

**Temperature:** 0.4 (balanced — creative but accurate)

**Key Innovation:** Structured chart data output — the agent doesn't just analyze, it creates visualization-ready data structures

**Output Schema:**
```json
{
  "executive_summary": "2-3 sentence overview",
  "key_insights": [{"insight": "...", "impact": "high", "evidence": "..."}],
  "comparisons": [{"item": "Competitor A", "metrics": {"price": 5000}}],
  "recommendations": [{"action": "...", "priority": 1, "reasoning": "..."}],
  "chart_data": {
    "type": "bar",
    "title": "Competitor Pricing Comparison",
    "labels": ["Company A", "Company B", "Company C"],
    "values": [5000, 8000, 3000],
    "colors": ["#3374ff", "#8338ec", "#06d6a0"]
  }
}
```

---

### 2.3 Communication Agent

**Role:** Professional document and email drafting

**How it works:**
1. Receives analysis output + target audience + communication type
2. Generates: subject line, body content, HTML version, plain text version
3. Includes call-to-action and tone matching

**Temperature:** 0.6 (more creative for writing quality)

**Output Schema:**
```json
{
  "subject": "Competitive Analysis: Why FlowZint Leads the Market",
  "format": "email",
  "content": "Markdown body content...",
  "html_content": "<div>HTML email...</div>",
  "plain_text": "Plain text version...",
  "recipients": ["client"],
  "tone": "professional",
  "call_to_action": "Schedule a demo call",
  "word_count": 350
}
```

---

### 2.4 Code Agent

**Role:** Code generation, debugging, technical documentation

**How it works:**
1. Receives code task description + optional existing code
2. Supports: generate, debug, review, document modes
3. Outputs: code block, explanation, dependencies, complexity analysis

**Temperature:** 0.2 (low for code accuracy)

---

### 2.5 Quality Agent (Meta-Agent)

**Role:** Validate outputs from all other agents, trigger corrections

**How it works:**
1. Receives an agent's output + original task + agent role
2. Two-phase evaluation:
   - **AI Assessment:** Gemini evaluates accuracy, completeness, clarity, actionability, consistency
   - **Programmatic Checks:** Content length, error flags, confidence thresholds
3. Combined score determines: PASS or CORRECTION NEEDED
4. If failed: generates correction instructions → sends back to original agent

**Temperature:** 0.3 (consistent evaluation)

**Quality Criteria:**
| Criterion | Weight | What It Checks |
|-----------|--------|-----------------|
| Accuracy | 20% | Factual correctness and evidence |
| Completeness | 20% | All task aspects addressed |
| Clarity | 20% | Clear structure and readability |
| Actionability | 20% | Specific, usable insights |
| Consistency | 20% | Internal logical consistency |

**Self-Correction Loop:**
```
Agent Output → Quality Check → PASS → Continue
                           → FAIL → Correction Task → Re-execute → Re-check (max 2x)
```

---

## 3. Inter-Agent Communication

### 3.1 Message Format

```python
@dataclass
class AgentMessage:
    id: str                     # Unique message ID
    sender: str                 # Agent role name
    recipient: str              # Target or "orchestrator"
    message_type: str           # task_result, correction_request, status_update
    content: Dict[str, Any]     # Message payload
    parent_message_id: Optional[str]  # For correction chains
```

### 3.2 Data Flow Between Agents

```
Research Agent ──outputs──▶ Analysis Agent ──outputs──▶ Communication Agent
        │                       │                         │
        └───Quality validates────┘───Quality validates─────┘
```

---

## 4. Efficiency & API Optimization

| Optimization | Implementation |
|-------------|----------------|
| **Context Window** | Research content truncated to 3000 chars per source (max 5 sources) |
| **Temperature Tuning** | Each agent uses optimal temperature (0.2-0.6) |
| **Max Token Control** | 8192 token output limit per agent call |
| **Async Execution** | All API calls use `async/await` for non-blocking I/O |
| **Response Caching** | Memory store provides conversation history context |
| **Lazy Model Init** | Gemini model initialized only when first needed |
| **Retry Logic** | Max 2 quality retries per agent (prevents infinite loops) |

---

*Document Version: 1.0 | Last Updated: July 2026*

# Universal AI Agent Architecture - Documentation

**Author:** MiniMax Agent
**Date:** 2026-04-14
**Version:** 1.1.0

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Component Mapping](#component-mapping)
3. [Server Startup Sequence](#server-startup-sequence)
4. [Request & Response Flow](#request--response-flow)
5. [Implementation Details](#implementation-details)
6. [Azure AI Foundry Integration](#azure-ai-foundry-integration)
7. [API Reference](#api-reference)
8. [Deployment Guide](#deployment-guide)
9. [Troubleshooting](#troubleshooting)

---

## Architecture Overview

This implementation follows the **Universal AI Agent Architecture** pattern — a seven-layer pipeline that processes user input and generates intelligent responses using Azure AI Foundry (Azure OpenAI) as the LLM backend.

> **Note:** The pipeline is implemented in pure Python (FastAPI + httpx). LangGraph is listed as a dependency but is **not used** in the current codebase. All orchestration is done directly in `agent/agent.py`.

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           USER INPUT                                      │
│                    (POST /api/chat — JSON body)                          │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     GUARDRAILS & SAFETY                                  │
│         Content filter · Rate limiter · Approval gate                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        PERCEPTION LAYER                                  │
│         Intent detection · Entity extraction · Sentiment analysis        │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         MEMORY SYSTEM                                    │
│  ┌─────────────────────┐    ┌─────────────────────────────────────┐     │
│  │   SHORT-TERM MEMORY │◄──►│        LONG-TERM MEMORY            │     │
│  │  (in-memory buffer) │    │  (vector store — stub in POC)      │     │
│  └─────────────────────┘    └─────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│               REASONING ENGINE  ←→  AZURE AI FOUNDRY LLM                │
│        Chain-of-Thought / ReAct / Plan-and-Execute (default: ReAct)     │
│                                                                          │
│   ┌──────────────────────────────────────────┐                          │
│   │  Goal achieved? ──YES──► respond & exit  │                          │
│   │         NO ↓                             │                          │
│   │  Can answer directly? ──YES──► LLM call  │  ◄── most queries here  │
│   │         NO ↓                             │                          │
│   │  Needs external action → Planning        │                          │
│   └──────────────────────────────────────────┘                          │
└─────────────────────────────────────────────────────────────────────────┘
                                    │ (only for external actions)
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       PLANNING MODULE                                    │
│            Decompose goal into PlanStep sequence                         │
│     [Step 1] ──► [Step 2] ──► [Step 3] ──► ...                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                   TOOL EXECUTION / ACTION LAYER                         │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌──────────┐  │
│  │  MCP   │ │  API   │ │  CODE  │ │   DB   │ │ FILES  │ │  SEARCH  │  │
│  └────────┘ └────────┘ └────────┘ └────────┘ └────────┘ └──────────┘  │
│                    Results feed back to Reasoning Engine                 │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    OBSERVABILITY LAYER                                   │
│           Traces · Logs · Metrics · Latency (wraps every step)          │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                              USER RESPONSE
                        (JSON — output, session_id,
                         reasoning_trace, tool_results)
```

---

## Component Mapping

### 1. Perception Layer

**File:** `backend/agent/perception.py`

**Purpose:** Normalize and understand raw user input before it reaches the LLM.

**Key functions:**
- `perceive(input, context)` — main entry point
- `_clean_input()` — strip/normalize text
- `_detect_intent()` — classify primary intent (question, command, …)
- `_extract_entities()` — pull emails, URLs, dates, locations
- `_analyze_sentiment()` — neutral / positive / negative

```python
perceived = perception_layer.perceive("What's the weather in New York?")
# {
#   "intent": {"primary": "question", "confidence": 0.9},
#   "entities": [{"type": "location", "value": "New York"}],
#   "sentiment": "neutral",
#   "cleaned_input": "What's the weather in New York?"
# }
```

---

### 2. Memory System

**File:** `backend/agent/memory.py`

**Components:**

| Memory | Implementation | Status |
|--------|---------------|--------|
| Short-term | In-memory Python list (conversation buffer) | Active |
| Long-term | Vector store via ChromaDB + episodic store | Stub (POC) |
| Session store | Redis | Stub (POC) |

`MemoryManager` exposes:
- `initialize_session(session_id, user_id)`
- `add_user_message(message)` / `add_assistant_message(message)`
- `retrieve_context(query)` → `{short_term, long_term}`
- `get_conversation_history(limit)`

Short-term context is passed as the conversation history in every LLM call.

---

### 3. Reasoning Engine / LLM

**File:** `backend/agent/reasoning.py`

**Purpose:** Decide what to do next and call Azure AI Foundry when needed.

**Reasoning modes** (set in `AIAgent.__init__`, default: `ReAct`):

| Mode | Constant | Description |
|------|----------|-------------|
| Chain-of-Thought | `ReasoningMode.CHAIN_OF_THOUGHT` | Step-by-step reasoning trace |
| ReAct | `ReasoningMode.REACT` | Interleaved reasoning + action (default) |
| Plan-and-Execute | `ReasoningMode.PLAN_AND_EXECUTE` | Plan first, then execute |

**Routing logic in `_check_can_answer_directly()`:**
- Returns `True` (go to LLM) for **all queries** unless the task contains an explicit external-action verb: `book`, `order`, `send`, `buy`, `schedule`, `purchase`.
- In practice, nearly every user message is answered via a direct LLM call.

**LLM Client — `AzureLLMClient`:**

```python
# POST https://<endpoint>/openai/deployments/<deployment>/chat/completions
# Header: api-key: <AZURE_API_KEY>
# Query:  api-version=<AZURE_API_VERSION>

client.chat(messages, max_tokens=1000, temperature=0.7)  # → str
client.generate(prompt)                                   # → str
client.generate_with_context(system, user, context)       # → str
```

Config is loaded at module init: env vars take precedence over `azure.yaml`.

---

### 4. Planning Module

**File:** `backend/agent/planning.py`

**Purpose:** Break a complex goal into sequential `PlanStep` objects when tools are needed.

**Key classes:**
- `PlanStep` — single step with `tool`, `status`, `dependencies`
- `ExecutionPlan` — ordered list of steps; tracks `is_complete()`, `has_failed_steps()`
- `PlanningModule` — `create_plan()`, `get_next_action()`, `should_retry()`

Only triggered when `_check_can_answer_directly()` returns `False` (external actions like booking/ordering).

---

### 5. Tool Execution / Action Layer

**File:** `backend/agent/tools.py` — class `ToolExecutionLayer`

**Available tools:**

| Tool name | Purpose |
|-----------|---------|
| `mcp` | Model Context Protocol — context management |
| `api_caller` | Generic HTTP API calls |
| `code_executor` | Execute code snippets |
| `database_query` | Run database queries |
| `file_reader` | Read files from the filesystem |
| `github` | GitHub API operations |
| `search` | Web / knowledge search |
| `calculator` | Math computations |

```python
result = tool_execution_layer.execute_tool("search", query="AI news today")
# ToolResult(tool_name="search", success=True, result=[...], execution_time_ms=234)
```

Results are fed back into the reasoning loop and synthesized by `_generate_final_output()` via an LLM call.

---

### 6. Observability Layer

**File:** `backend/agent/observability.py` — singleton `observability_layer`

**Capabilities:**
- `start_trace(name)` / `end_trace(trace)` — distributed tracing
- `log(level, message, source, **kwargs)` — structured logging
- `record_metric(name, value, unit)` — counters, latencies, costs
- `get_observability_summary()` — returned in every `/api/chat` response under `metrics`

Every pipeline step is wrapped in its own trace span (perception, memory, reasoning, planning, tool execution).

---

### 7. Guardrails & Safety

**File:** `backend/agent/safety.py` — singleton `guardrails`

**Checks run on every request before anything else:**
1. Content filter — blocks restricted/harmful content
2. Rate limiter — per-user and per-session request limits
3. Approval gate — flag for human-in-the-loop on sensitive ops

If any check fails, the request is rejected immediately with `error_type: "safety_violation"` and no LLM call is made.

---

## Server Startup Sequence

When you run `python main.py` (or `uvicorn main:app`), Python executes the following steps **once** before the server accepts any request. All singletons are created at import time — no lazy initialization.

```
python main.py
  │
  ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ Startup Step 1 │ Load environment — main.py                              │
│                 load_dotenv()                                            │
│                 Reads backend/.env into os.environ:                      │
│                   AZURE_API_KEY, AZURE_ENDPOINT,                         │
│                   AZURE_DEPLOYMENT_NAME, AZURE_API_VERSION               │
│                 Must run BEFORE any agent module is imported             │
└──────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ Startup Step 2 │ Import agent modules — main.py                          │
│                 from agent.agent import ai_agent                         │
│                 This triggers Python to load every agent sub-module      │
└──────────────────────────────────────────────────────────────────────────┘
  │
  │  (module-level code runs in import order)
  │
  ├──► reasoning.py (loaded first via agent.py imports)
  │    ┌────────────────────────────────────────────────────────────────┐
  │    │ Startup Step 3 │ Build Azure LLM client                        │
  │    │                 _load_azure_config()                           │
  │    │                 • Reads env vars (AZURE_API_KEY, etc.)         │
  │    │                 • Falls back to config/azure.yaml if missing   │
  │    │                 azure_llm_client = AzureLLMClient(             │
  │    │                     api_key, endpoint,                         │
  │    │                     deployment_name, api_version)              │
  │    │                 reasoning_engine = ReasoningEngine(            │
  │    │                     llm_client=azure_llm_client,               │
  │    │                     reasoning_mode=ReasoningMode.REACT)        │
  │    └────────────────────────────────────────────────────────────────┘
  │
  ├──► memory.py
  │    ┌────────────────────────────────────────────────────────────────┐
  │    │ Startup Step 4 │ Init memory manager singleton                 │
  │    │                 memory_manager = MemoryManager()               │
  │    │                 • ShortTermMemory() — in-memory list,          │
  │    │                   max 10 conversation turns                    │
  │    │                 • LongTermMemory()  — in-memory list,          │
  │    │                   (ChromaDB/Redis are stubs in this POC)       │
  │    └────────────────────────────────────────────────────────────────┘
  │
  ├──► tools.py
  │    ┌────────────────────────────────────────────────────────────────┐
  │    │ Startup Step 5 │ Instantiate all tools                         │
  │    │                 tool_execution_layer = ToolExecutionLayer()    │
  │    │                 Registers 8 tool instances in a dict:          │
  │    │                   mcp, api_caller, code_executor,              │
  │    │                   database_query, file_reader, github,         │
  │    │                   search, calculator                           │
  │    └────────────────────────────────────────────────────────────────┘
  │
  ├──► observability.py
  │    ┌────────────────────────────────────────────────────────────────┐
  │    │ Startup Step 6 │ Init observability singleton                  │
  │    │                 observability_layer = ObservabilityLayer()     │
  │    │                 • Empty traces dict  {}                        │
  │    │                 • Empty logs list    []                        │
  │    │                 • Empty metrics list []                        │
  │    └────────────────────────────────────────────────────────────────┘
  │
  ├──► safety.py
  │    ┌────────────────────────────────────────────────────────────────┐
  │    │ Startup Step 7 │ Init guardrails singleton                     │
  │    │                 guardrails = Guardrails()                      │
  │    │                 • ContentFilter()  — compiles regex patterns   │
  │    │                   for restricted content at init time          │
  │    │                 • RateLimiter()    — 60 req/min, 100k tok/min  │
  │    │                 • ApprovalGate()   — pending_approvals = {}    │
  │    └────────────────────────────────────────────────────────────────┘
  │
  ├──► planning.py
  │    ┌────────────────────────────────────────────────────────────────┐
  │    │ Startup Step 8 │ Init planning singleton                       │
  │    │                 planning_module = PlanningModule()             │
  │    │                 • current_plan = None                          │
  │    └────────────────────────────────────────────────────────────────┘
  │
  ├──► perception.py
  │    ┌────────────────────────────────────────────────────────────────┐
  │    │ Startup Step 9 │ Init perception singleton                     │
  │    │                 perception_layer = PerceptionLayer()           │
  │    └────────────────────────────────────────────────────────────────┘
  │
  └──► agent.py (after all sub-modules loaded)
       ┌────────────────────────────────────────────────────────────────┐
       │ Startup Step 10 │ Create AIAgent singleton                     │
       │                  ai_agent = AIAgent()                          │
       │                  __init__ creates its own component instances: │
       │                                                                │
       │  self.perception   = PerceptionLayer()                        │
       │  self.memory       = MemoryManager()                           │
       │  self.reasoning    = ReasoningEngine(                          │
       │                          llm_client=azure_llm_client,  ◄──────┤
       │                          mode=ReasoningMode.REACT)             │ uses the
       │  self.planning     = PlanningModule()                          │ singleton
       │  self.tools        = ToolExecutionLayer()                      │ LLM client
       │  self.observability= ObservabilityLayer()                      │
       │  self.guardrails   = Guardrails()                              │
       │  self.max_iterations = 10                                      │
       │  self.session_id   = None  (set on first request)             │
       └────────────────────────────────────────────────────────────────┘
  │
  ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ Startup Step 11 │ FastAPI app setup — main.py                            │
│                  Creates FastAPI() instance                              │
│                  Attaches CORSMiddleware (allow_origins=["*"])           │
│                  Registers all route handlers:                           │
│                    POST /api/chat                                        │
│                    GET  /api/history/{session_id}                        │
│                    POST /api/reset                                       │
│                    GET  /api/health                                      │
│                    GET  /api/metrics                                     │
│                    GET  /api/tools                                       │
│                    POST /api/feedback                                    │
└──────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌──────────────────────────────────────────────────────────────────────────┐
│ Startup Step 12 │ Uvicorn binds and listens                              │
│                  uvicorn.run("main:app", host="0.0.0.0", port=8000)     │
│                  Server is ready to accept requests                      │
└──────────────────────────────────────────────────────────────────────────┘
```

### Key startup facts

| Fact | Detail |
|------|--------|
| `load_dotenv()` order | Must run before any `agent.*` import — env vars are read at module level during import |
| No Azure call at startup | `AzureLLMClient` is constructed but **no HTTP request** is made until the first `/api/chat` |
| No startup health check | The server has no liveness probe or Azure ping on boot — a misconfigured endpoint only fails on the first request |
| Session is `None` at boot | `ai_agent.session_id = None` until the first message arrives and `initialize_session()` is called |
| All singletons are in-memory | No Redis, no ChromaDB connections are opened at startup (they are stubs) |
| Regex compiled once | `ContentFilter` compiles all restricted-content patterns at import time, not per-request |

---

## Request & Response Flow

Below is the complete numbered flow for a `POST /api/chat` request.

```
CLIENT
  │
  │  POST /api/chat
  │  { "message": "Explain quantum entanglement",
  │    "session_id": "abc123", "user_id": "u1" }
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 1 │ FastAPI — main.py                                      │
│         Receives request, validates Pydantic model             │
│         Calls ai_agent.process_message(message, session_id,    │
│                                        user_id)                │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 2 │ Session Init — agent.py                               │
│         If session_id differs from current, calls              │
│         initialize_session() to set up MemoryManager          │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 3 │ Guardrails — safety.py                                │
│         guardrails.check_input(message, user_id, session_id)  │
│         • Content filter                                       │
│         • Rate limit check                                     │
│         If not all_passed → return safety error response       │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 4 │ Memory Write — memory.py                              │
│         memory.add_user_message(message)                       │
│         Appends to short-term conversation buffer              │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 5 │ State Init — state.py                                 │
│         create_initial_state(session_id, user_id, message)    │
│         Builds AgentState TypedDict for this request          │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 6 │ Perception Layer — perception.py                      │
│         perception.perceive(message, context=short_term)      │
│         → perceived_input:                                     │
│           { intent, entities, sentiment, cleaned_input }      │
│         State updated: state["perceived_input"]               │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 7 │ Memory Retrieval — memory.py                          │
│         memory.short_term.to_dict() → short_term context      │
│         memory.long_term.retrieve_memories(task, top_k=5)     │
│         State updated: state["short_term_memory"],            │
│                        state["long_term_memory"]              │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 8 │ Reasoning Engine — reasoning.py                       │
│         reasoning.think(task, context, perception, memory)    │
│                                                                │
│         Internal decision tree:                               │
│         8a. _check_goal_achieved() → False (first pass)      │
│         8b. _check_can_answer_directly()                      │
│             • No external action verb → True (most queries)  │
│             • External verb (book/order/…) → False           │
│                                                                │
│         Result: state["can_answer_directly"] = True/False     │
└────────────────────────────────────────────────────────────────┘
  │
  ├─── can_answer_directly = TRUE ──────────────────────────────┐
  │                                                              ▼
  │                                         ┌─────────────────────────────────┐
  │                                         │ Step 9a │ Direct LLM Call        │
  │                                         │  _answer_directly()             │
  │                                         │  Builds messages list from      │
  │                                         │  short-term conversation buffer  │
  │                                         │  Calls AzureLLMClient.chat()    │
  │                                         │  POST → Azure AI Foundry        │
  │                                         │  (gpt-4.1, api-version          │
  │                                         │   2024-08-01-preview)           │
  │                                         │  → LLM response string          │
  │                                         └─────────────────────────────────┘
  │                                                              │
  │                                                              ▼
  │                                                         Step 13 ─►
  │
  └─── can_answer_directly = FALSE ────────────────────────────┐
                                                               ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 9b │ Planning Module — planning.py                        │
│          planning.create_plan(goal, context)                  │
│          Builds ExecutionPlan with PlanStep sequence          │
│          State updated: state["execution_plan"]               │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 10 │ Tool Execution Loop — tools.py                       │
│          For each pending PlanStep:                            │
│          10a. planning.get_next_action(plan) → next_action    │
│          10b. tools.execute_tool(tool_name, **metadata)       │
│          10c. Record ToolResult in state["tool_results"]      │
│          10d. Mark step completed / failed                     │
│          10e. If failed & should_retry → repeat step          │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 11 │ Final Output Generation — agent.py                   │
│          _generate_final_output()                              │
│          Builds messages with tool results appended            │
│          Calls AzureLLMClient.chat() to synthesize answer     │
│          → synthesized LLM response string                    │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 12 │ Memory Write — memory.py                             │
│          memory.add_assistant_message(output)                 │
│          Appends assistant reply to short-term buffer         │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
┌────────────────────────────────────────────────────────────────┐
│ Step 13 │ Format Response — agent.py                           │
│          _format_response(state, trace)                        │
│          Closes observability trace                            │
│          Returns structured dict                              │
└────────────────────────────────────────────────────────────────┘
  │
  ▼
CLIENT receives:
{
  "success": true,
  "output": "Quantum entanglement is...",
  "session_id": "abc123",
  "reasoning_trace": [...],
  "tool_results": [...],
  "metrics": { ... }
}
```

---

## Implementation Details

### State Management

**File:** `backend/agent/state.py`

`AgentState` is a TypedDict that is created once per request and mutated as it passes through each layer:

```python
AgentState = {
    "session_id": str,
    "user_id": str,
    "current_task": str,          # the raw user message
    "messages": [...],            # conversation history
    "perceived_input": {...},     # Perception Layer output
    "short_term_memory": {...},   # Memory System — short-term
    "long_term_memory": [...],    # Memory System — long-term
    "reasoning_result": {...},    # Reasoning Engine output
    "can_answer_directly": bool,  # routing flag
    "goal_achieved": bool,
    "execution_plan": {...},      # Planning Module output
    "tool_results": [...],        # Tool Execution output
    "reasoning_trace": [...],     # CoT steps
    "output": str,                # final response
}
```

Helper functions in `state.py`:
- `create_initial_state(session_id, user_id, message)` — factory
- `add_reasoning_step(state, thought, action)` — append to trace
- `add_tool_result(state, tool_name, result, success)` — append tool output
- `set_final_output(state, output, goal_achieved)` — mark done

### LLM Routing Summary

```
Every request
    └── _check_can_answer_directly()
            │
            ├── Task has no external action verb
            │   → True → _answer_directly()
            │              └── AzureLLMClient.chat(conversation_history)
            │
            └── Task contains: book/order/send/buy/schedule/purchase
                → False → Planning → Tools → _generate_final_output()
                                                └── AzureLLMClient.chat(history + tool_results)
```

---

## Azure AI Foundry Integration

### Configuration Loading (`reasoning.py` — `_load_azure_config()`)

Environment variables are checked first; `azure.yaml` is used as a fallback:

```
Priority 1: Environment variables
  AZURE_API_KEY
  AZURE_ENDPOINT
  AZURE_DEPLOYMENT_NAME
  AZURE_API_VERSION

Priority 2: backend/config/azure.yaml
  azure_openai:
    api_key: "..."
    endpoint: "..."
    deployment_name: "..."
    api_version: "..."
```

Set credentials in `backend/.env` (loaded by `load_dotenv()` in `main.py` before any agent imports):

```env
AZURE_API_KEY=your-key
AZURE_ENDPOINT=https://your-resource.cognitiveservices.azure.com/
AZURE_DEPLOYMENT_NAME=gpt-4.1
AZURE_API_VERSION=2024-08-01-preview
```

### HTTP Request Format

`AzureLLMClient.chat()` makes a direct `httpx.POST`:

```
POST {AZURE_ENDPOINT}/openai/deployments/{DEPLOYMENT}/chat/completions
     ?api-version={API_VERSION}

Headers:
  api-key: {AZURE_API_KEY}
  Content-Type: application/json

Body:
  {
    "messages": [...],
    "max_tokens": 1000,
    "temperature": 0.7
  }

Response (parsed):
  response["choices"][0]["message"]["content"]  →  str
```

---

## API Reference

### POST `/api/chat`

**Request:**
```json
{
    "message": "Explain quantum entanglement",
    "session_id": "abc123",
    "user_id": "user42"
}
```

**Response:**
```json
{
    "success": true,
    "output": "Quantum entanglement is a phenomenon...",
    "session_id": "abc123",
    "reasoning_trace": [
        {"step": 1, "thought": "Routing to LLM for direct response", "action": "ANSWER_DIRECT"}
    ],
    "tool_results": [],
    "metrics": { "traces": 5, "logs": 12, "metrics_count": 3 }
}
```

### GET `/api/history/{session_id}`

Returns conversation messages for the given session.

### POST `/api/reset`

```json
{ "session_id": "abc123" }
```

Reinitializes the session (clears short-term memory).

### GET `/api/health`

Returns `status`, `timestamp`, `version`, and observability summary.

### GET `/api/metrics`

Returns full observability summary (traces, logs, metrics).

### GET `/api/tools`

Returns list of available tool names and count.

---

## Deployment Guide

### Prerequisites

- Python 3.10+
- Node.js 18+
- Azure AI Foundry resource with a deployed model

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure credentials
cp .env.example .env   # then fill in values

# Run locally (port 8000)
python main.py
```

**Dependencies** (`requirements.txt`):
```
fastapi
uvicorn
pydantic
python-dotenv
python-multipart
httpx
pyyaml
```

### Frontend (active — `frontend/`)

```bash
cd frontend
npm install
npm run dev      # dev server at http://localhost:3000
npm run build    # production build
```

Set `REACT_APP_API_URL=http://localhost:8000` in `frontend/.env`.

### Frontend (TypeScript scaffold — `ai-agent-frontend/`)

```bash
cd ai-agent-frontend
pnpm install
pnpm dev         # dev server
pnpm build       # TypeScript check + Vite build
pnpm lint        # ESLint
```

This scaffold (shadcn/ui + Radix UI + Tailwind) is not yet wired to the backend.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| `NoneType has no attribute 'chat'` | `llm_client` not passed to `ReasoningEngine` | Ensure `AIAgent.__init__` imports and passes `azure_llm_client` |
| `401 Unauthorized` from Azure | Wrong `AZURE_API_KEY` | Check `.env`; ensure `load_dotenv()` runs before agent imports |
| `404 Not Found` from Azure | Wrong endpoint or deployment name | Verify `AZURE_ENDPOINT` and `AZURE_DEPLOYMENT_NAME` |
| `ResolutionImpossible` on `pip install` | Outdated pinned versions in `requirements.txt` | Use unpinned packages as in the current `requirements.txt` |
| `Missing script: "start"` | `frontend/` uses Vite, not CRA | Use `npm run dev` not `npm start` |
| Safety check failed | Input triggered content filter | Review input; check `backend/agent/safety.py` rules |
| Session state lost between requests | Different `session_id` sent | Pass the same `session_id` returned in the first response |

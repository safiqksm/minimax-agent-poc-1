# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Universal AI Agent POC consisting of:
- **Python FastAPI backend** with a LangGraph-based agent pipeline
- **JavaScript frontend** (`frontend/`) — simple React + Vite + Axios UI
- **TypeScript frontend** (`ai-agent-frontend/`) — shadcn/ui + Radix UI + Tailwind scaffold (starter state, mostly unused)

The active frontend is `frontend/`. The `ai-agent-frontend/` directory is a separate scaffold that appears not yet wired to the backend.

---

## Commands

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run (port 8000)
python main.py
```

Required environment variables:
```bash
export AZURE_API_KEY="your-key"
export AZURE_ENDPOINT="https://your-resource.openai.azure.com"

# Optional: LangSmith tracing
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_API_KEY="your-langsmith-key"
```

Azure credentials also read from `backend/config/azure.yaml`.

### Frontend (`frontend/`)

```bash
cd frontend
npm install
npm start        # dev server at http://localhost:3000
npm run build    # production build
```

Copy `frontend/.env.example` → `frontend/.env` and set `REACT_APP_API_URL=http://localhost:8000` if needed.

### Frontend (`ai-agent-frontend/`)

```bash
cd ai-agent-frontend
pnpm install
pnpm dev         # dev server
pnpm build       # TypeScript check + Vite build
pnpm lint        # ESLint
```

---

## Agent Architecture

All agent code lives in `backend/agent/`. The pipeline executes sequentially per request:

```
POST /api/chat
  └── AIAgent.process_message()  [agent/agent.py]
        1. Guardrails.check_input()       [safety.py]   — content filter, rate limit
        2. PerceptionLayer.perceive()     [perception.py] — intent detection, entity extraction
        3. MemoryManager.retrieve_context()[memory.py]   — short-term (conversation) + long-term (vector)
        4. ReasoningEngine.think()        [reasoning.py] — CoT / ReAct / Plan-and-Execute decision
           ├── can_answer_directly → respond immediately
           └── needs tools:
               5. PlanningModule.create_plan() [planning.py] — decompose into PlanStep sequence
               6. ToolExecutionLayer.execute_tool() [tools.py] — MCP, API, code, DB, files, search
        7. ObservabilityLayer              [observability.py] — traces, logs, metrics throughout
```

**State:** `AgentState` TypedDict (`state.py`) flows through every layer. Key fields: `messages`, `perceived_input`, `short_term_memory`, `long_term_memory`, `reasoning_trace`, `execution_plan`, `tool_results`, `output`.

**Singleton:** `ai_agent = AIAgent()` is instantiated at module level in `agent.py` and imported by `main.py`.

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/chat` | Main agent entry point |
| GET | `/api/history/{session_id}` | Conversation history |
| POST | `/api/reset` | Reset a session |
| GET | `/api/health` | Health + observability summary |
| GET | `/api/metrics` | Full observability metrics |
| GET | `/api/tools` | Available tool list |

### Memory

`MemoryManager` (`memory.py`) wraps:
- **Short-term**: conversation buffer / working state (in-memory)
- **Long-term**: vector store via ChromaDB + episodic memory (requires Redis)

### Tools

All tools live in `backend/agent/tools.py` under `ToolExecutionLayer`. Available tools: `mcp`, `api_caller`, `code_executor`, `database_query`, `file_reader`, `github`, `search`, `calculator`.

### Reasoning Modes

`ReasoningEngine` (`reasoning.py`) supports three modes set at `AIAgent.__init__`: `ReasoningMode.COT`, `ReasoningMode.REACT` (default), `ReasoningMode.PLAN_AND_EXECUTE`.

---

## Key Dependencies

| Layer | Package |
|-------|---------|
| Agent orchestration | `langgraph==0.0.20` |
| LLM | `langchain-openai` → Azure OpenAI |
| Vector memory | `chromadb` |
| Session memory | `redis` |
| API server | `fastapi` + `uvicorn` |
| Tracing | `langsmith`, `opentelemetry` |
| Frontend (JS) | React 18, Vite, Axios |
| Frontend (TS) | React 18, Vite, Tailwind, Radix UI, shadcn/ui |

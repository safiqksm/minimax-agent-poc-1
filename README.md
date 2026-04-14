# AI Agent Architecture - Implementation Guide

**Author:** MiniMax Agent
**Purpose:** Implementation of Universal AI Agent Architecture using React + Python LangGraph + Azure

---

## Project Overview

This project implements a universal AI Agent architecture that follows the pattern shown in the architecture diagram. The system consists of:

1. **React Frontend** - User interface for interacting with the AI agent
2. **Python LangGraph Backend** - Agent orchestration engine
3. **Azure Cloud Foundry Integration** - LLM model hosting

---

## Architecture Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           USER INPUT                                      │
│                    (Text, API calls, Events)                              │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        PERCEPTION LAYER                                  │
│                    (Perceive - Process Input)                            │
│  - Input parsing, intent detection, context extraction                   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         MEMORY SYSTEM                                    │
│  ┌─────────────────────┐    ┌─────────────────────────────────────┐     │
│  │   SHORT-TERM MEMORY │◄──►│        LONG-TERM MEMORY            │     │
│  │  - Conversation     │    │  - Vector Store                    │     │
│  │    Context          │    │  - Episodic Memory                 │     │
│  │  - Working State    │    │  - Learned Patterns               │     │
│  └─────────────────────┘    └─────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                   REASONING ENGINE / LLM                                 │
│           (Think - Chain-of-Thought / ReAct / Plan-and-Execute)         │
│  ┌──────────────────────────────────────────────────────────────┐       │
│  │                    GOAL ACHIEVED?                             │       │
│  │                     YES ─────────► OUTPUT                     │       │
│  │                      NO                                      │       │
│  └──────────────────────────────────────────────────────────────┘       │
│                                    │                                      │
│                                    ▼                                      │
│  ┌──────────────────────────────────────────────────────────────┐       │
│  │                  CAN I ANSWER DIRECTLY?                       │       │
│  │                   YES ─────────► OUTPUT                       │       │
│  │                    NO                                       │       │
│  └──────────────────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       PLANNING MODULE                                    │
│              (Plan - Break Goal into Sub-tasks)                         │
│     [Step 1] ──► [Step 2] ──► [Step 3] ──► ...                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                   TOOL EXECUTION / ACTION LAYER                        │
│                         (Act)                                           │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐    │
│  │   MCP    │  │   API   │  │  CODE   │  │   DB    │  │  FILES  │    │
│  │  Model   │  │  Calls   │  │  Exec   │  │ Queries │  │ System  │    │
│  │ Context  │  │          │  │         │  │         │  │         │    │
│  │ Protocol │  │          │  │         │  │         │  │         │    │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘  └─────────┘    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    OBSERVABILITY LAYER                                   │
│     (Observe - Traces, Logs, Metrics, Cost, Latency)                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                              FEEDBACK LOOP
                                    │
                    (Results feed back to Reasoning Engine)
```

---

## Component Mapping to Diagram

### 1. Perception Layer
- **File:** `backend/agent/perception.py`
- **Purpose:** Process and understand user input
- **Functions:**
  - `parse_input()` - Parse raw user input
  - `extract_intent()` - Detect user intent
  - `extract_entities()` - Extract key entities

### 2. Memory System
- **Files:**
  - `backend/agent/memory/short_term.py`
  - `backend/agent/memory/long_term.py`
- **Purpose:** Store and retrieve conversation context
- **Components:**
  - Short-term: Conversation buffer, working state
  - Long-term: Vector embeddings, episodic memory

### 3. Reasoning Engine
- **File:** `backend/agent/reasoning.py`
- **Purpose:** LLM-powered decision making
- **Approaches:**
  - Chain-of-Thought (CoT)
  - ReAct (Reasoning + Acting)
  - Plan-and-Execute

### 4. Planning Module
- **File:** `backend/agent/planning.py`
- **Purpose:** Break complex goals into actionable steps
- **Functions:**
  - `decompose_task()` - Split task into subtasks
  - `prioritize_steps()` - Order subtasks
  - `create_execution_plan()` - Generate step sequence

### 5. Tool Execution Layer
- **Files:** `backend/agent/tools/*.py`
- **Available Tools:**
  - MCP (Model Context Protocol)
  - API calls
  - Code execution
  - Database queries
  - File system operations
  - External services (GitHub, etc.)

### 6. Observability Layer
- **File:** `backend/observability/`
- **Components:**
  - Tracing (LangSmith integration)
  - Logging
  - Metrics collection
  - Cost tracking
  - Latency monitoring

### 7. Guardrails & Safety
- **File:** `backend/safety/guardrails.py`
- **Features:**
  - Input validation
  - Content filtering
  - Rate limiting
  - Approval gates
  - Human-in-the-loop checkpoints

---

## Technology Stack

### Backend
- **Language:** Python 3.10+
- **Framework:** LangGraph
- **LLM Provider:** Azure OpenAI (placeholder configuration)
- **Memory:** Redis + ChromaDB
- **Monitoring:** LangSmith, OpenTelemetry

### Frontend
- **Framework:** React 18 (JavaScript)
- **Styling:** Tailwind CSS
- **HTTP Client:** Axios
- **State Management:** React Context + Hooks

---

## Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- Azure Cloud Foundry CLI
- Azure subscription (for model deployment)

### Installation

#### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### Frontend Setup
```bash
cd frontend
npm install
```

### Configuration

#### Azure Settings
Update `backend/config/azure.yaml` with your Azure credentials:
```yaml
azure:
  api_key: "your-api-key"
  endpoint: "https://your-resource.openai.azure.com"
  api_version: "2024-02-01"
  deployment_name: "gpt-4"
```

#### Environment Variables
```bash
# Backend
export AZURE_API_KEY="your-key"
export AZURE_ENDPOINT="https://your-resource.openai.azure.com"

# Frontend
export REACT_APP_API_URL="http://localhost:8000"
```

### Running the Application

#### Start Backend
```bash
cd backend
python main.py
```

#### Start Frontend
```bash
cd frontend
npm start
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat` | Send message to agent |
| GET | `/api/history` | Get conversation history |
| POST | `/api/reset` | Reset conversation |
| GET | `/api/health` | Health check |

---

## Deployment to Azure Cloud Foundry

### Backend Deployment
```bash
cd backend
cf push ai-agent-backend -p . -b python_buildpack
```

### Frontend Deployment
Build and deploy static files to Azure Static Web Apps or any static hosting.

---

## Observability

### LangSmith Integration
Set environment variable:
```bash
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_API_KEY="your-langsmith-key"
```

### Custom Metrics
The system tracks:
- Request latency
- Token usage
- Tool execution time
- Goal completion rate

---

## License

MIT License - See LICENSE file for details

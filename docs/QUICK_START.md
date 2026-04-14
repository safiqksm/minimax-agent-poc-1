# Quick Start Guide

**Author:** MiniMax Agent

---

## Prerequisites

- Python 3.10 or higher
- Node.js 18 or higher
- npm or yarn
- Azure subscription (for LLM access)

---

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd ai-agent-architecture
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure Azure credentials
# Edit config/azure.yaml with your Azure OpenAI credentials
```

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Configure API URL
cp .env.example .env
# Edit .env if backend runs on different port
```

---

## Running the Application

### Start Backend

```bash
cd backend
source venv/bin/activate

# Set environment variables
export AZURE_API_KEY="your-azure-api-key"
export AZURE_ENDPOINT="https://your-resource.openai.azure.com"

# Run server
python main.py
```

Backend will be available at: `http://localhost:8000`

### Start Frontend

```bash
cd frontend
npm start
```

Frontend will be available at: `http://localhost:3000`

---

## Testing the Agent

1. Open the frontend at `http://localhost:3000`
2. Type a message in the input box
3. Click Send or press Enter
4. Watch the agent flow visualization on the right sidebar
5. View the reasoning trace and tool execution results

### Test Queries

Try these queries to see different agent behaviors:

1. **Simple greeting:**
   ```
   Hello, how are you?
   ```

2. **Question (requires reasoning):**
   ```
   What is machine learning?
   ```

3. **Task request (requires planning + tools):**
   ```
   Find the latest news about AI
   ```

---

## Architecture Visualization

The sidebar on the right shows:

1. **Agent Architecture Flow** - Current processing step
2. **Observability Metrics** - Request statistics
3. **Reasoning Trace** - Chain-of-thought steps
4. **Tool Execution** - Tools used and results

---

## Troubleshooting

### Backend won't start

1. Check Python version: `python --version`
2. Verify dependencies: `pip install -r requirements.txt`
3. Check Azure credentials in `config/azure.yaml`

### Frontend shows "Disconnected"

1. Ensure backend is running on port 8000
2. Check CORS settings in `backend/main.py`
3. Verify `REACT_APP_API_URL` in frontend `.env`

### Agent doesn't respond

1. Check browser console for errors
2. Verify Azure API key is valid
3. Check backend logs for errors

---

## Next Steps

- Read the [Architecture Documentation](ARCHITECTURE_DOCUMENTATION.md) for detailed explanation
- Customize tools in `backend/agent/tools.py`
- Configure guardrails in `backend/agent/safety.py`
- Deploy to Azure Cloud Foundry

---

## Support

For issues or questions, please refer to the main documentation or open an issue.

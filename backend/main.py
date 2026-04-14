"""
FastAPI Application - Main Entry Point

This is the main FastAPI application that exposes the AI Agent as a REST API.
It handles HTTP requests and routes them to the agent.

Architecture Reference:
- REST API endpoints
- Azure Cloud Foundry deployment
"""

from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uvicorn
import os
from dotenv import load_dotenv

load_dotenv()

# Import agent
from agent.agent import ai_agent
from agent.observability import observability_layer


# Pydantic models for request/response
class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    message: str = Field(..., description="User message")
    session_id: Optional[str] = Field(None, description="Session ID for conversation continuity")
    user_id: str = Field(default="anonymous", description="User identifier")


class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    success: bool
    output: str
    session_id: str
    reasoning_trace: Optional[List[Dict[str, Any]]] = None
    tool_results: Optional[List[Dict[str, Any]]] = None
    metrics: Optional[Dict[str, Any]] = None


class HistoryResponse(BaseModel):
    """Response model for history endpoint"""
    messages: List[Dict[str, Any]]
    session_id: str


class HealthResponse(BaseModel):
    """Response model for health endpoint"""
    status: str
    timestamp: str
    version: str
    observability: Dict[str, Any]


class ResetRequest(BaseModel):
    """Request model for reset endpoint"""
    session_id: str


# Initialize FastAPI app
app = FastAPI(
    title="AI Agent API",
    description="Universal AI Agent Architecture - Powered by LangGraph and Azure OpenAI",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - API information"""
    return {
        "name": "AI Agent API",
        "description": "Universal AI Agent Architecture",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/api/health"
    }


@app.post("/api/chat", response_model=ChatResponse, tags=["Agent"])
async def chat(request: ChatRequest):
    """
    Send a message to the AI Agent

    This endpoint processes a user message through the complete agent pipeline:
    1. Safety checks (Guardrails)
    2. Perception Layer
    3. Memory System
    4. Reasoning Engine
    5. Planning Module
    6. Tool Execution Layer
    7. Final response

    Architecture Reference:
    - Complete agent flow from Input to Output
    """
    try:
        # Process message through agent
        response = ai_agent.process_message(
            message=request.message,
            session_id=request.session_id,
            user_id=request.user_id
        )

        return ChatResponse(
            success=response.get("success", False),
            output=response.get("output", ""),
            session_id=response.get("session_id", ""),
            reasoning_trace=response.get("reasoning_trace"),
            tool_results=response.get("tool_results"),
            metrics=response.get("metrics")
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history/{session_id}", response_model=HistoryResponse, tags=["Agent"])
async def get_history(session_id: str, limit: Optional[int] = None):
    """
    Get conversation history for a session

    Args:
        session_id: Session identifier
        limit: Optional limit on number of messages

    Returns:
        List of conversation messages
    """
    try:
        # Initialize session to load history
        ai_agent.initialize_session(session_id)

        # Get history
        messages = ai_agent.get_conversation_history(limit)

        return HistoryResponse(
            messages=messages,
            session_id=session_id
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/reset", tags=["Agent"])
async def reset_session(request: ResetRequest):
    """
    Reset a conversation session

    Args:
        request: Reset request with session_id

    Returns:
        Confirmation message
    """
    try:
        ai_agent.initialize_session(request.session_id)

        return {
            "success": True,
            "message": f"Session {request.session_id} has been reset",
            "session_id": request.session_id
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """
    Health check endpoint

    Returns:
        System health status and metrics
    """
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        observability=observability_layer.get_observability_summary()
    )


@app.get("/api/metrics", tags=["System"])
async def get_metrics():
    """
    Get observability metrics

    Returns:
        Complete observability summary
    """
    return observability_layer.get_observability_summary()


@app.get("/api/tools", tags=["System"])
async def get_available_tools():
    """
    Get list of available tools

    Returns:
        List of tool names and descriptions
    """
    from agent.tools import tool_execution_layer

    tools = tool_execution_layer.get_available_tools()

    return {
        "tools": tools,
        "count": len(tools)
    }


@app.post("/api/feedback", tags=["Feedback"])
async def submit_feedback(
    session_id: str,
    message_id: str,
    rating: int = Query(..., ge=1, le=5),
    comment: Optional[str] = None
):
    """
    Submit feedback for an agent response

    Args:
        session_id: Session identifier
        message_id: Message identifier
        rating: Rating (1-5)
        comment: Optional feedback comment

    Returns:
        Confirmation
    """
    # Log feedback
    observability_layer.log(
        level="INFO",
        message=f"Feedback received: rating={rating}, comment={comment}",
        source="feedback",
        session_id=session_id,
        message_id=message_id
    )

    # Record feedback metric
    observability_layer.record_metric(
        "feedback.rating",
        rating,
        "rating",
        session_id=session_id
    )

    return {
        "success": True,
        "message": "Feedback received",
        "rating": rating
    }


if __name__ == "__main__":
    # Get port from environment or default to 8000
    port = int(os.environ.get("PORT", 8000))

    # Run server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=False
    )

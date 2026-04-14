"""
Agent State Management

This module defines the state structure for the LangGraph agent.
The state represents the memory and context that flows through the agent graph.

Architecture Reference:
- Memory System (Short-term + Long-term memory in diagram)
- Working state and conversation context
"""

from typing import TypedDict, List, Dict, Any, Optional
from datetime import datetime


class AgentState(TypedDict, total=False):
    """
    Agent State Schema

    This represents the complete state of the agent at any point in the graph.
    It includes all memory systems and working state as defined in the diagram.

    Attributes:
        messages: List of conversation messages
        short_term_memory: Current conversation context (Perception Layer output)
        long_term_memory: Retrieved memories from vector store
        current_task: Current task being processed
        execution_plan: Planned steps from Planning Module
        completed_steps: Steps that have been executed
        tool_results: Results from Tool Execution Layer
        reasoning_trace: Chain-of-thought reasoning steps
        observability_data: Metrics and traces
        user_context: User-specific context information
        session_id: Unique session identifier
        goal_achieved: Flag indicating if goal is complete
        output: Final output to return
    """

    # ===== CONVERSATION CONTEXT =====
    # Input: Conversation history and messages
    messages: List[Dict[str, Any]]

    # ===== PERCEPTION LAYER OUTPUT =====
    # Parsed and understood input
    perceived_input: Dict[str, Any]

    # ===== MEMORY SYSTEM =====
    # Short-term memory: Current conversation context
    short_term_memory: Dict[str, Any]

    # Long-term memory: Retrieved from vector store
    long_term_memory: List[Dict[str, Any]]

    # ===== REASONING ENGINE =====
    # Current task being processed
    current_task: str

    # Chain-of-thought reasoning trace
    reasoning_trace: List[Dict[str, str]]

    # ===== PLANNING MODULE =====
    # Execution plan with steps
    execution_plan: List[str]

    # Completed execution steps
    completed_steps: List[str]

    # Current step being executed
    current_step: Optional[str]

    # ===== TOOL EXECUTION LAYER =====
    # Results from tool executions
    tool_results: List[Dict[str, Any]]

    # Available tools for execution
    available_tools: List[str]

    # ===== OBSERVABILITY LAYER =====
    # Tracing and metrics data
    observability_data: Dict[str, Any]

    # Execution metrics
    metrics: Dict[str, float]

    # ===== GUARDRAILS =====
    # Safety check results
    safety_check_passed: bool

    # Content filter results
    content_filtered: bool

    # ===== OUTPUT =====
    # Final output message
    output: Optional[str]

    # Goal achievement status
    goal_achieved: bool

    # ===== SESSION MANAGEMENT =====
    # Unique session identifier
    session_id: str

    # User identifier
    user_id: str

    # Timestamp of last update
    updated_at: str


def create_initial_state(
    session_id: str,
    user_id: str,
    initial_message: str
) -> AgentState:
    """
    Create initial agent state for a new conversation

    This function initializes the state as shown in the Input -> Perception Layer flow
    in the architecture diagram.

    Args:
        session_id: Unique session identifier
        user_id: User identifier
        initial_message: Initial user message

    Returns:
        Initialized AgentState dictionary
    """
    return AgentState(
        # Initialize conversation with user message
        messages=[
            {
                "role": "user",
                "content": initial_message,
                "timestamp": datetime.now().isoformat()
            }
        ],

        # Perception Layer - Initialize perceived input
        perceived_input={
            "raw_input": initial_message,
            "parsed": False,
            "intent": None,
            "entities": []
        },

        # Memory System - Initialize empty memories
        short_term_memory={
            "conversation_turns": 0,
            "context_window": [],
            "working_state": {}
        },
        long_term_memory=[],

        # Reasoning Engine - Initialize reasoning
        current_task=initial_message,
        reasoning_trace=[],

        # Planning Module - Initialize plan
        execution_plan=[],
        completed_steps=[],
        current_step=None,

        # Tool Execution Layer - Initialize tools
        tool_results=[],
        available_tools=["search", "calculator", "code_executor", "database_query", "file_reader", "api_caller"],

        # Observability Layer - Initialize metrics
        observability_data={
            "traces": [],
            "logs": [],
            "execution_path": []
        },
        metrics={
            "start_time": datetime.now().timestamp(),
            "llm_calls": 0,
            "tool_calls": 0,
            "total_tokens": 0,
            "latency_ms": 0
        },

        # Guardrails - Initialize safety checks
        safety_check_passed=True,
        content_filtered=False,

        # Output - Initialize empty
        output=None,
        goal_achieved=False,

        # Session Management
        session_id=session_id,
        user_id=user_id,
        updated_at=datetime.now().isoformat()
    )


def update_state_with_perception(
    state: AgentState,
    parsed_input: Dict[str, Any]
) -> AgentState:
    """
    Update state after Perception Layer processing

    This function updates the perceived_input in the state after the
    Perception Layer has processed the raw input.

    Args:
        state: Current agent state
        parsed_input: Output from perception layer

    Returns:
        Updated agent state
    """
    state["perceived_input"] = parsed_input
    state["updated_at"] = datetime.now().isoformat()
    return state


def add_reasoning_step(
    state: AgentState,
    thought: str,
    action: Optional[str] = None
) -> AgentState:
    """
    Add a reasoning step to the trace

    This function records the chain-of-thought reasoning as the agent thinks
    through the problem (Reasoning Engine in diagram).

    Args:
        state: Current agent state
        thought: The thought/reasoning step
        action: Optional action to take

    Returns:
        Updated agent state
    """
    reasoning_entry = {
        "thought": thought,
        "action": action,
        "timestamp": datetime.now().isoformat()
    }
    state["reasoning_trace"].append(reasoning_entry)
    state["metrics"]["llm_calls"] = state["metrics"].get("llm_calls", 0) + 1
    state["updated_at"] = datetime.now().isoformat()
    return state


def add_tool_result(
    state: AgentState,
    tool_name: str,
    result: Any,
    success: bool = True
) -> AgentState:
    """
    Add a tool execution result

    This function records the result from the Tool Execution Layer.

    Args:
        state: Current agent state
        tool_name: Name of the executed tool
        result: Result from tool execution
        success: Whether the tool executed successfully

    Returns:
        Updated agent state
    """
    tool_entry = {
        "tool": tool_name,
        "result": result,
        "success": success,
        "timestamp": datetime.now().isoformat()
    }
    state["tool_results"].append(tool_entry)
    state["metrics"]["tool_calls"] = state["metrics"].get("tool_calls", 0) + 1
    state["updated_at"] = datetime.now().isoformat()
    return state


def mark_step_completed(
    state: AgentState,
    step: str
) -> AgentState:
    """
    Mark a planning step as completed

    This function updates the completed_steps list and moves to the next step
    (Planning Module in diagram).

    Args:
        state: Current agent state
        step: The completed step

    Returns:
        Updated agent state
    """
    if step not in state["completed_steps"]:
        state["completed_steps"].append(step)
    state["current_step"] = None
    state["updated_at"] = datetime.now().isoformat()
    return state


def set_final_output(
    state: AgentState,
    output: str,
    goal_achieved: bool = True
) -> AgentState:
    """
    Set the final output and mark goal as achieved

    This function is called when the agent has completed its task
    (Output in diagram).

    Args:
        state: Current agent state
        output: Final output message
        goal_achieved: Whether the goal was achieved

    Returns:
        Updated agent state
    """
    # Calculate final metrics
    end_time = datetime.now().timestamp()
    state["metrics"]["end_time"] = end_time
    state["metrics"]["latency_ms"] = (end_time - state["metrics"]["start_time"]) * 1000

    # Set output
    state["output"] = output
    state["goal_achieved"] = goal_achieved
    state["updated_at"] = datetime.now().isoformat()

    # Add completion message to conversation
    state["messages"].append({
        "role": "assistant",
        "content": output,
        "timestamp": datetime.now().isoformat(),
        "goal_achieved": goal_achieved
    })

    return state

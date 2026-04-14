"""
AI Agent Package

This package contains all components of the Universal AI Agent Architecture.

Components:
- state: Agent state management
- perception: Perception Layer
- memory: Memory System (Short-term + Long-term)
- reasoning: Reasoning Engine / LLM
- planning: Planning Module
- tools: Tool Execution / Action Layer
- observability: Observability Layer
- safety: Guardrails & Safety
- agent: Main agent orchestration

Architecture Reference:
- Complete agent architecture from diagram
"""

from agent.agent import AIAgent, ai_agent
from agent.state import AgentState, create_initial_state
from agent.perception import PerceptionLayer, perception_layer
from agent.memory import MemoryManager, ShortTermMemory, LongTermMemory, memory_manager
from agent.reasoning import ReasoningEngine, reasoning_engine, ReasoningMode
from agent.planning import PlanningModule, ExecutionPlan, planning_module
from agent.tools import ToolExecutionLayer, tool_execution_layer
from agent.observability import ObservabilityLayer, observability_layer
from agent.safety import Guardrails, guardrails

__version__ = "1.0.0"
__all__ = [
    "AIAgent",
    "ai_agent",
    "AgentState",
    "create_initial_state",
    "PerceptionLayer",
    "perception_layer",
    "MemoryManager",
    "ShortTermMemory",
    "LongTermMemory",
    "memory_manager",
    "ReasoningEngine",
    "reasoning_engine",
    "ReasoningMode",
    "PlanningModule",
    "ExecutionPlan",
    "planning_module",
    "ToolExecutionLayer",
    "tool_execution_layer",
    "ObservabilityLayer",
    "observability_layer",
    "Guardrails",
    "guardrails"
]

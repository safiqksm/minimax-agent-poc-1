"""
Reasoning Engine / LLM Implementation

This module implements the Reasoning Engine from the architecture diagram.
The Reasoning Engine is the core LLM-powered component that:
1. Performs Chain-of-Thought / ReAct / Plan-and-Execute reasoning
2. Makes decisions about task execution
3. Coordinates with other components

Architecture Reference:
- Reasoning Engine / LLM box in diagram
- "Think" tab
- Chain-of-Thought / ReAct / Plan-and-Execute subtitle
"""

from typing import Dict, Any, List, Optional, Callable
from enum import Enum
from dataclasses import dataclass
from datetime import datetime
import json
import os
import httpx
import yaml as _yaml


class ReasoningMode(Enum):
    """Reasoning modes supported by the engine"""
    CHAIN_OF_THOUGHT = "chain_of_thought"  # Step-by-step reasoning
    REACT = "react"  # Reasoning + Acting
    PLAN_AND_EXECUTE = "plan_and_execute"  # Plan first, then execute


@dataclass
class ReasoningStep:
    """A single reasoning step"""
    step_number: int
    thought: str
    action: Optional[str] = None
    observation: Optional[str] = None
    confidence: float = 0.0
    timestamp: str = ""


class ReasoningEngine:
    """
    Reasoning Engine for LLM-powered decision making

    This class implements the Reasoning Engine shown in the diagram.
    It supports multiple reasoning paradigms:
    - Chain-of-Thought (CoT): Step-by-step reasoning
    - ReAct: Reasoning + Acting interleaved
    - Plan-and-Execute: Plan first, then execute

    Architecture Reference:
    - "Goal achieved?" diamond in diagram
    - "Can I answer directly?" diamond in diagram
    """

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        reasoning_mode: ReasoningMode = ReasoningMode.REACT
    ):
        """
        Initialize Reasoning Engine

        Args:
            llm_client: LLM client for generating reasoning (Azure OpenAI)
            reasoning_mode: Default reasoning mode
        """
        self.llm_client = llm_client
        self.reasoning_mode = reasoning_mode
        self.reasoning_trace: List[ReasoningStep] = []
        self.max_iterations = 10

    def think(
        self,
        current_task: str,
        context: Dict[str, Any],
        perception: Dict[str, Any],
        memory_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Main reasoning function - Think about the task

        This is the main entry point for the Reasoning Engine as shown in diagram.
        It decides whether to:
        1. Answer directly
        2. Create an execution plan
        3. Use tools

        Args:
            current_task: The current task to reason about
            context: Execution context
            perception: Output from Perception Layer
            memory_context: Context from Memory System

        Returns:
            Dictionary containing:
                - decision: What to do next
                - reasoning: Explanation of the decision
                - plan: Execution plan (if needed)
                - goal_achieved: Whether task is complete
                - can_answer_directly: Whether we can answer without tools
        """
        # Reset reasoning trace
        self.reasoning_trace = []

        # Add initial reasoning step
        self._add_thought(
            thought=f"Analyzing task: {current_task}",
            action=None
        )

        # Step 1: Understand the task
        task_understanding = self._understand_task(
            current_task,
            perception,
            memory_context
        )

        # Step 2: Check if goal is achieved
        goal_achieved = self._check_goal_achieved(
            current_task,
            context,
            task_understanding
        )

        if goal_achieved:
            self._add_thought(
                thought="Goal appears to be achieved based on context",
                action="FINISH"
            )
            return {
                "decision": "finish",
                "reasoning": "Task goal has been achieved with available context",
                "goal_achieved": True,
                "can_answer_directly": True,
                "answer": task_understanding.get("answer", ""),
                "reasoning_trace": self._get_trace_summary()
            }

        # Step 3: Check if we can answer directly
        can_answer_directly = self._check_can_answer_directly(
            current_task,
            task_understanding
        )

        if can_answer_directly:
            self._add_thought(
                thought="Task can be answered using available knowledge",
                action="ANSWER_DIRECT"
            )
            return {
                "decision": "answer_direct",
                "reasoning": "Can provide answer without external tools",
                "goal_achieved": False,
                "can_answer_directly": True,
                "answer": task_understanding.get("answer", ""),
                "reasoning_trace": self._get_trace_summary()
            }

        # Step 4: Need to use tools - create plan
        self._add_thought(
            thought="Task requires external information or actions",
            action="CREATE_PLAN"
        )

        execution_plan = self._create_plan(
            current_task,
            task_understanding,
            context
        )

        return {
            "decision": "create_plan",
            "reasoning": "Task requires tool execution to achieve goal",
            "goal_achieved": False,
            "can_answer_directly": False,
            "plan": execution_plan,
            "reasoning_trace": self._get_trace_summary()
        }

    def _understand_task(
        self,
        task: str,
        perception: Dict[str, Any],
        memory_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Understand the task based on input and context

        Args:
            task: The task description
            perception: Perception Layer output
            memory_context: Memory context

        Returns:
            Task understanding dictionary
        """
        # Add reasoning step
        self._add_thought(
            thought=f"Understanding task intent: {perception.get('intent', {}).get('primary', 'unknown')}",
            action="ANALYZE"
        )

        understanding = {
            "task": task,
            "intent": perception.get("intent", {}),
            "entities": perception.get("entities", []),
            "sentiment": perception.get("sentiment", "neutral"),
            "confidence": perception.get("confidence", 0.0),
            "requires_knowledge": False,
            "requires_action": False,
            "answer": None
        }

        # Check if task requires external knowledge
        knowledge_patterns = [
            "what is", "who is", "where is", "when did",
            "latest", "current", "recent", "today"
        ]
        understanding["requires_knowledge"] = any(
            p in task.lower() for p in knowledge_patterns
        )

        # Check if task requires action
        action_patterns = [
            "do", "create", "make", "generate", "find",
            "search", "calculate", "book", "send", "order"
        ]
        understanding["requires_action"] = any(
            p in task.lower() for p in action_patterns
        )

        return understanding

    def _check_goal_achieved(
        self,
        task: str,
        context: Dict[str, Any],
        understanding: Dict[str, Any]
    ) -> bool:
        """
        Check if the goal is already achieved

        This corresponds to the "Goal achieved?" diamond in the diagram.

        Args:
            task: The task
            context: Execution context
            understanding: Task understanding

        Returns:
            True if goal is achieved
        """
        # Check if we have sufficient context
        short_term = context.get("short_term", {})

        # Check conversation context
        context_window = short_term.get("context_window", [])
        if len(context_window) >= 2:
            # We have conversation history
            self._add_thought(
                thought="Checking if previous responses addressed the goal",
                action="CHECK_GOAL"
            )
            return False  # Need more sophisticated checking in production

        return False

    def _check_can_answer_directly(
        self,
        task: str,
        understanding: Dict[str, Any]
    ) -> bool:
        """
        Check if we can answer without using tools.

        Routes to direct LLM response for all queries except ones that
        explicitly require external real-world actions (book, order, send …).
        """
        external_action_verbs = ["book", "order", "send", "buy", "schedule", "purchase"]
        if any(v in task.lower() for v in external_action_verbs):
            self._add_thought(
                thought="Task requires an external action - routing to tool layer",
                action="NEED_TOOLS"
            )
            return False

        self._add_thought(
            thought="Routing to LLM for direct response",
            action="ANSWER_DIRECT"
        )
        return True

    def _create_plan(
        self,
        task: str,
        understanding: Dict[str, Any],
        context: Dict[str, Any]
    ) -> List[str]:
        """
        Create an execution plan

        This function creates the step-by-step plan shown in the Planning Module
        in the diagram (Step 1 → Step 2 → Step 3).

        Args:
            task: The task
            understanding: Task understanding
            context: Execution context

        Returns:
            List of plan steps
        """
        self._add_thought(
            thought="Creating execution plan for task",
            action="PLAN"
        )

        plan = []

        # Step 1: Identify required information
        if understanding.get("requires_knowledge"):
            plan.append("search_knowledge_base")
            plan.append("retrieve_external_data")

        # Step 2: Process information
        plan.append("process_and_analyze")

        # Step 3: Execute actions if needed
        if understanding.get("requires_action"):
            plan.append("execute_action")

        # Step 4: Generate response
        plan.append("generate_response")

        self._add_thought(
            thought=f"Created plan with {len(plan)} steps: {' -> '.join(plan)}",
            action="PLAN_COMPLETE"
        )

        return plan

    def react_reason(
        self,
        observation: str,
        current_plan: List[str]
    ) -> Dict[str, Any]:
        """
        ReAct-style reasoning (Reasoning + Acting)

        This function implements the ReAct reasoning paradigm where reasoning
        and acting are interleaved.

        Args:
            observation: Recent observation from tool execution
            current_plan: Current execution plan

        Returns:
            Next action decision
        """
        self._add_thought(
            thought=f"ReAct reasoning based on observation: {observation[:100]}...",
            action="REASON"
        )

        # Analyze observation
        if "error" in observation.lower() or "failed" in observation.lower():
            return {
                "action": "retry",
                "reasoning": "Previous action failed, attempting retry",
                "next_step": current_plan[0] if current_plan else None
            }

        # Check if plan is complete
        if len(current_plan) == 0:
            return {
                "action": "finish",
                "reasoning": "All plan steps completed"
            }

        # Continue with next step
        return {
            "action": "continue",
            "reasoning": "Proceeding to next step",
            "next_step": current_plan[0]
        }

    def chain_of_thought(
        self,
        task: str,
        context: Dict[str, Any]
    ) -> List[str]:
        """
        Chain-of-Thought reasoning

        This function generates a step-by-step reasoning chain.

        Args:
            task: The task to reason about
            context: Execution context

        Returns:
            List of reasoning steps
        """
        reasoning_chain = []

        # Step 1: What is the task?
        reasoning_chain.append(f"1. The task is: {task}")

        # Step 2: What information do we have?
        reasoning_chain.append(f"2. Available context: {len(context)} items")

        # Step 3: What approach should we take?
        if "search" in task.lower():
            reasoning_chain.append("3. Approach: Need to search for information")
        elif "create" in task.lower() or "generate" in task.lower():
            reasoning_chain.append("3. Approach: Need to generate content")
        else:
            reasoning_chain.append("3. Approach: Need to analyze and respond")

        # Step 4: What are the steps?
        reasoning_chain.append(f"4. Steps: {', '.join(context.get('available_tools', []))}")

        self._add_thought(
            thought="Generated chain-of-thought reasoning",
            action="CoT_COMPLETE"
        )

        return reasoning_chain

    def _add_thought(
        self,
        thought: str,
        action: Optional[str] = None,
        confidence: float = 0.8
    ) -> None:
        """
        Add a reasoning step to the trace

        Args:
            thought: The thought/reasoning
            action: Optional action
            confidence: Confidence level
        """
        step = ReasoningStep(
            step_number=len(self.reasoning_trace) + 1,
            thought=thought,
            action=action,
            confidence=confidence,
            timestamp=datetime.now().isoformat()
        )
        self.reasoning_trace.append(step)

    def _get_trace_summary(self) -> List[Dict[str, Any]]:
        """
        Get reasoning trace as list of dictionaries

        Returns:
            List of reasoning steps
        """
        return [
            {
                "step": s.step_number,
                "thought": s.thought,
                "action": s.action,
                "confidence": s.confidence,
                "timestamp": s.timestamp
            }
            for s in self.reasoning_trace
        ]

    def get_reasoning_context(self) -> str:
        """
        Get reasoning context for LLM prompt

        Returns:
            Formatted reasoning trace
        """
        lines = ["## Reasoning Trace:"]
        for step in self.reasoning_trace:
            lines.append(f"{step.step_number}. {step.thought}")
            if step.action:
                lines.append(f"   Action: {step.action}")
        return "\n".join(lines)


class AzureLLMClient:
    """
    Azure AI Foundry / Azure OpenAI LLM Client

    Calls the Azure chat completions endpoint via httpx.
    Reads configuration from environment variables first, then azure.yaml.

    Environment variables (take precedence over azure.yaml):
        AZURE_API_KEY           – API key
        AZURE_ENDPOINT          – Base endpoint URL
        AZURE_DEPLOYMENT_NAME   – Deployment / model name
        AZURE_API_VERSION       – API version (default: 2024-02-01)
    """

    def __init__(
        self,
        api_key: str,
        endpoint: str,
        deployment_name: str,
        api_version: str = "2024-02-01"
    ):
        self.api_key = api_key
        self.endpoint = endpoint.rstrip("/")
        self.deployment_name = deployment_name
        self.api_version = api_version

    def chat(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """Send a chat completions request and return the assistant reply."""
        url = (
            f"{self.endpoint}/openai/deployments/{self.deployment_name}"
            f"/chat/completions"
        )
        response = httpx.post(
            url,
            params={"api-version": self.api_version},
            headers={"api-key": self.api_key, "Content-Type": "application/json"},
            json={"messages": messages, "max_tokens": max_tokens, "temperature": temperature},
            timeout=60.0,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    def generate(
        self,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        return self.chat(
            [{"role": "user", "content": prompt}],
            max_tokens,
            temperature,
        )

    def generate_with_context(
        self,
        system_prompt: str,
        user_prompt: str,
        context: str = ""
    ) -> str:
        messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]
        content = f"Context:\n{context}\n\n{user_prompt}" if context else user_prompt
        messages.append({"role": "user", "content": content})
        return self.chat(messages)


def _load_azure_config() -> Dict[str, str]:
    """Load Azure credentials from env vars, falling back to azure.yaml."""
    api_key = os.getenv("AZURE_API_KEY", "")
    endpoint = os.getenv("AZURE_ENDPOINT", "")
    deployment = os.getenv("AZURE_DEPLOYMENT_NAME", "")
    api_version = os.getenv("AZURE_API_VERSION", "")

    if not all([api_key, endpoint, deployment]):
        config_path = os.path.join(
            os.path.dirname(__file__), "..", "config", "azure.yaml"
        )
        try:
            with open(config_path) as f:
                config = _yaml.safe_load(f)
            az = config.get("azure_openai", {})
            api_key = api_key or az.get("api_key", "")
            endpoint = endpoint or az.get("endpoint", "")
            deployment = deployment or az.get("deployment_name", "gpt-4")
            api_version = api_version or az.get("api_version", "2024-02-01")
        except Exception:
            pass

    return {
        "api_key": api_key,
        "endpoint": endpoint,
        "deployment_name": deployment or "gpt-4",
        "api_version": api_version or "2024-02-01",
    }


_cfg = _load_azure_config()
azure_llm_client = AzureLLMClient(**_cfg)

reasoning_engine = ReasoningEngine(
    llm_client=azure_llm_client,
    reasoning_mode=ReasoningMode.REACT
)

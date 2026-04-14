"""
Main Agent Orchestration Module

This module orchestrates all agent components and implements the complete
agent workflow as defined in the architecture diagram.

The agent follows this flow:
1. Input → Perception Layer
2. Perception → Memory System
3. Memory → Reasoning Engine
4. Reasoning → Planning Module (if needed)
5. Planning → Tool Execution Layer
6. Tool Results → Reasoning Engine (loop)
7. Final Output

Architecture Reference:
- Complete flow from Input to Output
- All components working together
"""

from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
import json
import uuid

# Import all agent components
from agent.state import AgentState, create_initial_state, add_reasoning_step, add_tool_result, mark_step_completed, set_final_output
from agent.perception import perception_layer, PerceptionLayer
from agent.memory import memory_manager, MemoryManager, ShortTermMemory, LongTermMemory
from agent.reasoning import azure_llm_client, reasoning_engine, ReasoningEngine, ReasoningMode
from agent.planning import planning_module, PlanningModule, ExecutionPlan
from agent.tools import tool_execution_layer, ToolExecutionLayer
from agent.observability import observability_layer, ObservabilityLayer, trace_operation
from agent.safety import guardrails, Guardrails


class AIAgent:
    """
    Main AI Agent Class

    This class orchestrates all agent components to implement the complete
    agent architecture as shown in the diagram.

    Architecture Reference:
    - Input → Perception Layer → Memory System → Reasoning Engine
    - Reasoning Engine → Planning Module → Tool Execution Layer
    - Feedback Loop → Output
    - Guardrails & Safety throughout
    - Observability Layer monitoring all components
    """

    def __init__(self):
        """Initialize AI Agent with all components"""
        # Core components
        self.perception = PerceptionLayer()
        self.memory = MemoryManager()
        self.reasoning = ReasoningEngine(llm_client=azure_llm_client, reasoning_mode=ReasoningMode.REACT)
        self.planning = PlanningModule()
        self.tools = ToolExecutionLayer()
        self.observability = ObservabilityLayer()
        self.guardrails = Guardrails()

        # Agent configuration
        self.max_iterations = 10
        self.session_id: Optional[str] = None

    def initialize_session(
        self,
        session_id: Optional[str] = None,
        user_id: str = "anonymous"
    ) -> str:
        """
        Initialize a new agent session

        This sets up the Memory System for a new conversation.

        Args:
            session_id: Optional session ID
            user_id: User identifier

        Returns:
            Session ID
        """
        self.session_id = session_id or str(uuid.uuid4())
        self.memory.initialize_session(self.session_id, user_id)

        # Log session start
        self.observability.log(
            level="INFO",
            message=f"Session initialized: {self.session_id}",
            source="AIAgent",
            user_id=user_id
        )

        return self.session_id

    @trace_operation("process_message")
    def process_message(
        self,
        message: str,
        session_id: Optional[str] = None,
        user_id: str = "anonymous"
    ) -> Dict[str, Any]:
        """
        Process a user message through the complete agent pipeline

        This is the main entry point for the agent as shown in the diagram flow:
        Input → Perception → Memory → Reasoning → Planning → Tools → Output

        Args:
            message: User message
            session_id: Optional session ID
            user_id: User identifier

        Returns:
            Agent response dictionary
        """
        # Start trace
        trace = self.observability.start_trace(
            "process_message",
            attributes={"user_id": user_id, "message_length": len(message)}
        )

        try:
            # 1. Initialize session if needed
            if session_id != self.session_id or not self.session_id:
                self.initialize_session(session_id, user_id)

            # 2. Safety checks (Guardrails)
            safety_result = self.guardrails.check_input(
                message, user_id, self.session_id
            )

            if not safety_result.get("all_passed", True):
                return self._handle_safety_failure(safety_result, trace)

            # 3. Add to memory
            self.memory.add_user_message(message)

            # 4. Create initial state
            state = create_initial_state(self.session_id, user_id, message)

            # 5. Perception Layer - Process input
            state = self._perception_layer(state, message)

            # 6. Memory System - Retrieve context
            state = self._memory_layer(state)

            # 7. Reasoning Engine - Think
            state = self._reasoning_layer(state)

            # 8. Check if we can answer directly
            if state.get("can_answer_directly"):
                state = self._answer_directly(state)
                return self._format_response(state, trace)

            # 9. Planning Module - Create plan
            state = self._planning_layer(state)

            # 10. Tool Execution Layer - Execute plan
            state = self._tool_execution_layer(state)

            # 11. Format final response
            return self._format_response(state, trace)

        except Exception as e:
            self.observability.log(
                level="ERROR",
                message=f"Error processing message: {str(e)}",
                source="AIAgent"
            )
            trace.status = "failed"
            raise

        finally:
            self.observability.end_trace(trace)

    def _perception_layer(self, state: AgentState, message: str) -> AgentState:
        """
        Step 1: Perception Layer

        Processes raw input to extract intent and entities.

        Architecture Reference:
        - Input → Perception Layer (in diagram)
        - "Perceive" function
        """
        trace = self.observability.start_trace("perception_layer")

        try:
            # Get memory context
            memory_context = self.memory.retrieve_context(message)

            # Process input with perception layer
            perceived = self.perception.perceive(
                message,
                context=memory_context.get("short_term")
            )

            # Update state with perception result
            state["perceived_input"] = perceived

            # Add to reasoning trace
            add_reasoning_step(
                state,
                thought=f"Perceived input: intent={perceived.get('intent', {}).get('primary')}",
                action="PERCEPTION_COMPLETE"
            )

            self.observability.add_trace_event(
                trace,
                "perception_complete",
                {"intent": perceived.get("intent")}
            )

            return state

        finally:
            self.observability.end_trace(trace)

    def _memory_layer(self, state: AgentState) -> AgentState:
        """
        Step 2: Memory System

        Retrieves context from short-term and long-term memory.

        Architecture Reference:
        - Memory System box (Short-term ↔ Long-term)
        - Arrows from memory to reasoning
        """
        trace = self.observability.start_trace("memory_layer")

        try:
            # Get short-term memory context
            short_term = self.memory.short_term.to_dict()

            # Retrieve long-term memories relevant to current task
            current_task = state.get("current_task", "")
            long_term = self.memory.long_term.retrieve_memories(
                current_task, top_k=5
            )

            state["short_term_memory"] = short_term
            state["long_term_memory"] = long_term

            # Add to reasoning trace
            add_reasoning_step(
                state,
                thought=f"Retrieved {len(long_term)} relevant long-term memories",
                action="MEMORY_RETRIEVED"
            )

            self.observability.add_trace_event(
                trace,
                "memory_retrieval_complete",
                {"short_term_turns": short_term.get("conversation_turns", 0),
                 "long_term_count": len(long_term)}
            )

            return state

        finally:
            self.observability.end_trace(trace)

    def _reasoning_layer(self, state: AgentState) -> AgentState:
        """
        Step 3: Reasoning Engine

        Uses LLM to reason about the task and decide next steps.

        Architecture Reference:
        - Reasoning Engine / LLM box
        - "Think" tab
        - "Goal achieved?" and "Can I answer directly?" diamonds
        """
        trace = self.observability.start_trace("reasoning_layer")

        try:
            # Prepare context for reasoning
            context = {
                "short_term": state.get("short_term_memory", {}),
                "available_tools": state.get("available_tools", [])
            }

            # Call reasoning engine
            reasoning_result = self.reasoning.think(
                current_task=state.get("current_task", ""),
                context=context,
                perception=state.get("perceived_input", {}),
                memory_context={
                    "short_term": state.get("short_term_memory", {}),
                    "long_term": state.get("long_term_memory", [])
                }
            )

            # Update state with reasoning result
            state["reasoning_result"] = reasoning_result
            state["can_answer_directly"] = reasoning_result.get("can_answer_directly", False)
            state["goal_achieved"] = reasoning_result.get("goal_achieved", False)

            # Add reasoning trace
            for step in reasoning_result.get("reasoning_trace", []):
                add_reasoning_step(
                    state,
                    thought=step.get("thought", ""),
                    action=step.get("action")
                )

            # Record metrics
            self.observability.record_metric(
                "reasoning.llm_calls",
                1,
                "count"
            )

            return state

        finally:
            self.observability.end_trace(trace)

    def _answer_directly(self, state: AgentState) -> AgentState:
        """
        Answer using the LLM with full conversation context.

        Architecture Reference:
        - "Can I answer directly?" → YES → Output path
        """
        messages = [
            {"role": "system", "content": "You are a helpful AI assistant. Answer concisely and accurately."}
        ]
        for msg in self.memory.short_term.get_context():
            role = msg.get("role", "user")
            if role in ("user", "assistant"):
                messages.append({"role": role, "content": msg["content"]})

        try:
            answer = self.reasoning.llm_client.chat(messages)
        except Exception as e:
            self.observability.log(level="ERROR", message=f"LLM call failed: {e}", source="AIAgent")
            answer = f"LLM error: {e}"

        state = set_final_output(state, answer, goal_achieved=True)
        self.memory.add_assistant_message(answer, {"goal_achieved": True})
        return state

    def _planning_layer(self, state: AgentState) -> AgentState:
        """
        Step 4: Planning Module

        Creates execution plan from reasoning decision.

        Architecture Reference:
        - Planning Module box
        - "Plan" tab
        - [Step 1] → [Step 2] → [Step 3]
        """
        trace = self.observability.start_trace("planning_layer")

        try:
            # Get plan from reasoning result
            plan_steps = state.get("reasoning_result", {}).get("plan", [])

            if not plan_steps:
                # Create default plan
                plan_steps = ["search", "analyze", "respond"]

            # Create execution plan
            execution_plan = self.planning.create_plan(
                goal=state.get("current_task", ""),
                context={
                    "perception": state.get("perceived_input"),
                    "reasoning": state.get("reasoning_result")
                }
            )

            state["execution_plan"] = execution_plan.to_dict()

            # Add to reasoning trace
            add_reasoning_step(
                state,
                thought=f"Created plan with {len(plan_steps)} steps",
                action="PLAN_CREATED"
            )

            return state

        finally:
            self.observability.end_trace(trace)

    def _tool_execution_layer(self, state: AgentState) -> AgentState:
        """
        Step 5: Tool Execution / Action Layer

        Executes the plan using appropriate tools.

        Architecture Reference:
        - Tool Execution / Action Layer box
        - "Act" tab
        - All tool boxes (MCP, API, Code, DB, Files, GitHub)
        - Feedback loop to Reasoning
        """
        trace = self.observability.start_trace("tool_execution_layer")

        try:
            execution_plan = self.planning.current_plan

            if not execution_plan or not execution_plan.steps:
                return self._handle_no_tools(state)

            # Execute plan steps
            for step in execution_plan.steps:
                # Check if step is ready
                if step.status.value != "pending":
                    continue

                # Get next ready step
                next_action = self.planning.get_next_action(execution_plan)

                if not next_action:
                    break

                # Mark step as started
                execution_plan.mark_step_started(next_action["step_id"])

                # Execute tool
                tool_result = self.tools.execute_tool(
                    tool_name=next_action["tool"],
                    **next_action.get("metadata", {})
                )

                # Record result
                add_tool_result(
                    state,
                    tool_name=next_action["tool"],
                    result=tool_result.result,
                    success=tool_result.success
                )

                # Update plan
                if tool_result.success:
                    execution_plan.mark_step_completed(
                        next_action["step_id"],
                        tool_result.result
                    )
                else:
                    execution_plan.mark_step_failed(
                        next_action["step_id"],
                        tool_result.error
                    )

                # Check if we should retry
                if not tool_result.success and self.planning.should_retry(
                    execution_plan, next_action["step_id"]
                ):
                    # Continue loop to retry
                    continue

            # Check if plan is complete
            if execution_plan.is_complete():
                output = self._generate_final_output(state)
                state = set_final_output(state, output, goal_achieved=True)
            elif execution_plan.has_failed_steps():
                output = "I encountered some issues while processing your request. Let me try a different approach."
                state = set_final_output(state, output, goal_achieved=False)
            else:
                output = self._generate_final_output(state)
                state = set_final_output(state, output, goal_achieved=True)

            # Add to memory
            self.memory.add_assistant_message(state["output"])

            # Record tool metrics
            self.observability.record_metric(
                "tools.executions",
                len(state.get("tool_results", [])),
                "count"
            )

            return state

        finally:
            self.observability.end_trace(trace)

    def _handle_no_tools(self, state: AgentState) -> AgentState:
        """Handle case where no tools are needed"""
        output = "I've processed your request. Is there anything else I can help with?"
        state = set_final_output(state, output, goal_achieved=True)
        self.memory.add_assistant_message(output)
        return state

    def _generate_final_output(self, state: AgentState) -> str:
        """Generate final output using the LLM, incorporating any tool results."""
        messages = [
            {"role": "system", "content": "You are a helpful AI assistant. Use the tool results provided to answer the user's request concisely."}
        ]
        for msg in self.memory.short_term.get_context():
            role = msg.get("role", "user")
            if role in ("user", "assistant"):
                messages.append({"role": role, "content": msg["content"]})

        tool_results = state.get("tool_results", [])
        if tool_results:
            results_text = "\n".join(
                f"- {r.get('tool_name', 'tool')}: {r.get('result', '')}"
                for r in tool_results if r.get("success")
            )
            if results_text:
                messages.append({
                    "role": "user",
                    "content": f"Tool results:\n{results_text}\n\nPlease synthesize these into a helpful response."
                })

        try:
            return self.reasoning.llm_client.chat(messages)
        except Exception as e:
            self.observability.log(
                level="ERROR",
                message=f"LLM call failed in _generate_final_output: {e}",
                source="AIAgent"
            )
            return "I've processed your request but couldn't reach the language model right now. Please check your Azure credentials."

    def _handle_safety_failure(
        self,
        safety_result: Dict[str, Any],
        trace: Any
    ) -> Dict[str, Any]:
        """Handle safety check failure"""
        self.observability.end_trace(trace, status="blocked")

        failure_reason = safety_result.get("failure_reason", "Safety check failed")

        return {
            "success": False,
            "error": failure_reason,
            "error_type": "safety_violation",
            "output": "I couldn't process that request due to safety checks.",
            "session_id": self.session_id
        }

    def _format_response(
        self,
        state: AgentState,
        trace: Any
    ) -> Dict[str, Any]:
        """Format final response"""
        self.observability.end_trace(trace)

        return {
            "success": state.get("goal_achieved", False),
            "output": state.get("output", ""),
            "session_id": self.session_id,
            "reasoning_trace": state.get("reasoning_trace", []),
            "tool_results": state.get("tool_results", []),
            "metrics": self.observability.get_observability_summary()
        }

    def get_conversation_history(
        self,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get conversation history

        Args:
            limit: Optional limit on number of messages

        Returns:
            List of conversation messages
        """
        return self.memory.get_conversation_history(limit)

    def reset_session(self) -> None:
        """Reset current session"""
        if self.session_id:
            self.initialize_session(self.session_id)


# Singleton instance for easy access
ai_agent = AIAgent()

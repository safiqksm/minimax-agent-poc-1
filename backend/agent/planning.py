"""
Planning Module Implementation

This module implements the Planning Module from the architecture diagram.
The Planning Module is responsible for:
1. Breaking complex goals into sub-tasks
2. Creating execution plans
3. Managing task dependencies

Architecture Reference:
- Planning Module box in diagram
- "Plan" tab
- "Breaks the goal into sub sub-tasks"
- [Step 1] → [Step 2] → [Step 3] steps
"""

from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
from datetime import datetime


class TaskStatus(Enum):
    """Status of a task/step"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class PlanStep:
    """
    A single step in the execution plan

    This represents one step in the [Step 1] → [Step 2] → [Step 3] sequence
    shown in the diagram.
    """
    step_id: str
    step_number: int
    description: str
    tool_name: Optional[str] = None
    dependencies: List[str] = None
    status: TaskStatus = TaskStatus.PENDING
    result: Optional[Any] = None
    error: Optional[str] = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []
        if self.metadata is None:
            self.metadata = {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "step_id": self.step_id,
            "step_number": self.step_number,
            "description": self.description,
            "tool_name": self.tool_name,
            "dependencies": self.dependencies,
            "status": self.status.value,
            "result": str(self.result) if self.result else None,
            "error": self.error,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "metadata": self.metadata
        }


class ExecutionPlan:
    """
    Execution Plan containing all steps

    This represents the complete plan as shown in the diagram.
    """

    def __init__(self, goal: str):
        """
        Initialize execution plan

        Args:
            goal: The overall goal to achieve
        """
        self.goal = goal
        self.steps: List[PlanStep] = []
        self.created_at = datetime.now().isoformat()
        self.completed_at: Optional[str] = None
        self.current_step_index = 0

    def add_step(
        self,
        description: str,
        tool_name: Optional[str] = None,
        dependencies: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Add a step to the plan

        Args:
            description: Step description
            tool_name: Tool to use for this step
            dependencies: IDs of steps this depends on
            metadata: Additional metadata

        Returns:
            Step ID
        """
        step_id = f"step_{len(self.steps) + 1}"
        step = PlanStep(
            step_id=step_id,
            step_number=len(self.steps) + 1,
            description=description,
            tool_name=tool_name,
            dependencies=dependencies or [],
            metadata=metadata or {}
        )
        self.steps.append(step)
        return step_id

    def get_next_ready_step(self) -> Optional[PlanStep]:
        """
        Get the next step that is ready to execute

        A step is ready if:
        1. It's pending
        2. All its dependencies are completed

        Returns:
            Next ready step or None
        """
        for step in self.steps:
            if step.status == TaskStatus.PENDING:
                # Check dependencies
                deps_completed = all(
                    self.get_step(sid).status == TaskStatus.COMPLETED
                    for sid in step.dependencies
                )
                if deps_completed:
                    return step
        return None

    def get_step(self, step_id: str) -> Optional[PlanStep]:
        """
        Get a step by ID

        Args:
            step_id: Step ID

        Returns:
            PlanStep or None
        """
        for step in self.steps:
            if step.step_id == step_id:
                return step
        return None

    def mark_step_started(self, step_id: str) -> bool:
        """
        Mark a step as started

        Args:
            step_id: Step ID

        Returns:
            True if successful
        """
        step = self.get_step(step_id)
        if step:
            step.status = TaskStatus.IN_PROGRESS
            step.started_at = datetime.now().isoformat()
            return True
        return False

    def mark_step_completed(
        self,
        step_id: str,
        result: Any = None
    ) -> bool:
        """
        Mark a step as completed

        Args:
            step_id: Step ID
            result: Step result

        Returns:
            True if successful
        """
        step = self.get_step(step_id)
        if step:
            step.status = TaskStatus.COMPLETED
            step.result = result
            step.completed_at = datetime.now().isoformat()
            return True
        return False

    def mark_step_failed(self, step_id: str, error: str) -> bool:
        """
        Mark a step as failed

        Args:
            step_id: Step ID
            error: Error message

        Returns:
            True if successful
        """
        step = self.get_step(step_id)
        if step:
            step.status = TaskStatus.FAILED
            step.error = error
            step.completed_at = datetime.now().isoformat()
            return True
        return False

    def is_complete(self) -> bool:
        """
        Check if plan is complete

        Returns:
            True if all steps are completed
        """
        return all(
            step.status in [TaskStatus.COMPLETED, TaskStatus.SKIPPED]
            for step in self.steps
        )

    def has_failed_steps(self) -> bool:
        """
        Check if any step has failed

        Returns:
            True if any step failed
        """
        return any(step.status == TaskStatus.FAILED for step in self.steps)

    def get_progress(self) -> Dict[str, Any]:
        """
        Get plan progress

        Returns:
            Progress dictionary
        """
        total = len(self.steps)
        completed = sum(1 for s in self.steps if s.status == TaskStatus.COMPLETED)
        failed = sum(1 for s in self.steps if s.status == TaskStatus.FAILED)
        pending = sum(1 for s in self.steps if s.status == TaskStatus.PENDING)
        in_progress = sum(1 for s in self.steps if s.status == TaskStatus.IN_PROGRESS)

        return {
            "total_steps": total,
            "completed": completed,
            "failed": failed,
            "pending": pending,
            "in_progress": in_progress,
            "progress_percent": (completed / total * 100) if total > 0 else 0
        }

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary

        Returns:
            Dictionary representation
        """
        return {
            "goal": self.goal,
            "steps": [s.to_dict() for s in self.steps],
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "progress": self.get_progress()
        }


class PlanningModule:
    """
    Planning Module for task decomposition

    This class implements the Planning Module shown in the diagram.
    It is responsible for:
    1. Breaking complex goals into sub-tasks
    2. Creating execution plans
    3. Managing task dependencies

    Architecture Reference:
    - Planning Module box
    - "Breaks the goal into sub sub-tasks"
    - [Step 1] → [Step 2] → [Step 3]
    """

    def __init__(self):
        """Initialize Planning Module"""
        self.current_plan: Optional[ExecutionPlan] = None

    def create_plan(
        self,
        goal: str,
        task_type: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> ExecutionPlan:
        """
        Create an execution plan from a goal

        This is the main entry point for the Planning Module as shown in diagram.
        It decomposes the goal into actionable steps.

        Args:
            goal: The goal to achieve
            task_type: Optional task type hint
            context: Additional context for planning

        Returns:
            ExecutionPlan object
        """
        # Create new execution plan
        plan = ExecutionPlan(goal)

        # Analyze goal to determine steps
        steps = self._decompose_goal(goal, task_type, context)

        # Add steps to plan
        for step_info in steps:
            plan.add_step(
                description=step_info["description"],
                tool_name=step_info.get("tool"),
                dependencies=step_info.get("depends_on", []),
                metadata=step_info.get("metadata", {})
            )

        self.current_plan = plan
        return plan

    def _decompose_goal(
        self,
        goal: str,
        task_type: Optional[str],
        context: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Decompose goal into actionable steps

        This function analyzes the goal and creates appropriate steps.

        Args:
            goal: The goal to decompose
            task_type: Optional task type
            context: Additional context

        Returns:
            List of step dictionaries
        """
        steps = []
        goal_lower = goal.lower()

        # Generic decomposition strategy
        # In production, this could use LLM to generate more intelligent steps

        # Step 1: Understand/Research
        if any(kw in goal_lower for kw in ["find", "search", "research", "lookup", "what", "who", "where"]):
            steps.append({
                "description": "Search and gather required information",
                "tool": "search",
                "depends_on": []
            })

        # Step 2: Process/Analyze
        steps.append({
            "description": "Process and analyze gathered information",
            "tool": "analyze",
            "depends_on": [steps[-1]["description"]] if steps else []
        })

        # Step 3: Execute/Generate
        if any(kw in goal_lower for kw in ["create", "generate", "make", "build", "write"]):
            steps.append({
                "description": "Execute the requested action",
                "tool": "code_executor",
                "depends_on": [steps[-1]["description"]] if steps else []
            })

        # Step 4: Validate/Verify
        steps.append({
            "description": "Validate and verify the result",
            "tool": "validator",
            "depends_on": [steps[-1]["description"]] if steps else []
        })

        # Step 5: Respond
        steps.append({
            "description": "Generate final response",
            "tool": None,
            "depends_on": [steps[-1]["description"]] if steps else []
        })

        # Convert depends_on from description to step_id
        step_mapping = {}
        for i, step in enumerate(steps):
            step_id = f"step_{i + 1}"
            step_mapping[step["description"]] = step_id

        # Update dependencies
        for step in steps:
            if step.get("depends_on"):
                step["depends_on"] = [
                    step_mapping[d] for d in step["depends_on"] if d in step_mapping
                ]

        return steps

    def update_plan(
        self,
        plan: ExecutionPlan,
        completed_step_id: str,
        result: Any
    ) -> ExecutionPlan:
        """
        Update plan after step completion

        This function marks a step as completed and returns the updated plan.

        Args:
            plan: Current execution plan
            completed_step_id: ID of completed step
            result: Step result

        Returns:
            Updated plan
        """
        plan.mark_step_completed(completed_step_id, result)

        # Check if plan is complete
        if plan.is_complete():
            plan.completed_at = datetime.now().isoformat()

        self.current_plan = plan
        return plan

    def get_next_action(
        self,
        plan: ExecutionPlan
    ) -> Optional[Dict[str, Any]]:
        """
        Get the next action to execute

        This function returns the next ready step from the plan.

        Args:
            plan: Current execution plan

        Returns:
            Next action dictionary or None
        """
        next_step = plan.get_next_ready_step()

        if next_step:
            return {
                "step_id": next_step.step_id,
                "description": next_step.description,
                "tool": next_step.tool_name,
                "metadata": next_step.metadata
            }

        return None

    def get_plan_status(
        self,
        plan: ExecutionPlan
    ) -> Dict[str, Any]:
        """
        Get current plan status

        Args:
            plan: Current execution plan

        Returns:
            Status dictionary
        """
        return {
            "goal": plan.goal,
            "progress": plan.get_progress(),
            "current_step": plan.steps[plan.current_step_index].to_dict() if plan.steps else None,
            "next_action": self.get_next_action(plan),
            "is_complete": plan.is_complete(),
            "has_failures": plan.has_failed_steps()
        }

    def should_retry(
        self,
        plan: ExecutionPlan,
        failed_step_id: str
    ) -> bool:
        """
        Determine if a failed step should be retried

        Args:
            plan: Current execution plan
            failed_step_id: ID of failed step

        Returns:
            True if should retry
        """
        step = plan.get_step(failed_step_id)
        if not step:
            return False

        # Simple retry logic - retry up to 3 times
        retry_count = step.metadata.get("retry_count", 0)
        return retry_count < 3

    def create_recovery_plan(
        self,
        plan: ExecutionPlan,
        failed_step_id: str
    ) -> ExecutionPlan:
        """
        Create a recovery plan for a failed step

        Args:
            plan: Current execution plan
            failed_step_id: ID of failed step

        Returns:
            Recovery plan or None
        """
        failed_step = plan.get_step(failed_step_id)
        if not failed_step:
            return None

        # Mark step as retried
        failed_step.metadata["retry_count"] = failed_step.metadata.get("retry_count", 0) + 1

        # Create recovery plan
        recovery_plan = ExecutionPlan(f"Recovery for: {plan.goal}")

        # Add retry step
        recovery_plan.add_step(
            description=f"Retry: {failed_step.description}",
            tool_name=failed_step.tool_name,
            metadata={"original_step_id": failed_step_id, "retry_count": failed_step.metadata["retry_count"]}
        )

        return recovery_plan


# Singleton instance for easy access
planning_module = PlanningModule()

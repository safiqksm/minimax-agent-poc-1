"""
Tool Execution / Action Layer Implementation

This module implements the Tool Execution / Action Layer from the architecture diagram.
The Tool Execution Layer is responsible for:
1. Executing various tools (MCP, API, Code, DB, Files, GitHub)
2. Handling tool results and observations
3. Managing the task queue

Architecture Reference:
- Tool Execution / Action Layer box in diagram
- "Act" tab
- MCP, API, Code, DB, Files, GitHub tool boxes
- Task Queue and Results labels
"""

from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import json
import re


class ToolType(Enum):
    """Types of tools available"""
    MCP = "mcp"  # Model Context Protocol
    API = "api"  # API calls
    CODE = "code"  # Code execution
    DB = "db"  # Database queries
    FILE = "file"  # File system operations
    GITHUB = "github"  # External services
    SEARCH = "search"  # Web search
    CALCULATOR = "calculator"  # Calculations


@dataclass
class ToolResult:
    """Result from tool execution"""
    tool_name: str
    success: bool
    result: Any
    error: Optional[str] = None
    execution_time_ms: float = 0.0
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "tool_name": self.tool_name,
            "success": self.success,
            "result": str(self.result) if self.result else None,
            "error": self.error,
            "execution_time_ms": self.execution_time_ms,
            "metadata": self.metadata,
            "timestamp": datetime.now().isoformat()
        }


class BaseTool:
    """Base class for all tools"""

    def __init__(self, name: str, tool_type: ToolType):
        """
        Initialize tool

        Args:
            name: Tool name
            tool_type: Type of tool
        """
        self.name = name
        self.tool_type = tool_type
        self.execution_count = 0
        self.total_execution_time = 0.0

    def execute(self, **kwargs) -> ToolResult:
        """
        Execute the tool

        Args:
            **kwargs: Tool-specific arguments

        Returns:
            ToolResult object
        """
        start_time = datetime.now()
        try:
            result = self._execute(**kwargs)
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            self.execution_count += 1
            self.total_execution_time += execution_time

            return ToolResult(
                tool_name=self.name,
                success=True,
                result=result,
                execution_time_ms=execution_time
            )
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            return ToolResult(
                tool_name=self.name,
                success=False,
                result=None,
                error=str(e),
                execution_time_ms=execution_time
            )

    def _execute(self, **kwargs) -> Any:
        """
        Actual tool execution logic

        Override this in subclasses

        Args:
            **kwargs: Tool-specific arguments

        Returns:
            Tool result
        """
        raise NotImplementedError("Subclasses must implement _execute")


class MCPTool(BaseTool):
    """
    MCP (Model Context Protocol) Tool

    Handles Model Context Protocol interactions.
    """

    def __init__(self):
        super().__init__("mcp", ToolType.MCP)

    def _execute(self, context: str, action: str, **kwargs) -> str:
        """
        Execute MCP action

        Args:
            context: MCP context
            action: Action to perform

        Returns:
            MCP response
        """
        # Placeholder implementation
        return f"MCP Response: Processed action '{action}' with context"


class APICallTool(BaseTool):
    """
    API Calls Tool

    Makes HTTP API calls to external services.
    """

    def __init__(self):
        super().__init__("api_caller", ToolType.API)
        self.base_url = "https://api.example.com"  # Placeholder

    def _execute(
        self,
        endpoint: str,
        method: str = "GET",
        headers: Optional[Dict] = None,
        body: Optional[Dict] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Execute API call

        Args:
            endpoint: API endpoint
            method: HTTP method
            headers: Request headers
            body: Request body

        Returns:
            API response
        """
        # Placeholder implementation
        return {
            "status": 200,
            "data": {"message": "API call simulated", "endpoint": endpoint},
            "headers": headers or {}
        }


class CodeExecutorTool(BaseTool):
    """
    Code Execution Tool

    Executes code snippets safely.
    """

    def __init__(self):
        super().__init__("code_executor", ToolType.CODE)

    def _execute(
        self,
        code: str,
        language: str = "python",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Execute code

        Args:
            code: Code to execute
            language: Programming language

        Returns:
            Execution result
        """
        # Placeholder - in production, use sandboxed execution
        result = {
            "language": language,
            "code": code,
            "output": f"[Simulated] Executed {language} code",
            "return_value": None
        }

        # Basic Python simulation
        if language.lower() == "python":
            if "print" in code:
                match = re.search(r'print\([\"\'](.+?)[\"\']\)', code)
                if match:
                    result["output"] = match.group(1)

        return result


class DatabaseQueryTool(BaseTool):
    """
    Database Query Tool

    Executes database queries.
    """

    def __init__(self):
        super().__init__("database_query", ToolType.DB)

    def _execute(
        self,
        query: str,
        database: str = "default",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Execute database query

        Args:
            query: SQL query
            database: Database name

        Returns:
            Query results
        """
        # Placeholder - in production, use actual database connection
        return {
            "query": query,
            "database": database,
            "rows_affected": 0,
            "results": [],
            "message": "Database query simulated"
        }


class FileReaderTool(BaseTool):
    """
    File System Tool

    Reads files from the file system.
    """

    def __init__(self):
        super().__init__("file_reader", ToolType.FILE)

    def _execute(
        self,
        path: str,
        mode: str = "r",
        content: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Read/write file

        Args:
            path: File path
            mode: File mode (r, w, etc.)
            content: Content to write (for write mode)

        Returns:
            File operation result
        """
        # Placeholder - in production, use actual file operations
        if mode == "r":
            return {
                "path": path,
                "mode": mode,
                "content": f"[Simulated] File content from {path}",
                "size": 100
            }
        else:
            return {
                "path": path,
                "mode": mode,
                "bytes_written": len(content) if content else 0,
                "message": f"[Simulated] Wrote to {path}"
            }


class GitHubTool(BaseTool):
    """
    GitHub Tool

    Interacts with GitHub API.
    """

    def __init__(self):
        super().__init__("github", ToolType.GITHUB)
        self.api_token = "placeholder"  # Placeholder

    def _execute(
        self,
        action: str,
        repo: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Execute GitHub action

        Args:
            action: GitHub action (issues, PR, etc.)
            repo: Repository name

        Returns:
            GitHub API response
        """
        # Placeholder implementation
        return {
            "action": action,
            "repo": repo,
            "status": "simulated",
            "message": f"[Simulated] GitHub action '{action}' for repo '{repo}'"
        }


class SearchTool(BaseTool):
    """
    Search Tool

    Performs web or internal searches.
    """

    def __init__(self):
        super().__init__("search", ToolType.SEARCH)

    def _execute(
        self,
        query: str,
        search_type: str = "web",
        limit: int = 5,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """
        Execute search

        Args:
            query: Search query
            search_type: Type of search (web, internal, etc.)
            limit: Maximum results

        Returns:
            Search results
        """
        # Placeholder - in production, use actual search API
        return [
            {
                "title": f"Result {i+1} for '{query}'",
                "url": f"https://example.com/result{i+1}",
                "snippet": f"This is a simulated search result for: {query}",
                "relevance": 1.0 - (i * 0.15)
            }
            for i in range(min(limit, 5))
        ]


class CalculatorTool(BaseTool):
    """
    Calculator Tool

    Performs mathematical calculations.
    """

    def __init__(self):
        super().__init__("calculator", ToolType.CALCULATOR)

    def _execute(
        self,
        expression: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Evaluate mathematical expression

        Args:
            expression: Math expression

        Returns:
            Calculation result
        """
        # Simple calculation simulation
        try:
            # In production, use safe evaluation
            result = {
                "expression": expression,
                "result": "calculated_value",
                "steps": ["Parsed expression", "Evaluated", "Computed result"]
            }
            return result
        except Exception as e:
            raise ValueError(f"Invalid expression: {expression}") from e


class ToolExecutionLayer:
    """
    Tool Execution Layer - Orchestrates all tools

    This class implements the Tool Execution / Action Layer shown in the diagram.
    It manages the task queue and coordinates tool execution.

    Architecture Reference:
    - Tool Execution / Action Layer box
    - "Act" function
    - All tool boxes (MCP, API, Code, DB, Files, GitHub)
    - Task Queue and Results
    """

    def __init__(self):
        """Initialize Tool Execution Layer"""
        # Initialize all available tools
        self.tools: Dict[str, BaseTool] = {
            "mcp": MCPTool(),
            "api_caller": APICallTool(),
            "code_executor": CodeExecutorTool(),
            "database_query": DatabaseQueryTool(),
            "file_reader": FileReaderTool(),
            "github": GitHubTool(),
            "search": SearchTool(),
            "calculator": CalculatorTool()
        }

        # Execution history
        self.execution_history: List[ToolResult] = []
        self.task_queue: List[Dict[str, Any]] = []

    def get_available_tools(self) -> List[str]:
        """
        Get list of available tool names

        Returns:
            List of tool names
        """
        return list(self.tools.keys())

    def execute_tool(
        self,
        tool_name: str,
        **kwargs
    ) -> ToolResult:
        """
        Execute a specific tool

        Args:
            tool_name: Name of tool to execute
            **kwargs: Tool arguments

        Returns:
            ToolResult object
        """
        if tool_name not in self.tools:
            return ToolResult(
                tool_name=tool_name,
                success=False,
                result=None,
                error=f"Tool '{tool_name}' not found"
            )

        tool = self.tools[tool_name]
        result = tool.execute(**kwargs)
        self.execution_history.append(result)

        return result

    def execute_plan(
        self,
        plan: List[Dict[str, Any]]
    ) -> List[ToolResult]:
        """
        Execute a complete plan

        This function executes all steps in a plan and returns results.

        Args:
            plan: List of plan steps

        Returns:
            List of ToolResult objects
        """
        results = []

        for step in plan:
            tool_name = step.get("tool")
            if not tool_name:
                # No tool specified, skip
                continue

            # Execute tool
            result = self.execute_tool(
                tool_name,
                **step.get("params", {})
            )
            results.append(result)

            # Stop if tool failed
            if not result.success:
                break

        return results

    def add_to_queue(
        self,
        task: Dict[str, Any]
    ) -> None:
        """
        Add task to queue

        Args:
            task: Task dictionary
        """
        self.task_queue.append({
            "task": task,
            "added_at": datetime.now().isoformat(),
            "status": "pending"
        })

    def process_queue(self) -> List[ToolResult]:
        """
        Process all queued tasks

        Returns:
            List of results
        """
        results = []

        while self.task_queue:
            task_item = self.task_queue.pop(0)
            task = task_item["task"]

            result = self.execute_tool(
                task.get("tool"),
                **task.get("params", {})
            )
            results.append(result)

            task_item["status"] = "completed"
            task_item["result"] = result.to_dict()

        return results

    def observe_results(
        self,
        results: List[ToolResult]
    ) -> Dict[str, Any]:
        """
        Observe and analyze tool results

        This corresponds to the Observability Layer connection in the diagram.

        Args:
            results: List of tool results

        Returns:
            Observation summary
        """
        total = len(results)
        successful = sum(1 for r in results if r.success)
        failed = total - successful
        total_time = sum(r.execution_time_ms for r in results)

        return {
            "total_executions": total,
            "successful": successful,
            "failed": failed,
            "success_rate": (successful / total * 100) if total > 0 else 0,
            "total_execution_time_ms": total_time,
            "average_execution_time_ms": total_time / total if total > 0 else 0,
            "tools_used": [r.tool_name for r in results]
        }

    def get_execution_history(
        self,
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Get execution history

        Args:
            limit: Optional limit on number of records

        Returns:
            List of execution records
        """
        history = [r.to_dict() for r in self.execution_history]
        if limit:
            history = history[-limit:]
        return history


# Singleton instance for easy access
tool_execution_layer = ToolExecutionLayer()

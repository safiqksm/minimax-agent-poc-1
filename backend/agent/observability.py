"""
Observability Layer Implementation

This module implements the Observability Layer from the architecture diagram.
The Observability Layer is responsible for:
1. Tracing agent execution
2. Collecting logs and metrics
3. Tracking cost and latency
4. Monitoring system health

Architecture Reference:
- Observe box in diagram
- "Observability Layer" subtitle
- "Traces, Logs, Metrics, Cost tracking, Latency monitoring"
"""

from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json
import time


class LogLevel(Enum):
    """Log levels"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class Trace:
    """A single trace entry"""
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    operation_name: str
    start_time: str
    end_time: Optional[str] = None
    duration_ms: float = 0.0
    status: str = "started"
    attributes: Dict[str, Any] = field(default_factory=dict)
    events: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "operation_name": self.operation_name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_ms": self.duration_ms,
            "status": self.status,
            "attributes": self.attributes,
            "events": self.events
        }


@dataclass
class LogEntry:
    """A single log entry"""
    timestamp: str
    level: LogLevel
    message: str
    source: str
    trace_id: Optional[str] = None
    attributes: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "timestamp": self.timestamp,
            "level": self.level.value,
            "message": self.message,
            "source": self.source,
            "trace_id": self.trace_id,
            "attributes": self.attributes
        }


@dataclass
class Metric:
    """A single metric data point"""
    name: str
    value: float
    unit: str
    timestamp: str
    labels: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "timestamp": self.timestamp,
            "labels": self.labels
        }


class ObservabilityLayer:
    """
    Observability Layer for monitoring and tracing

    This class implements the Observability Layer shown in the diagram.
    It provides:
    - Distributed tracing
    - Structured logging
    - Metrics collection
    - Cost tracking
    - Latency monitoring

    Architecture Reference:
    - Observe box in diagram
    - Observability Layer components
    """

    def __init__(self):
        """Initialize Observability Layer"""
        # Storage
        self.traces: Dict[str, Trace] = {}
        self.logs: List[LogEntry] = []
        self.metrics: List[Metric] = []

        # Metrics aggregations
        self.metric_aggregations: Dict[str, List[float]] = {}

        # Cost tracking
        self.total_cost = 0.0
        self.cost_per_request: Dict[str, float] = {}

        # Latency tracking
        self.latencies: List[float] = []
        self.latency_by_operation: Dict[str, List[float]] = {}

        # Trace ID counter
        self._trace_counter = 0

    def generate_trace_id(self) -> str:
        """Generate unique trace ID"""
        self._trace_counter += 1
        return f"trace_{self._trace_counter}_{int(time.time() * 1000)}"

    def start_trace(
        self,
        operation_name: str,
        parent_span_id: Optional[str] = None,
        attributes: Optional[Dict[str, Any]] = None
    ) -> Trace:
        """
        Start a new trace

        Args:
            operation_name: Name of operation being traced
            parent_span_id: Parent trace ID (for nested traces)
            attributes: Additional attributes

        Returns:
            Trace object
        """
        trace_id = self.generate_trace_id()
        span_id = f"span_{int(time.time() * 1000)}"

        trace = Trace(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            operation_name=operation_name,
            start_time=datetime.now().isoformat(),
            attributes=attributes or {}
        )

        self.traces[trace_id] = trace
        return trace

    def end_trace(
        self,
        trace: Trace,
        status: str = "completed"
    ) -> None:
        """
        End a trace

        Args:
            trace: Trace to end
            status: Final status
        """
        trace.end_time = datetime.now().isoformat()
        trace.status = status

        # Calculate duration
        start = datetime.fromisoformat(trace.start_time)
        end = datetime.fromisoformat(trace.end_time)
        trace.duration_ms = (end - start).total_seconds() * 1000

        # Record latency
        self.record_latency(trace.operation_name, trace.duration_ms)

    def add_trace_event(
        self,
        trace: Trace,
        event_name: str,
        attributes: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Add event to trace

        Args:
            trace: Trace to add event to
            event_name: Name of event
            attributes: Event attributes
        """
        trace.events.append({
            "name": event_name,
            "timestamp": datetime.now().isoformat(),
            "attributes": attributes or {}
        })

    def log(
        self,
        level: LogLevel,
        message: str,
        source: str,
        trace_id: Optional[str] = None,
        **attributes
    ) -> LogEntry:
        """
        Add log entry

        Args:
            level: Log level
            message: Log message
            source: Source of log (component name)
            trace_id: Associated trace ID
            **attributes: Additional attributes

        Returns:
            LogEntry object
        """
        entry = LogEntry(
            timestamp=datetime.now().isoformat(),
            level=level,
            message=message,
            source=source,
            trace_id=trace_id,
            attributes=attributes
        )

        self.logs.append(entry)

        # Keep logs bounded
        if len(self.logs) > 10000:
            self.logs = self.logs[-5000:]

        return entry

    def record_metric(
        self,
        name: str,
        value: float,
        unit: str = "count",
        **labels
    ) -> Metric:
        """
        Record a metric

        Args:
            name: Metric name
            value: Metric value
            unit: Unit of measurement
            **labels: Metric labels

        Returns:
            Metric object
        """
        metric = Metric(
            name=name,
            value=value,
            unit=unit,
            timestamp=datetime.now().isoformat(),
            labels=labels
        )

        self.metrics.append(metric)

        # Update aggregation
        if name not in self.metric_aggregations:
            self.metric_aggregations[name] = []
        self.metric_aggregations[name].append(value)

        # Keep metrics bounded
        if len(self.metrics) > 10000:
            self.metrics = self.metrics[-5000:]
            for key in self.metric_aggregations:
                self.metric_aggregations[key] = self.metric_aggregations[key][-5000:]

        return metric

    def record_latency(
        self,
        operation: str,
        latency_ms: float
    ) -> None:
        """
        Record operation latency

        Args:
            operation: Operation name
            latency_ms: Latency in milliseconds
        """
        self.latencies.append(latency_ms)

        if operation not in self.latency_by_operation:
            self.latency_by_operation[operation] = []
        self.latency_by_operation[operation].append(latency_ms)

        self.record_metric(
            f"latency.{operation}",
            latency_ms,
            "ms"
        )

    def record_cost(
        self,
        request_id: str,
        cost: float
    ) -> None:
        """
        Record request cost

        Args:
            request_id: Request identifier
            cost: Cost amount
        """
        self.total_cost += cost
        self.cost_per_request[request_id] = cost

        self.record_metric(
            "cost.request",
            cost,
            "USD"
        )

    def record_token_usage(
        self,
        tokens: int,
        model: str = "gpt-4"
    ) -> None:
        """
        Record token usage

        Args:
            tokens: Number of tokens
            model: Model name
        """
        self.record_metric(
            "tokens.used",
            tokens,
            "tokens",
            model=model
        )

    def get_trace_summary(self) -> Dict[str, Any]:
        """
        Get trace summary

        Returns:
            Summary dictionary
        """
        total_traces = len(self.traces)
        completed = sum(1 for t in self.traces.values() if t.status == "completed")
        failed = sum(1 for t in self.traces.values() if t.status == "failed")

        return {
            "total_traces": total_traces,
            "completed": completed,
            "failed": failed,
            "success_rate": (completed / total_traces * 100) if total_traces > 0 else 0
        }

    def get_log_summary(
        self,
        level: Optional[LogLevel] = None
    ) -> Dict[str, Any]:
        """
        Get log summary

        Args:
            level: Optional filter by level

        Returns:
            Summary dictionary
        """
        logs = self.logs
        if level:
            logs = [l for l in logs if l.level == level]

        return {
            "total_logs": len(logs),
            "by_level": {
                lvl.value: sum(1 for l in logs if l.level == lvl)
                for lvl in LogLevel
            }
        }

    def get_metrics_summary(self) -> Dict[str, Any]:
        """
        Get metrics summary

        Returns:
            Summary dictionary with aggregations
        """
        summary = {}

        for name, values in self.metric_aggregations.items():
            if values:
                summary[name] = {
                    "count": len(values),
                    "sum": sum(values),
                    "avg": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values)
                }

        return summary

    def get_latency_summary(self) -> Dict[str, Any]:
        """
        Get latency summary

        Returns:
            Latency statistics
        """
        if not self.latencies:
            return {
                "total_requests": 0,
                "avg_latency_ms": 0,
                "p50_latency_ms": 0,
                "p95_latency_ms": 0,
                "p99_latency_ms": 0
            }

        sorted_latencies = sorted(self.latencies)
        n = len(sorted_latencies)

        return {
            "total_requests": n,
            "avg_latency_ms": sum(sorted_latencies) / n,
            "min_latency_ms": min(sorted_latencies),
            "max_latency_ms": max(sorted_latencies),
            "p50_latency_ms": sorted_latencies[int(n * 0.5)],
            "p95_latency_ms": sorted_latencies[int(n * 0.95)],
            "p99_latency_ms": sorted_latencies[int(n * 0.99)]
        }

    def get_cost_summary(self) -> Dict[str, Any]:
        """
        Get cost summary

        Returns:
            Cost statistics
        """
        return {
            "total_cost_usd": self.total_cost,
            "requests_with_cost": len(self.cost_per_request),
            "avg_cost_per_request": (
                self.total_cost / len(self.cost_per_request)
                if self.cost_per_request else 0
            )
        }

    def get_observability_summary(self) -> Dict[str, Any]:
        """
        Get complete observability summary

        Returns:
            All observability metrics
        """
        return {
            "traces": self.get_trace_summary(),
            "logs": self.get_log_summary(),
            "metrics": self.get_metrics_summary(),
            "latency": self.get_latency_summary(),
            "cost": self.get_cost_summary()
        }

    def export_traces(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Export traces for external storage/analysis

        Args:
            limit: Maximum number of traces

        Returns:
            List of trace dictionaries
        """
        traces = list(self.traces.values())[-limit:]
        return [t.to_dict() for t in traces]

    def export_logs(
        self,
        limit: int = 100,
        level: Optional[LogLevel] = None
    ) -> List[Dict[str, Any]]:
        """
        Export logs for external storage/analysis

        Args:
            limit: Maximum number of logs
            level: Optional log level filter

        Returns:
            List of log dictionaries
        """
        logs = self.logs
        if level:
            logs = [l for l in logs if l.level == level]
        logs = logs[-limit:]
        return [l.to_dict() for l in logs]


# Singleton instance for easy access
observability_layer = ObservabilityLayer()


# Convenience functions for common operations
def trace_operation(operation_name: str):
    """
    Decorator for tracing function execution

    Args:
        operation_name: Name of operation

    Returns:
        Decorator function
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            trace = observability_layer.start_trace(
                operation_name,
                attributes={"function": func.__name__}
            )
            try:
                result = func(*args, **kwargs)
                observability_layer.end_trace(trace, status="completed")
                return result
            except Exception as e:
                observability_layer.end_trace(trace, status="failed")
                observability_layer.log(
                    LogLevel.ERROR,
                    f"Operation failed: {str(e)}",
                    source="observability",
                    trace_id=trace.trace_id
                )
                raise
        return wrapper
    return decorator

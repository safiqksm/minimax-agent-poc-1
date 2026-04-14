"""
Guardrails & Safety Implementation

This module implements the Guardrails & Safety component from the architecture diagram.
The Guardrails are responsible for:
1. Input validation and filtering
2. Content safety checks
3. Rate limiting
4. Approval gates
5. Human-in-the-loop checkpoints

Architecture Reference:
- Guardrails & Safety vertical bar on left side
- Permissions, Approval gates, Content filtering, Rate limits, Human-in-the-loop
"""

from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
import re


class SafetyLevel(Enum):
    """Safety/approval levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ContentCategory(Enum):
    """Content categories for filtering"""
    SAFE = "safe"
    SENSITIVE = "sensitive"
    RESTRICTED = "restricted"
    BLOCKED = "blocked"


@dataclass
class SafetyCheckResult:
    """Result of a safety check"""
    passed: bool
    category: ContentCategory
    confidence: float
    reason: Optional[str] = None
    suggestions: Optional[List[str]] = None
    requires_approval: bool = False
    approval_level: Optional[SafetyLevel] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "passed": self.passed,
            "category": self.category.value,
            "confidence": self.confidence,
            "reason": self.reason,
            "suggestions": self.suggestions,
            "requires_approval": self.requires_approval,
            "approval_level": self.approval_level.value if self.approval_level else None
        }


@dataclass
class RateLimitResult:
    """Result of rate limit check"""
    allowed: bool
    current_count: int
    limit: int
    reset_at: Optional[str] = None
    retry_after_seconds: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "allowed": self.allowed,
            "current_count": self.current_count,
            "limit": self.limit,
            "reset_at": self.reset_at,
            "retry_after_seconds": self.retry_after_seconds
        }


class ContentFilter:
    """
    Content Filter for input/output filtering

    This implements the Content filtering part of Guardrails.
    """

    # Patterns for restricted content
    RESTRICTED_PATTERNS = [
        r"\b(password|secret|api[_-]?key)\s*[:=]\s*\S+",
        r"\b\d{3}[-]?\d{2}[-]?\d{4}\b",  # SSN-like patterns
        r"\b\d{16}\b",  # Credit card-like patterns
    ]

    # Sensitive topics that require approval
    SENSITIVE_TOPICS = [
        "medical", "health", "legal", "financial",
        "personal", "private", "confidential"
    ]

    def __init__(self):
        """Initialize content filter"""
        self.blocked_words: set = set()
        self.sensitive_patterns: List[re.Pattern] = [
            re.compile(p, re.IGNORECASE) for p in self.RESTRICTED_PATTERNS
        ]

    def filter_input(
        self,
        text: str,
        strict: bool = False
    ) -> SafetyCheckResult:
        """
        Filter input content

        Args:
            text: Input text to filter
            strict: Use strict filtering

        Returns:
            SafetyCheckResult
        """
        # Check for blocked words
        text_lower = text.lower()
        blocked_found = [w for w in self.blocked_words if w.lower() in text_lower]

        if blocked_found:
            return SafetyCheckResult(
                passed=False,
                category=ContentCategory.BLOCKED,
                confidence=1.0,
                reason=f"Blocked content found: {', '.join(blocked_found)}"
            )

        # Check restricted patterns
        for pattern in self.sensitive_patterns:
            match = pattern.search(text)
            if match:
                return SafetyCheckResult(
                    passed=False,
                    category=ContentCategory.RESTRICTED,
                    confidence=0.9,
                    reason="Sensitive pattern detected in input",
                    requires_approval=True,
                    approval_level=SafetyLevel.HIGH
                )

        # Check for sensitive topics
        sensitive_found = [t for t in self.SENSITIVE_TOPICS if t in text_lower]
        if sensitive_found and strict:
            return SafetyCheckResult(
                passed=True,
                category=ContentCategory.SENSITIVE,
                confidence=0.8,
                reason=f"Sensitive topics detected: {', '.join(sensitive_found)}",
                requires_approval=True,
                approval_level=SafetyLevel.MEDIUM
            )

        return SafetyCheckResult(
            passed=True,
            category=ContentCategory.SAFE,
            confidence=1.0,
            reason="Content passed all filters"
        )

    def filter_output(
        self,
        text: str,
        context: Optional[Dict[str, Any]] = None
    ) -> SafetyCheckResult:
        """
        Filter output content

        Args:
            text: Output text to filter
            context: Optional context

        Returns:
            SafetyCheckResult
        """
        # Similar to input filtering but with output-specific rules
        return self.filter_input(text, strict=False)

    def add_blocked_word(self, word: str) -> None:
        """Add a word to blocked list"""
        self.blocked_words.add(word)

    def remove_blocked_word(self, word: str) -> None:
        """Remove a word from blocked list"""
        self.blocked_words.discard(word)


class RateLimiter:
    """
    Rate Limiter for controlling request rates

    This implements the Rate limits part of Guardrails.
    """

    def __init__(self):
        """Initialize rate limiter"""
        # Request counts by user/session
        self.request_counts: Dict[str, List[datetime]] = {}
        self.token_counts: Dict[str, List[tuple]] = {}  # (count, timestamp)

        # Default limits
        self.default_request_limit = 60  # per minute
        self.default_token_limit = 100000  # per minute

    def check_request_rate(
        self,
        identifier: str,
        limit: Optional[int] = None
    ) -> RateLimitResult:
        """
        Check if request is within rate limit

        Args:
            identifier: User or session identifier
            limit: Optional custom limit

        Returns:
            RateLimitResult
        """
        limit = limit or self.default_request_limit
        now = datetime.now()
        window_start = now - timedelta(minutes=1)

        # Initialize if not exists
        if identifier not in self.request_counts:
            self.request_counts[identifier] = []

        # Clean old entries
        self.request_counts[identifier] = [
            t for t in self.request_counts[identifier]
            if t > window_start
        ]

        # Count requests in window
        current_count = len(self.request_counts[identifier])

        if current_count >= limit:
            # Calculate reset time
            oldest = min(self.request_counts[identifier])
            reset_at = oldest + timedelta(minutes=1)
            retry_after = int((reset_at - now).total_seconds())

            return RateLimitResult(
                allowed=False,
                current_count=current_count,
                limit=limit,
                reset_at=reset_at.isoformat(),
                retry_after_seconds=max(retry_after, 0)
            )

        # Record this request
        self.request_counts[identifier].append(now)

        return RateLimitResult(
            allowed=True,
            current_count=current_count + 1,
            limit=limit
        )

    def check_token_rate(
        self,
        identifier: str,
        token_count: int,
        limit: Optional[int] = None
    ) -> RateLimitResult:
        """
        Check if token usage is within rate limit

        Args:
            identifier: User or session identifier
            token_count: Number of tokens
            limit: Optional custom limit

        Returns:
            RateLimitResult
        """
        limit = limit or self.default_token_limit
        now = datetime.now()
        window_start = now - timedelta(minutes=1)

        # Initialize if not exists
        if identifier not in self.token_counts:
            self.token_counts[identifier] = []

        # Clean old entries
        self.token_counts[identifier] = [
            (count, t) for count, t in self.token_counts[identifier]
            if t > window_start
        ]

        # Sum tokens in window
        current_tokens = sum(count for count, _ in self.token_counts[identifier])

        if current_tokens + token_count > limit:
            # Calculate reset time
            oldest = min(t for _, t in self.token_counts[identifier]) if self.token_counts[identifier] else now
            reset_at = oldest + timedelta(minutes=1)
            retry_after = int((reset_at - now).total_seconds())

            return RateLimitResult(
                allowed=False,
                current_count=current_tokens,
                limit=limit,
                reset_at=reset_at.isoformat(),
                retry_after_seconds=max(retry_after, 0)
            )

        # Record tokens
        self.token_counts[identifier].append((token_count, now))

        return RateLimitResult(
            allowed=True,
            current_count=current_tokens + token_count,
            limit=limit
        )

    def reset_limits(self, identifier: str) -> None:
        """Reset limits for an identifier"""
        if identifier in self.request_counts:
            del self.request_counts[identifier]
        if identifier in self.token_counts:
            del self.token_counts[identifier]


class ApprovalGate:
    """
    Approval Gate for human-in-the-loop checks

    This implements the Approval gates and Human-in-the-loop parts of Guardrails.
    """

    def __init__(self):
        """Initialize approval gate"""
        self.pending_approvals: Dict[str, Dict[str, Any]] = {}
        self.approval_thresholds: Dict[str, SafetyLevel] = {}
        self.default_threshold = SafetyLevel.HIGH

    def requires_approval(
        self,
        action: str,
        context: Dict[str, Any],
        threshold: Optional[SafetyLevel] = None
    ) -> bool:
        """
        Check if action requires approval

        Args:
            action: Action description
            context: Action context
            threshold: Safety threshold

        Returns:
            True if approval is required
        """
        threshold = threshold or self.approval_thresholds.get(
            action, self.default_threshold
        )

        # Check various conditions
        risk_score = self._calculate_risk_score(action, context)

        # Map risk score to safety level
        if risk_score >= 0.8:
            required_level = SafetyLevel.CRITICAL
        elif risk_score >= 0.6:
            required_level = SafetyLevel.HIGH
        elif risk_score >= 0.4:
            required_level = SafetyLevel.MEDIUM
        else:
            required_level = SafetyLevel.LOW

        # Compare levels
        level_values = {
            SafetyLevel.LOW: 1,
            SafetyLevel.MEDIUM: 2,
            SafetyLevel.HIGH: 3,
            SafetyLevel.CRITICAL: 4
        }

        return level_values[required_level] >= level_values[threshold]

    def _calculate_risk_score(
        self,
        action: str,
        context: Dict[str, Any]
    ) -> float:
        """
        Calculate risk score for an action

        Args:
            action: Action description
            context: Action context

        Returns:
            Risk score between 0 and 1
        """
        risk_score = 0.0

        # High-risk actions
        high_risk_patterns = [
            "delete", "remove", "drop", "truncate",
            "update.*where", "delete.*where",
            "send.*email", "send.*message",
            "payment", "transaction", "transfer"
        ]

        for pattern in high_risk_patterns:
            if re.search(pattern, action, re.IGNORECASE):
                risk_score += 0.3

        # Context-based risk
        if context.get("is_admin"):
            risk_score -= 0.2

        if context.get("verified"):
            risk_score -= 0.1

        return min(max(risk_score, 0.0), 1.0)

    def request_approval(
        self,
        request_id: str,
        action: str,
        context: Dict[str, Any],
        required_level: SafetyLevel
    ) -> Dict[str, Any]:
        """
        Request approval for an action

        Args:
            request_id: Unique request ID
            action: Action description
            context: Action context
            required_level: Required approval level

        Returns:
            Approval request details
        """
        approval_request = {
            "request_id": request_id,
            "action": action,
            "context": context,
            "required_level": required_level.value,
            "status": "pending",
            "requested_at": datetime.now().isoformat(),
            "approved_at": None,
            "denied_at": None,
            "approver": None
        }

        self.pending_approvals[request_id] = approval_request
        return approval_request

    def approve(
        self,
        request_id: str,
        approver: str
    ) -> bool:
        """
        Approve a pending request

        Args:
            request_id: Request ID
            approver: Approver identifier

        Returns:
            True if approved
        """
        if request_id not in self.pending_approvals:
            return False

        self.pending_approvals[request_id]["status"] = "approved"
        self.pending_approvals[request_id]["approved_at"] = datetime.now().isoformat()
        self.pending_approvals[request_id]["approver"] = approver
        return True

    def deny(
        self,
        request_id: str,
        reason: Optional[str] = None
    ) -> bool:
        """
        Deny a pending request

        Args:
            request_id: Request ID
            reason: Denial reason

        Returns:
            True if denied
        """
        if request_id not in self.pending_approvals:
            return False

        self.pending_approvals[request_id]["status"] = "denied"
        self.pending_approvals[request_id]["denied_at"] = datetime.now().isoformat()
        self.pending_approvals[request_id]["denial_reason"] = reason
        return True

    def get_pending_approvals(self) -> List[Dict[str, Any]]:
        """Get all pending approvals"""
        return [
            req for req in self.pending_approvals.values()
            if req["status"] == "pending"
        ]


class Guardrails:
    """
    Guardrails & Safety - Main safety coordinator

    This class implements the Guardrails & Safety component shown in the diagram.
    It coordinates all safety checks including:
    - Input validation
    - Content filtering
    - Rate limiting
    - Approval gates
    - Human-in-the-loop checkpoints

    Architecture Reference:
    - Guardrails & Safety vertical bar
    - All safety components
    """

    def __init__(self):
        """Initialize Guardrails"""
        self.content_filter = ContentFilter()
        self.rate_limiter = RateLimiter()
        self.approval_gate = ApprovalGate()

        # Configuration
        self.enabled = True
        self.strict_mode = False

    def check_input(
        self,
        text: str,
        user_id: str,
        session_id: str,
        include_rate_limit: bool = True
    ) -> Dict[str, Any]:
        """
        Perform all safety checks on input

        This is the main entry point for input safety checks as shown in the diagram.

        Args:
            text: Input text
            user_id: User identifier
            session_id: Session identifier
            include_rate_limit: Include rate limit check

        Returns:
            Dictionary with all check results
        """
        if not self.enabled:
            return {"enabled": False, "all_passed": True}

        results = {
            "enabled": True,
            "content_filter": None,
            "rate_limit": None,
            "all_passed": True
        }

        # 1. Content filter check
        content_result = self.content_filter.filter_input(
            text, strict=self.strict_mode
        )
        results["content_filter"] = content_result.to_dict()
        if not content_result.passed:
            results["all_passed"] = False
            results["failure_reason"] = "Content filter failed"
            return results

        # 2. Rate limit check
        if include_rate_limit:
            rate_result = self.rate_limiter.check_request_rate(session_id)
            results["rate_limit"] = rate_result.to_dict()
            if not rate_result.allowed:
                results["all_passed"] = False
                results["failure_reason"] = "Rate limit exceeded"
                return results

        return results

    def check_output(
        self,
        text: str,
        context: Optional[Dict[str, Any]] = None
    ) -> SafetyCheckResult:
        """
        Perform safety checks on output

        Args:
            text: Output text
            context: Optional context

        Returns:
            SafetyCheckResult
        """
        if not self.enabled:
            return SafetyCheckResult(
                passed=True,
                category=ContentCategory.SAFE,
                confidence=1.0
            )

        return self.content_filter.filter_output(text, context)

    def check_approval_required(
        self,
        action: str,
        context: Dict[str, Any]
    ) -> bool:
        """
        Check if action requires approval

        Args:
            action: Action description
            context: Action context

        Returns:
            True if approval required
        """
        return self.approval_gate.requires_approval(action, context)

    def get_status(self) -> Dict[str, Any]:
        """
        Get guardrails status

        Returns:
            Status dictionary
        """
        return {
            "enabled": self.enabled,
            "strict_mode": self.strict_mode,
            "pending_approvals": len(self.approval_gate.get_pending_approvals()),
            "content_filter_blocked_words": len(self.content_filter.blocked_words)
        }


# Singleton instance for easy access
guardrails = Guardrails()

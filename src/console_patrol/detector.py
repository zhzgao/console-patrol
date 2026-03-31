"""Console message detection engine."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from .rules import RuleRegistry, DetectionRule, Severity
from .rules.antd import ANTD_RULES
from .rules.react import REACT_RULES
from .rules.element import ELEMENT_RULES


@dataclass
class ConsoleMessage:
    """A single console message."""
    type: str           # 'error', 'warn', 'log', 'info'
    text: str
    timestamp: datetime = field(default_factory=datetime.now)
    location: Optional[str] = None
    stack: Optional[str] = None


@dataclass
class DetectedIssue:
    """A detected issue from a console message."""
    rule_id: str
    rule_name: str
    severity: Severity
    message: str
    suggestion: str
    framework: Optional[str]
    location: Optional[str] = None
    raw_text: str = ""
    documentation: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "severity": self.severity.value,
            "message": self.message,
            "suggestion": self.suggestion,
            "framework": self.framework,
            "location": self.location,
            "raw_text": self.raw_text,
            "documentation": self.documentation,
        }


class ConsoleDetector:
    """Detects issues from console messages."""

    def __init__(self, frameworks: Optional[list[str]] = None):
        """
        Initialize detector.

        Args:
            frameworks: List of frameworks to enable rules for.
                      If None, all frameworks are enabled.
                      Options: 'antd', 'react', 'element'
        """
        self.registry = RuleRegistry()
        self._register_default_rules()

        if frameworks:
            self._enabled_frameworks = frameworks
        else:
            self._enabled_frameworks = ["antd", "react", "element"]

    def _register_default_rules(self) -> None:
        """Register all built-in rules."""
        for rule in ANTD_RULES + REACT_RULES + ELEMENT_RULES:
            self.registry.register(rule)

    def _is_framework_enabled(self, framework: Optional[str]) -> bool:
        """Check if a framework's rules should be applied."""
        if framework is None:
            return True
        return framework in self._enabled_frameworks

    def detect(self, messages: list[ConsoleMessage]) -> list[DetectedIssue]:
        """
        Detect issues from console messages.

        Args:
            messages: List of console messages to analyze

        Returns:
            List of detected issues
        """
        issues = []

        # Build combined pattern for fast filtering
        all_patterns = []
        pattern_to_rule = {}

        for rule in self.registry.all():
            if not self._is_framework_enabled(rule.framework):
                continue
            for pattern in rule.patterns:
                all_patterns.append((pattern, rule))

        for msg in messages:
            # Skip non-error and non-warn unless it's a critical pattern
            if msg.type not in ("error", "warn"):
                # Check for P0 JS errors anyway
                for pattern, rule in all_patterns:
                    if rule.severity == Severity.P0:
                        m = pattern.search(msg.text)
                        if m:
                            issues.append(self._create_issue(rule, msg))
                            break
                continue

            # Match against all enabled rules
            for pattern, rule in all_patterns:
                m = pattern.search(msg.text)
                if m:
                    issues.append(self._create_issue(rule, msg))
                    break

        return issues

    def _create_issue(self, rule: DetectionRule, msg: ConsoleMessage) -> DetectedIssue:
        """Create a DetectedIssue from a matched rule and message."""
        return DetectedIssue(
            rule_id=rule.id,
            rule_name=rule.name,
            severity=rule.severity,
            message=rule.message_template,
            suggestion=rule.suggestion,
            framework=rule.framework,
            location=msg.location,
            raw_text=msg.text,
            documentation=rule.documentation,
        )

    def detect_text(self, text: str) -> list[DetectedIssue]:
        """Detect issues from raw text (single message)."""
        msg = ConsoleMessage(type="error", text=text)
        return self.detect([msg])

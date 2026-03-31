"""Base detection rule definitions."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Severity(Enum):
    """Issue severity levels."""
    P0 = "P0"  # Fatal - immediate fix required
    P1 = "P1"  # Warning - fix before release
    P2 = "P2"  # Hint - consider fixing


@dataclass
class DetectionRule:
    """A single detection rule."""

    id: str
    name: str
    severity: Severity
    patterns: list[re.Pattern]
    message_template: str
    suggestion: str = ""
    framework: Optional[str] = None  # e.g., "antd", "react", "element"
    documentation: Optional[str] = None

    def match(self, text: str) -> Optional[dict]:
        """Check if text matches any pattern. Returns matched groups if matched."""
        for pattern in self.patterns:
            m = pattern.search(text)
            if m:
                return m.groupdict() if m.groupdict() else m.groups()
        return None


class RuleRegistry:
    """Registry for all detection rules."""

    def __init__(self):
        self._rules: dict[str, DetectionRule] = {}

    def register(self, rule: DetectionRule) -> None:
        """Register a detection rule."""
        self._rules[rule.id] = rule

    def get(self, rule_id: str) -> Optional[DetectionRule]:
        """Get a rule by ID."""
        return self._rules.get(rule_id)

    def get_by_framework(self, framework: str) -> list[DetectionRule]:
        """Get all rules for a specific framework."""
        return [r for r in self._rules.values() if r.framework == framework]

    def get_by_severity(self, severity: Severity) -> list[DetectionRule]:
        """Get all rules for a specific severity."""
        return [r for r in self._rules.values() if r.severity == severity]

    def all(self) -> list[DetectionRule]:
        """Get all registered rules."""
        return list(self._rules.values())

    def match(self, text: str) -> list[tuple[DetectionRule, any]]:
        """Match text against all rules. Returns list of (rule, match_result)."""
        results = []
        for rule in self._rules.values():
            match = rule.match(text)
            if match:
                results.append((rule, match))
        return results


def build_pattern(pattern_str: str, flags: int = re.IGNORECASE | re.MULTILINE) -> re.Pattern:
    """Build a compiled regex pattern."""
    return re.compile(pattern_str, flags)

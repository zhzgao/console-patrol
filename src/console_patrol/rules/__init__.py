"""Rule engine for console message detection."""

from .base import DetectionRule, Severity, RuleRegistry
from .antd import ANTD_RULES
from .react import REACT_RULES
from .element import ELEMENT_RULES

__all__ = [
    "DetectionRule",
    "Severity",
    "RuleRegistry",
    "ANTD_RULES",
    "REACT_RULES",
    "ELEMENT_RULES",
]

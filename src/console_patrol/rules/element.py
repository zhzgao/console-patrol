"""Detection rules for Element UI (Vue)."""

from ..rules.base import DetectionRule, Severity, build_pattern

ELEMENT_RULES = [
    # P1: ElForm validate error
    DetectionRule(
        id="element-form-validate",
        name="Element UI Form validation error",
        severity=Severity.P1,
        patterns=[
            build_pattern(r"\[Element Warn\]: prop's validator failed:"),
            build_pattern(r"\[Element Warn\]: scope should be existed when using scoped slot"),
        ],
        message_template="Element UI form validation issue",
        suggestion="Check form item props and validation rules configuration.",
        framework="element",
    ),

    # P2: Table slot warning
    DetectionRule(
        id="element-table-slot",
        name="Element UI Table slot warning",
        severity=Severity.P2,
        patterns=[
            build_pattern(r"\[Element Warn\]: slot .* is Flattening slots"),
        ],
        message_template="Element UI Table slot structure issue",
        suggestion="Ensure table column slots are properly nested.",
        framework="element",
    ),
]

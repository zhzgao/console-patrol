"""Detection rules for React core."""

from ..rules.base import DetectionRule, Severity, build_pattern

REACT_RULES = [
    # P0: JS exception / Error boundary
    DetectionRule(
        id="react-uncaught-error",
        name="Uncaught JavaScript error",
        severity=Severity.P0,
        patterns=[
            build_pattern(r"Uncaught (TypeError|ReferenceError|SyntaxError|RangeError):"),
        ],
        message_template="Unhandled JavaScript exception",
        suggestion="Check browser console for full stack trace. Check for undefined/null access.",
        framework="react",
    ),

    # P0: Chunk load failure
    DetectionRule(
        id="react-chunk-load-error",
        name="React chunk load failure",
        severity=Severity.P0,
        patterns=[
            build_pattern(r"Failed to fetch dynamically imported module"),
            build_pattern(r"Loading (CSS|chunk) .* failed"),
        ],
        message_template="Module or chunk failed to load",
        suggestion="Check network tab. May indicate build error or missing file.",
        framework="react",
    ),

    # P1: Hooks rules violation
    DetectionRule(
        id="react-hooks-rules",
        name="React Hooks rules violation",
        severity=Severity.P1,
        patterns=[
            build_pattern(r"Warning: React has detected a change in the order of hook calls"),
            build_pattern(r"Warning: Cannot update a component.*while rendering a different component"),
        ],
        message_template="React Hooks rules violation",
        suggestion="Ensure hooks are called unconditionally in the same order. "
                   "Move state updates to event handlers or useEffect.",
        framework="react",
        documentation="https://react.dev/reference/rules/rules-of-hooks",
    ),

    # P1: StrictMode double mount
    DetectionRule(
        id="react-strict-mode-effect",
        name="React StrictMode side effect issue",
        severity=Severity.P1,
        patterns=[
            build_pattern(r"Warning: An update to .* inside a test was wrapped in act\(\)"),
        ],
        message_template="State update during render in StrictMode",
        suggestion="Move side effects to useEffect or event handlers.",
        framework="react",
    ),

    # P2: Missing key in list
    DetectionRule(
        id="react-list-missing-key",
        name="React list missing key",
        severity=Severity.P2,
        patterns=[
            build_pattern(r"Warning: Each child in a list should have a unique 'key' prop"),
        ],
        message_template="List item missing key prop",
        suggestion="Add a stable key to each child in list: key={item.id} or key={index} as fallback.",
        framework="react",
    ),

    # P2: Deprecated API usage
    DetectionRule(
        id="react-deprecated-api",
        name="Deprecated React API usage",
        severity=Severity.P2,
        patterns=[
            build_pattern(r"Warning: .* is deprecated in React"),
        ],
        message_template="Using deprecated React API",
        suggestion="Check React changelog for replacement API.",
        framework="react",
    ),
]

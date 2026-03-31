# ConsolePatrol Rule System

ConsolePatrol uses a rule-based detection engine to identify console errors and warnings.

## Rule Structure

Each rule consists of:

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Unique identifier (e.g., `antd-useForm-unhooked`) |
| `name` | string | Human-readable name |
| `severity` | Severity | P0, P1, or P2 |
| `patterns` | list[Pattern] | Regex patterns to match |
| `message_template` | string | Brief description |
| `suggestion` | string | How to fix |
| `framework` | string | Associated framework |
| `documentation` | string | Link to docs (optional) |

## Severity Levels

| Level | Meaning | Exit Code | Color |
|-------|---------|-----------|-------|
| P0 | Fatal - crashes, uncaught exceptions | 2 | 🔴 Red |
| P1 | Warning - framework issues, anti-patterns | 1 | 🟡 Yellow |
| P2 | Hint - code smell, best practice | 0 | 🔵 Blue |

## Built-in Rules

### Ant Design

| Rule ID | Severity | Description |
|---------|----------|-------------|
| `antd-useForm-unhooked` | P1 | `form.getFieldValue()` called outside form context |
| `antd-modal-context` | P1 | Static modal methods in React 18 |
| `antd-tree-missing-keys` | P1 | Tree component contains wildcard in checkedKeys |
| `antd-datepicker-isbetween` | P1 | dayjs `isBetween` plugin not imported |
| `antd-cascader-changeOnSelect` | P2 | Cascader `changeOnSelect` without `showSearch` |
| `antd-table-duplicate-key` | P0 | Duplicate key in Table data |

### React

| Rule ID | Severity | Description |
|---------|----------|-------------|
| `react-uncaught-error` | P0 | Uncaught JavaScript exception |
| `react-chunk-load-error` | P0 | Module or chunk failed to load |
| `react-hooks-rules` | P1 | React Hooks rules violation |
| `react-strict-mode-effect` | P1 | State update during render in StrictMode |
| `react-list-missing-key` | P2 | List item missing key prop |
| `react-deprecated-api` | P2 | Using deprecated React API |

### Element UI

| Rule ID | Severity | Description |
|---------|----------|-------------|
| `element-form-validate` | P1 | Form validation issue |
| `element-table-slot` | P2 | Table slot structure issue |

## Adding Custom Rules

```python
from console_patrol.rules.base import DetectionRule, Severity, build_pattern
from console_patrol.detector import ConsoleDetector

# Create custom rule
custom_rule = DetectionRule(
    id="myapp-custom-error",
    name="MyApp Custom Error",
    severity=Severity.P1,
    patterns=[build_pattern(r"\[myapp\]: Custom error occurred")],
    message_template="MyApp custom error detected",
    suggestion="Check MyApp documentation",
    framework="myapp",
)

# Use with detector
detector = ConsoleDetector()
detector.registry.register(custom_rule)
```

## Rule Matching

Rules are matched using regex patterns. Multiple patterns can be added to a single rule:

```python
patterns = [
    build_pattern(r"Error: something went wrong"),
    build_pattern(r"\[Error\] something failed"),
]
```

# ConsolePatrol API Reference

## ConsolePatrol

Main orchestrator class for scanning web applications.

### Constructor

```python
ConsolePatrol(
    wait_time: float = 2.0,
    capture_screenshots: bool = False,
    screenshot_dir: str = "./screenshots",
    output_dir: str = "./reports",
    frameworks: Optional[list[str]] = None,
)
```

### Methods

#### scan_async()

```python
async scan_async(
    url: str,
    routes: Optional[list[str]] = None,
    router_type: Optional[str] = None,
    base_path: str = "",
    detect_framework: bool = True,
    auto_discover: bool = False,
) -> PatrolResult
```

#### scan()

Synchronous wrapper for `scan_async()`.

#### scan_and_report()

```python
scan_and_report(
    url: str,
    routes: Optional[list[str]] = None,
    formats: Optional[list[str]] = None,
) -> dict
```

## ConsoleDetector

```python
ConsoleDetector(frameworks: Optional[list[str]] = None)
detector.detect(messages: list[ConsoleMessage]) -> list[DetectedIssue]
detector.detect_text(text: str) -> list[DetectedIssue]
```

## Reporter

```python
Reporter(output_dir: str = "./reports")
reporter.generate(report: Report, formats: list[str]) -> dict[str, str]
```

## Severity Levels

| Level | Meaning | Exit Code |
|-------|---------|-----------|
| P0 | Fatal (crashes, exceptions) | 2 |
| P1 | Warning (framework issues) | 1 |
| P2 | Hint (code smell) | 0 |

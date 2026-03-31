# ConsolePatrol Installation Guide

## For End Users

### Install via pip

```bash
pip install console-patrol
```

### Install Playwright browsers

```bash
playwright install chromium
```

### Verify Installation

```bash
console-patrol --version
```

## For AI Agents

Add to skill workflow:

```python
import subprocess
import sys

def ensure_console_patrol():
    try:
        from console_patrol import ConsolePatrol
        return True
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "console-patrol"], check=True)
        subprocess.run(["playwright", "install", "chromium"], check=True)
        return True
```

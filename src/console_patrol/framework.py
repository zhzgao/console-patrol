"""Framework detection for web applications."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional
from urllib.parse import urlparse

from playwright.async_api import Page, async_playwright


class RouterType(Enum):
    """Supported router types."""
    REACT = "react"         # React Router
    VUE = "vue"            # Vue Router
    ANGULAR = "angular"     # Angular Router
    NEXT = "next"           # Next.js
    VITE = "vite"           # Vite SPA
    UNKNOWN = "unknown"


@dataclass
class FrameworkInfo:
    """Detected framework information."""
    router_type: RouterType
    ui_framework: Optional[str]  # 'antd', 'element-ui', 'chakra', etc.
    frontend_framework: Optional[str]  # 'react', 'vue', 'angular'
    version: Optional[str] = None


class FrameworkDetector:
    """Detects frontend framework from page source."""

    # Patterns for UI framework detection
    UI_PATTERNS = {
        "antd": [
            r"antd[@\d\.]*\.min\.css",
            r"antd-\d+\.\d+\.\d+",
            r"/_next/static/chunks/main-[^.]+\.js",  # Next.js + antd
        ],
        "element-ui": [
            r"element-ui[^.]*\.css",
            r"element-ui@\d+\.\d+\.\d+",
        ],
        "chakra-ui": [
            r"@chakra-ui/react",
            r"chakra-ui[^.]*\.css",
        ],
        "mui": [
            r"@mui/(material|system)",
            r"mui[^.]*\.css",
        ],
    }

    # Patterns for router/framework detection
    FRAMEWORK_PATTERNS = {
        "react": [
            r"react@(\d+\.\d+\.\d+)",
            r"useState|useEffect|createElement",
            r'"react":\s*"',
        ],
        "vue": [
            r"vue@(\d+\.\d+\.\d+)",
            r"Vue\.",
            r'"vue":\s*"',
        ],
        "angular": [
            r"@angular/core",
            r"ng-version",
        ],
    }

    # Router detection patterns
    ROUTER_PATTERNS = {
        RouterType.REACT: [
            r"react-router",
            r"react-router-dom",
            r"/\/_next/",
            r".*\.hot-update\.json",
        ],
        RouterType.VUE: [
            r"vue-router",
            r"vue-router@",
        ],
        RouterType.NEXT: [
            r"__NEXT_DATA__",
            r"_next/static",
            r"next\.js",
        ],
    }

    async def detect(self, url: str) -> FrameworkInfo:
        """
        Detect framework from URL or page.

        Args:
            url: Target URL

        Returns:
            FrameworkInfo with detected framework details
        """
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)
                html = await page.content()
            except Exception:
                html = ""
            finally:
                await browser.close()

        return self._detect_from_html(html)

    def _detect_from_html(self, html: str) -> FrameworkInfo:
        """Detect framework from HTML content."""
        # Detect UI framework
        ui_framework = None
        for name, patterns in self.UI_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, html, re.IGNORECASE):
                    ui_framework = name
                    break
            if ui_framework:
                break

        # Detect frontend framework
        frontend_framework = None
        for name, patterns in self.FRAMEWORK_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, html, re.IGNORECASE):
                    frontend_framework = name
                    break
            if frontend_framework:
                break

        # Detect router type
        router_type = RouterType.UNKNOWN
        for rtype, patterns in self.ROUTER_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, html, re.IGNORECASE):
                    router_type = rtype
                    break
            if router_type != RouterType.UNKNOWN:
                break

        return FrameworkInfo(
            router_type=router_type,
            ui_framework=ui_framework,
            frontend_framework=frontend_framework,
        )

    @staticmethod
    def suggest_frameworks(info: FrameworkInfo) -> list[str]:
        """Suggest which rule frameworks to enable based on detection."""
        frameworks = []

        if info.ui_framework:
            frameworks.append(info.ui_framework)

        if info.frontend_framework:
            frameworks.append(info.frontend_framework)

        return frameworks if frameworks else ["react", "antd"]  # Safe defaults

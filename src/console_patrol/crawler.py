"""Page crawler with route discovery."""

from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Callable

from playwright.async_api import Page, async_playwright, Browser, BrowserContext

from .detector import ConsoleMessage


@dataclass
class PageResult:
    """Result of crawling a single page."""
    url: str
    path: str
    title: str
    console_messages: list[ConsoleMessage] = field(default_factory=list)
    screenshot_path: Optional[str] = None
    error: Optional[str] = None
    load_time: float = 0.0


@dataclass
class CrawlResult:
    """Result of crawling multiple pages."""
    pages: list[PageResult]
    total_pages: int
    duration: float
    base_url: str


class PageCrawler:
    """Crawls pages and captures console messages."""

    def __init__(
        self,
        wait_time: float = 2.0,
        viewport_size: tuple[int, int] = (1920, 1080),
        capture_screenshots: bool = False,
        screenshot_dir: str = "./screenshots",
    ):
        """
        Initialize crawler.

        Args:
            wait_time: Seconds to wait after page load for console messages
            viewport_size: Browser viewport (width, height)
            capture_screenshots: Whether to capture screenshots on errors
            screenshot_dir: Directory to save screenshots
        """
        self.wait_time = wait_time
        self.viewport_size = viewport_size
        self.capture_screenshots = capture_screenshots
        self.screenshot_dir = screenshot_dir

        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None

    async def __aenter__(self):
        """Async context manager entry."""
        await self._launch()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self._close()

    async def _launch(self) -> None:
        """Launch browser."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)
        self._context = await self._browser.new_context(
            viewport={"width": self.viewport_size[0], "height": self.viewport_size[1]}
        )

    async def _close(self) -> None:
        """Close browser."""
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if hasattr(self, "_playwright"):
            await self._playwright.stop()

    async def crawl(self, urls: list[str]) -> CrawlResult:
        """
        Crawl multiple URLs.

        Args:
            urls: List of URLs to crawl

        Returns:
            CrawlResult with all page results
        """
        if not self._browser:
            await self._launch()

        pages = []
        start_time = time.time()

        for url in urls:
            result = await self._crawl_page(url)
            pages.append(result)

        duration = time.time() - start_time

        return CrawlResult(
            pages=pages,
            total_pages=len(pages),
            duration=duration,
            base_url=urls[0] if urls else "",
        )

    async def _crawl_page(self, url: str) -> PageResult:
        """Crawl a single page and capture console messages."""
        page = await self._context.new_page()
        console_messages = []
        screenshot_path = None
        error = None
        load_time = 0.0

        try:
            # Listen to console messages
            def handle_console(msg):
                console_messages.append(ConsoleMessage(
                    type=msg.type,
                    text=msg.text,
                    location=msg.location.get("url", ""),
                ))

            page.on("console", handle_console)

            # Track page errors
            page.on("pageerror", lambda exc: console_messages.append(ConsoleMessage(
                type="error",
                text=f"Uncaught error: {exc}",
            )))

            # Navigate and time
            start = time.time()
            await page.goto(url, wait_until="networkidle", timeout=30000)
            load_time = time.time() - start

            # Wait for any delayed console messages
            await page.wait_for_timeout(self.wait_time * 1000)

            # Get title
            title = await page.title()

            # Screenshot on error
            if self.capture_screenshots:
                has_error = any(m.type == "error" for m in console_messages)
                if has_error:
                    from pathlib import Path
                    import os
                    os.makedirs(self.screenshot_dir, exist_ok=True)
                    safe_name = re.sub(r'[^\w\-.]', '_', url)
                    screenshot_path = os.path.join(
                        self.screenshot_dir,
                        f"{safe_name}_{datetime.now().strftime('%H%M%S')}.png"
                    )
                    await page.screenshot(path=screenshot_path)

        except Exception as e:
            error = str(e)
        finally:
            await page.close()

        # Extract path from URL
        parsed = urlparse(url)
        path = parsed.path or "/"

        return PageResult(
            url=url,
            path=path,
            title=title,
            console_messages=console_messages,
            screenshot_path=screenshot_path,
            error=error,
            load_time=load_time,
        )


def discover_routes(
    base_url: str,
    router_type: str = "react",
    base_path: str = "",
) -> list[str]:
    """
    Discover routes based on router type.

    Args:
        base_url: Base URL of the application
        router_type: Type of router ('react', 'vue', 'next', 'vite')
        base_path: Base path prefix (e.g., '/admin')

    Returns:
        List of URL paths to scan
    """
    # Common routes that most SPAs have
    common_routes = [
        "",
        "/",
        "/dashboard",
        "/home",
        "/login",
        "/about",
        "/404",
    ]

    # Framework-specific common routes
    if router_type == "react":
        common_routes.extend([
            "/admin",
            "/users",
            "/settings",
            "/profile",
        ])
    elif router_type == "vue":
        common_routes.extend([
            "/index",
            "/main",
            "/system",
        ])

    # Build full URLs
    base = base_url.rstrip("/")
    if base_path:
        base_path = base_path.strip("/")

    urls = []
    for route in common_routes:
        if base_path:
            path = f"{base}/{base_path}/{route.lstrip('/')}"
        else:
            path = f"{base}/{route.lstrip('/')}"
        urls.append(path.rstrip("/"))

    # Remove duplicates while preserving order
    seen = set()
    unique = []
    for url in urls:
        if url not in seen:
            seen.add(url)
            unique.append(url)

    return unique

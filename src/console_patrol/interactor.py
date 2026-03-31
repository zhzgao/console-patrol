"""Interactive page testing - click, type, navigate elements."""

from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Literal

from playwright.async_api import Page, Locator

from .detector import ConsoleMessage


@dataclass
class InteractionStep:
    """A single interaction step."""
    action: str          # 'click', 'fill', 'select', 'navigate', 'wait'
    selector: str        # CSS selector or path
    value: Optional[str] = None
    label: Optional[str] = None
    page_url: str = ""
    timestamp: float = 0.0
    console_messages: list[ConsoleMessage] = field(default_factory=list)
    error: Optional[str] = None


@dataclass
class InteractionResult:
    """Result of a single interaction."""
    step: InteractionStep
    success: bool
    error_message: Optional[str] = None
    new_url: Optional[str] = None


class PageInteractor:
    """
    Simulates user interactions on a page and captures console errors.

    Can click buttons/links, fill forms, select options, and wait for
    network requests to complete.
    """

    # Priority selectors for clickable elements (most specific first)
    CLICK_SELECTORS = [
        # Primary action buttons
        'button[type="submit"]',
        'button:has-text("提交")',
        'button:has-text("保存")',
        'button:has-text("确认")',
        'button:has-text("添加")',
        'button:has-text("查询")',
        'button:has-text("搜索")',
        'button:has-text("登录")',
        'button:has-text("报工")',
        'button:has-text("开工")',
        'button:has-text("暂停")',
        'button:has-text("点检")',
        'button:has-text("质检")',
        'button:has-text("入库")',
        'button:has-text("出库")',
        'button:has-text("详情")',
        'button:has-text("查看")',
        'button:has-text("新增")',
        'button:has-text("重置")',
        'button:has-text("导出")',
        # Ant Design icon buttons (aria-label on inner span, not button itself)
        '[aria-label="eye"]',
        '[aria-label="edit"]',
        '[aria-label="delete"]',
        '[aria-label="plus"]',
        '[aria-label="close"]',
        '[aria-label="check"]',
        '[aria-label="search"]',
        '[aria-label="reload"]',
        '[aria-label="download"]',
        '[aria-label="upload"]',
        '[aria-label="setting"]',
        '[aria-label="down"]',
        '[aria-label="up"]',
        '[aria-label="arrow-right"]',
        # Generic buttons (last resort)
        'button:not([disabled])',
        'a[href]:not([href^="#"]):not([href^="javascript"])',
        '[role="button"]:not([aria-disabled="true"])',
        '[tabindex="0"]',
    ]

    # Form input selectors
    INPUT_SELECTORS = [
        'input:not([disabled]):not([type="hidden"])',
        'textarea:not([disabled])',
        'select:not([disabled])',
    ]

    def __init__(
        self,
        page: Page,
        wait_time: float = 1.5,
        max_clicks_per_page: int = 20,
        capture_console: bool = True,
    ):
        """
        Initialize interactor.

        Args:
            page: Playwright page instance
            wait_time: Seconds to wait after each interaction
            max_clicks_per_page: Maximum clicks to attempt per page
            capture_console: Whether to capture console messages during interactions
        """
        self.page = page
        self.wait_time = wait_time
        self.max_clicks_per_page = max_clicks_per_page
        self.capture_console = capture_console
        self._console_messages: list[ConsoleMessage] = []
        self._visited_urls: set[str] = set()
        self._steps: list[InteractionStep] = []

    def _setup_console_listener(self) -> None:
        """Set up console message listener."""
        if not self.capture_console:
            return

        self._console_messages = []

        def handle_console(msg):
            self._console_messages.append(ConsoleMessage(
                type=msg.type,
                text=msg.text,
                location=msg.location.get("url", ""),
            ))

        self.page.on("console", handle_console)

        self.page.on("pageerror", lambda exc: self._console_messages.append(
            ConsoleMessage(
                type="error",
                text=f"Uncaught error: {exc}",
            )
        ))

    async def interact_page(self) -> list[InteractionStep]:
        """
        Interact with all discoverable elements on the current page.

        Clicks buttons, fills inputs, follows links - capturing console errors
        at each step.

        Returns:
            List of interaction steps with results
        """
        self._setup_console_listener()
        self._visited_urls = {self.page.url}
        self._steps = []
        clicked_count = 0

        for selector in self.CLICK_SELECTORS:
            if clicked_count >= self.max_clicks_per_page:
                break

            try:
                locators = await self._find_all(selector)
                for locator in locators:
                    if clicked_count >= self.max_clicks_per_page:
                        break

                    step = await self._try_click(locator, selector)
                    self._steps.append(step)

                    if step.success:
                        clicked_count += 1
                        # Check if URL changed (navigation)
                        await self.page.wait_for_timeout(self.wait_time * 1000)

            except Exception:
                continue

        # Try filling forms
        await self._try_fill_forms()

        return self._steps

    async def _find_all(self, selector: str) -> list[Locator]:
        """Find all matching locators."""
        try:
            count = await self.page.locator(selector).count()
            return [self.page.locator(selector).nth(i) for i in range(count)]
        except Exception:
            return []

    async def _try_click(self, locator: Locator, selector: str) -> InteractionStep:
        """Try to click an element and capture console messages."""
        step = InteractionStep(
            action="click",
            selector=selector,
            page_url=self.page.url,
            timestamp=time.time(),
        )

        try:
            # Get label text - try multiple sources
            try:
                step.label = await locator.inner_text()
                step.label = step.label[:50].strip() if step.label else None
            except Exception:
                pass
            # Fallback: use aria-label (common for Ant Design icon buttons)
            if not step.label:
                try:
                    step.label = await locator.get_attribute("aria-label")
                except Exception:
                    pass
            # Fallback: use inner aria-label of child elements (tooltip case)
            if not step.label:
                try:
                    child = locator.locator("[aria-label]").first
                    if await child.count() > 0:
                        step.label = await child.get_attribute("aria-label")
                except Exception:
                    pass

            # Capture console state before click
            msg_count_before = len(self._console_messages)
            url_before = self.page.url

            # Scroll into view and click
            await locator.scroll_into_view_if_needed()
            # Use force=True for icon buttons that may have zero size in headless
            await locator.click(timeout=3000, force=True)

            # Wait for potential console errors
            await self.page.wait_for_timeout(self.wait_time * 1000)

            # Capture messages during this step
            step.console_messages = self._console_messages[msg_count_before:]

            # Check if navigation happened
            if self.page.url != url_before and self.page.url not in self._visited_urls:
                self._visited_urls.add(self.page.url)
                step.new_url = self.page.url

            step.success = True

        except Exception as e:
            step.success = False
            step.error = str(e)[:100]

        return step

    async def _try_fill_forms(self) -> None:
        """Try to fill common form inputs with test values."""
        test_values = {
            'input[type="text"]': "测试",
            'input[type="number"]': "100",
            'input[placeholder*="名称"]': "测试名称",
            'input[placeholder*="编号"]': "TEST-001",
            'input[placeholder*="工号"]': "E001",
            'input[placeholder*="搜索"]': "测试",
            'textarea': "这是测试内容",
        }

        for selector, test_value in test_values.items():
            try:
                locators = await self._find_all(selector)
                for locator in locators[:1]:  # Fill at most 1 per type
                    try:
                        await locator.scroll_into_view_if_needed()
                        await locator.fill(test_value, timeout=1000)
                        await self.page.wait_for_timeout(0.5)
                    except Exception:
                        pass
            except Exception:
                pass

    async def click_button(self, selector: str, timeout: float = 5000) -> InteractionStep:
        """
        Click a specific button by selector.

        Args:
            selector: CSS selector
            timeout: Click timeout in ms

        Returns:
            InteractionStep with result
        """
        step = InteractionStep(
            action="click",
            selector=selector,
            page_url=self.page.url,
            timestamp=time.time(),
        )

        try:
            msg_count_before = len(self._console_messages)
            locator = self.page.locator(selector)
            await locator.scroll_into_view_if_needed()
            await locator.click(timeout=int(timeout), force=True)
            await self.page.wait_for_timeout(self.wait_time * 1000)
            step.console_messages = self._console_messages[msg_count_before:]
            step.success = True
        except Exception as e:
            step.success = False
            step.error = str(e)[:100]

        return step

    async def fill_and_submit(
        self,
        input_selector: str,
        value: str,
        submit_selector: Optional[str] = None,
    ) -> list[InteractionStep]:
        """
        Fill an input and optionally submit.

        Args:
            input_selector: Selector for the input field
            value: Value to fill
            submit_selector: Optional submit button selector

        Returns:
            List of interaction steps
        """
        steps = []

        # Fill
        step1 = InteractionStep(
            action="fill",
            selector=input_selector,
            value=value,
            page_url=self.page.url,
            timestamp=time.time(),
        )
        try:
            await self.page.locator(input_selector).fill(value, timeout=3000)
            await self.page.wait_for_timeout(0.5)
            step1.success = True
        except Exception as e:
            step1.success = False
            step1.error = str(e)[:100]
        steps.append(step1)

        # Submit if specified
        if submit_selector:
            step2 = await self.click_button(submit_selector)
            steps.append(step2)

        return steps

    async def select_option(
        self,
        selector: str,
        value: str,
    ) -> InteractionStep:
        """Select an option from a <select> element."""
        step = InteractionStep(
            action="select",
            selector=selector,
            value=value,
            page_url=self.page.url,
            timestamp=time.time(),
        )

        try:
            msg_count_before = len(self._console_messages)
            await self.page.select_option(selector, value, timeout=3000)
            await self.page.wait_for_timeout(self.wait_time * 1000)
            step.console_messages = self._console_messages[msg_count_before:]
            step.success = True
        except Exception as e:
            step.success = False
            step.error = str(e)[:100]

        return step

    async def navigate_to(self, url: str, wait_until: str = "networkidle") -> InteractionStep:
        """Navigate to a URL."""
        step = InteractionStep(
            action="navigate",
            selector=url,
            page_url=self.page.url,
            timestamp=time.time(),
        )

        try:
            msg_count_before = len(self._console_messages)
            await self.page.goto(url, wait_until=wait_until, timeout=30000)
            await self.page.wait_for_timeout(self.wait_time * 1000)
            step.console_messages = self._console_messages[msg_count_before:]
            step.success = True
            step.new_url = self.page.url
        except Exception as e:
            step.success = False
            step.error = str(e)[:100]

        return step

    def get_all_messages(self) -> list[ConsoleMessage]:
        """Get all captured console messages."""
        return self._console_messages

    def get_error_messages(self) -> list[ConsoleMessage]:
        """Get only error-level console messages."""
        return [m for m in self._console_messages if m.type == "error"]

    def get_warning_messages(self) -> list[ConsoleMessage]:
        """Get only warning-level console messages."""
        return [m for m in self._console_messages if m.type == "warn"]


# ─── Predefined Workflows ────────────────────────────────────────────────────

class MESWorkflow:
    """Predefined workflows for MES Demo application testing."""

    @staticmethod
    async def floor_login_and_workflow(page: Page) -> list[InteractionStep]:
        """
        Test floor terminal login + basic operations.

        Workflow:
        1. Login with test employee ID
        2. Check dashboard
        3. Navigate to production
        4. Attempt to start/pause work order
        """
        interactor = PageInteractor(page, wait_time=1.5, max_clicks_per_page=15)
        interactor._setup_console_listener()
        all_steps = []

        # Step 1: Login
        steps = await interactor.fill_and_submit(
            'input[placeholder*="工号"]',
            "E001",
            'button:has-text("登录")',
        )
        all_steps.extend(steps)

        # Wait for dashboard
        await page.wait_for_timeout(2000)

        # Step 2: Try clicking main action buttons
        for btn_text in ["开工", "暂停", "报工", "点检", "质检"]:
            try:
                step = await interactor.click_button(f'button:has-text("{btn_text}")')
                all_steps.append(step)
                await page.wait_for_timeout(1000)
            except Exception:
                pass

        return all_steps

    @staticmethod
    async def office_menu_walkthrough(page: Page) -> list[InteractionStep]:
        """
        Walk through office pages by clicking menu items.

        Clicks all visible menu items and captures console errors.
        """
        interactor = PageInteractor(page, wait_time=1.5, max_clicks_per_page=30)
        steps = await interactor.interact_page()
        return steps

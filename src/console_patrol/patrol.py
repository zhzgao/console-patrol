"""Main ConsolePatrol orchestration."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Optional

from .crawler import PageCrawler, CrawlResult, discover_routes
from .detector import ConsoleDetector, DetectedIssue
from .framework import FrameworkDetector, FrameworkInfo, RouterType
from .reporter import Reporter, Report, PageSummary, Issue


@dataclass
class PatrolResult:
    """Result of a ConsolePatrol scan."""
    report: Report
    issues: list[DetectedIssue]
    crawl_result: CrawlResult
    framework_info: Optional[FrameworkInfo] = None


class ConsolePatrol:
    """
    Main ConsolePatrol orchestrator.

    Example:
        >>> patrol = ConsolePatrol()
        >>> result = patrol.scan("http://localhost:3000")
        >>> for issue in result.issues:
        ...     print(f"[{issue.severity.value}] {issue.rule_id}")
    """

    def __init__(
        self,
        wait_time: float = 2.0,
        capture_screenshots: bool = False,
        screenshot_dir: str = "./screenshots",
        output_dir: str = "./reports",
        frameworks: Optional[list[str]] = None,
    ):
        """
        Initialize ConsolePatrol.

        Args:
            wait_time: Seconds to wait after page load for console messages
            capture_screenshots: Whether to capture screenshots on errors
            screenshot_dir: Directory for screenshots
            output_dir: Directory for reports
            frameworks: List of frameworks to enable rules for
        """
        self.wait_time = wait_time
        self.capture_screenshots = capture_screenshots
        self.screenshot_dir = screenshot_dir
        self.output_dir = output_dir
        self.frameworks = frameworks

        self.detector = ConsoleDetector(frameworks=frameworks)
        self.reporter = Reporter(output_dir=output_dir)

    async def scan_async(
        self,
        url: str,
        routes: Optional[list[str]] = None,
        router_type: Optional[str] = None,
        base_path: str = "",
        detect_framework: bool = True,
        auto_discover: bool = False,
    ) -> PatrolResult:
        """
        Async scan of URLs.

        Args:
            url: Base URL to scan
            routes: Specific routes to scan (auto-discovered if None)
            router_type: Router type for auto-discovery
            base_path: Base path prefix
            detect_framework: Whether to detect framework first
            auto_discover: Whether to auto-discover routes

        Returns:
            PatrolResult with full scan data
        """
        framework_info = None

        # Framework detection
        if detect_framework:
            detector = FrameworkDetector()
            framework_info = await detector.detect(url)
            self.frameworks = FrameworkDetector.suggest_frameworks(framework_info)
            self.detector = ConsoleDetector(frameworks=self.frameworks)

        # Route discovery
        if routes is None:
            if auto_discover and router_type:
                routes = discover_routes(url, router_type, base_path)
            else:
                routes = [url]

        # Crawl pages
        async with PageCrawler(
            wait_time=self.wait_time,
            capture_screenshots=self.capture_screenshots,
            screenshot_dir=self.screenshot_dir,
        ) as crawler:
            crawl_result = await crawler.crawl(routes)

        # Detect issues
        all_issues = []
        pages = []

        for page_result in crawl_result.pages:
            page_issues = self.detector.detect(page_result.console_messages)

            for issue in page_issues:
                issue.page = page_result.url
                all_issues.append(issue)

            p0_count = sum(1 for i in page_issues if i.severity.value == "P0")
            p1_count = sum(1 for i in page_issues if i.severity.value == "P1")
            p2_count = sum(1 for i in page_issues if i.severity.value == "P2")

            pages.append(PageSummary(
                url=page_result.url,
                path=page_result.path,
                issue_count=len(page_issues),
                issues=[
                    Issue(
                        rule_id=i.rule_id,
                        rule_name=i.rule_name,
                        severity=i.severity.value,
                        message=i.message,
                        suggestion=i.suggestion,
                        framework=i.framework,
                        location=i.location,
                        page=i.page,
                        raw_text=i.raw_text,
                        documentation=i.documentation,
                    )
                    for i in page_issues
                ],
                error_count=p0_count,
                warn_count=p1_count + p2_count,
            ))

        # Build report
        total_p0 = sum(1 for i in all_issues if i.severity.value == "P0")
        total_p1 = sum(1 for i in all_issues if i.severity.value == "P1")
        total_p2 = sum(1 for i in all_issues if i.severity.value == "P2")

        report = Report(
            base_url=url,
            total_pages=len(routes),
            pages=pages,
            total_issues=len(all_issues),
            p0_count=total_p0,
            p1_count=total_p1,
            p2_count=total_p2,
            duration=crawl_result.duration,
            frameworks_detected=self.frameworks or [],
        )

        return PatrolResult(
            report=report,
            issues=all_issues,
            crawl_result=crawl_result,
            framework_info=framework_info,
        )

    def scan(
        self,
        url: str,
        routes: Optional[list[str]] = None,
        router_type: Optional[str] = None,
        base_path: str = "",
        detect_framework: bool = True,
        auto_discover: bool = False,
    ) -> PatrolResult:
        """
        Sync scan of URLs (runs async version).

        See scan_async for full documentation.
        """
        return asyncio.run(self.scan_async(
            url=url,
            routes=routes,
            router_type=router_type,
            base_path=base_path,
            detect_framework=detect_framework,
            auto_discover=auto_discover,
        ))

    def scan_and_report(
        self,
        url: str,
        routes: Optional[list[str]] = None,
        router_type: Optional[str] = None,
        base_path: str = "",
        formats: Optional[list[str]] = None,
        output_filename: Optional[str] = None,
    ) -> dict:
        """
        Scan and generate reports.

        Args:
            url: Base URL to scan
            routes: Specific routes to scan
            router_type: Router type for auto-discovery
            base_path: Base path prefix
            formats: Report formats ('json', 'markdown')
            output_filename: Base filename for reports

        Returns:
            Dict with report paths and issues
        """
        result = self.scan(
            url=url,
            routes=routes,
            router_type=router_type,
            base_path=base_path,
        )

        reports = self.reporter.generate(result.report, formats=formats or ["json", "markdown"])

        return {
            "reports": reports,
            "issues": result.issues,
            "summary": {
                "total_issues": result.report.total_issues,
                "p0": result.report.p0_count,
                "p1": result.report.p1_count,
                "p2": result.report.p2_count,
            },
        }

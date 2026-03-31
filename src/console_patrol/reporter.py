"""Report generation in JSON and Markdown formats."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

from .detector import DetectedIssue, Severity


@dataclass
class Issue:
    """Simplified issue for serialization."""
    rule_id: str
    rule_name: str
    severity: str
    message: str
    suggestion: str
    framework: Optional[str]
    location: Optional[str]
    page: str
    raw_text: str
    documentation: Optional[str]


@dataclass
class PageSummary:
    """Summary for a single page."""
    url: str
    path: str
    issue_count: int
    issues: list[Issue]
    error_count: int
    warn_count: int


@dataclass
class Report:
    """Full scan report."""
    version: str = "0.1.0"
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    base_url: str = ""
    total_pages: int = 0
    pages: list[PageSummary] = field(default_factory=list)
    total_issues: int = 0
    p0_count: int = 0
    p1_count: int = 0
    p2_count: int = 0
    duration: float = 0.0
    frameworks_detected: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "timestamp": self.timestamp,
            "base_url": self.base_url,
            "total_pages": self.total_pages,
            "pages": [p.__dict__ for p in self.pages],
            "summary": {
                "total_issues": self.total_issues,
                "p0_count": self.p0_count,
                "p1_count": self.p1_count,
                "p2_count": self.p2_count,
            },
            "duration_seconds": self.duration,
            "frameworks_detected": self.frameworks_detected,
        }


class Reporter:
    """Generates reports in various formats."""

    def __init__(self, output_dir: str = "./reports"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate_json(self, report: Report, filename: Optional[str] = None) -> str:
        """
        Generate JSON report.

        Args:
            report: Report data
            filename: Output filename (auto-generated if None)

        Returns:
            Path to generated file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}.json"

        path = os.path.join(self.output_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report.to_dict(), f, indent=2, ensure_ascii=False)

        return path

    def generate_markdown(self, report: Report, filename: Optional[str] = None) -> str:
        """
        Generate Markdown report.

        Args:
            report: Report data
            filename: Output filename (auto-generated if None)

        Returns:
            Path to generated file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}.md"

        path = os.path.join(self.output_dir, filename)

        lines = [
            "# ConsolePatrol Scan Report",
            "",
            f"**Timestamp:** {report.timestamp}",
            f"**Base URL:** {report.base_url}",
            f"**Pages Scanned:** {report.total_pages}",
            f"**Duration:** {report.duration:.2f}s",
            f"**Frameworks Detected:** {', '.join(report.frameworks_detected) or 'Unknown'}",
            "",
            "## Summary",
            "",
            "| Severity | Count |",
            "|----------|-------|",
            f"| P0 (Fatal) | {report.p0_count} |",
            f"| P1 (Warning) | {report.p1_count} |",
            f"| P2 (Hint) | {report.p2_count} |",
            f"| **Total** | **{report.total_issues} |",
            "",
        ]

        # Pages with issues
        pages_with_issues = [p for p in report.pages if p.issue_count > 0]
        if pages_with_issues:
            lines.extend([
                "## Pages with Issues",
                "",
            ])
            for page in pages_with_issues:
                lines.append(f"### {page.path}")
                lines.append(f"- URL: {page.url}")
                lines.append(f"- Issues: {page.issue_count} ({page.error_count} errors, {page.warn_count} warnings)")
                lines.append("")

                for issue in page.issues:
                    severity_icon = {
                        "P0": "🔴",
                        "P1": "🟡",
                        "P2": "🔵",
                    }.get(issue.severity, "⚪")

                    lines.append(f"{severity_icon} **{issue.severity}** `{issue.rule_id}`")
                    lines.append(f"> {issue.message}")
                    if issue.location:
                        lines.append(f"> Location: `{issue.location}`")
                    lines.append(f"> **Suggestion:** {issue.suggestion}")
                    if issue.documentation:
                        lines.append(f"> [Docs]({issue.documentation})")
                    lines.append("")
        else:
            lines.extend([
                "## ✅ No Issues Found",
                "",
                "All scanned pages are clean!",
                "",
            ])

        lines.extend([
            "---",
            "*Generated by ConsolePatrol*",
        ])

        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        return path

    def generate(self, report: Report, formats: list[str] = None) -> dict[str, str]:
        """
        Generate report in multiple formats.

        Args:
            report: Report data
            formats: List of formats ('json', 'markdown') - defaults to both

        Returns:
            Dict mapping format to file path
        """
        if formats is None:
            formats = ["json", "markdown"]

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results = {}

        if "json" in formats:
            results["json"] = self.generate_json(report, f"report_{timestamp}.json")

        if "markdown" in formats:
            results["markdown"] = self.generate_markdown(report, f"report_{timestamp}.md")

        return results

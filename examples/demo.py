#!/usr/bin/env python3
"""Demo: Using ConsolePatrol programmatically."""

import asyncio
from console_patrol import ConsolePatrol


async def main():
    """Demo scan against a local web app."""
    patrol = ConsolePatrol(
        wait_time=2.0,
        capture_screenshots=False,
        output_dir="./demo_reports",
    )

    print("🔍 Starting ConsolePatrol scan...")

    result = await patrol.scan_async(
        url="http://localhost:3000",
        routes=[
            "http://localhost:3000/",
            "http://localhost:3000/dashboard",
            "http://localhost:3000/quality/records",
        ],
        detect_framework=True,
    )

    print(f"\n📊 Scan complete!")
    print(f"   Pages scanned: {result.report.total_pages}")
    print(f"   Duration: {result.report.duration:.2f}s")
    print(f"   Frameworks: {', '.join(result.report.frameworks_detected)}")

    print(f"\n📋 Issues found: {result.report.total_issues}")
    print(f"   🔴 P0 (Fatal):   {result.report.p0_count}")
    print(f"   🟡 P1 (Warning): {result.report.p1_count}")
    print(f"   🔵 P2 (Hint):    {result.report.p2_count}")

    # Detailed issues
    if result.issues:
        print("\n" + "=" * 60)
        print("DETAILED ISSUES")
        print("=" * 60)

        for issue in result.issues:
            print(f"\n[{issue.severity.value}] {issue.rule_id}")
            print(f"  Message: {issue.message}")
            print(f"  Suggestion: {issue.suggestion}")
            if issue.documentation:
                print(f"  Docs: {issue.documentation}")

    # Generate reports
    reports = patrol.reporter.generate(result.report, formats=["json", "markdown"])
    print(f"\n📁 Reports saved:")
    for fmt, path in reports.items():
        print(f"   • {fmt.upper()}: {path}")


if __name__ == "__main__":
    asyncio.run(main())

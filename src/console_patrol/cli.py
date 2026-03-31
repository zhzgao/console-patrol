"""ConsolePatrol CLI entry point."""

from __future__ import annotations

import asyncio
import sys
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import print as rprint

from . import __version__
from .patrol import ConsolePatrol
from .crawler import discover_routes
from .framework import RouterType
from .interactor import PageInteractor, MESWorkflow
from .detector import ConsoleDetector

app = typer.Typer(
    name="console-patrol",
    help="AI-First Console Error & Warning Detector",
    add_completion=False,
)
console = Console()


def version_callback(version: bool):
    """Print version and exit."""
    if version:
        console.print(f"[blue]ConsolePatrol[/blue] v{__version__}")
        raise typer.Exit()


@app.command()
def scan(
    url: str = typer.Argument(..., help="Base URL to scan (e.g., http://localhost:3000)"),
    routes: Optional[str] = typer.Option(
        None, "--routes", "-r", help="Comma-separated list of routes (e.g., /,/about,/contact)"
    ),
    router_type: Optional[str] = typer.Option(
        None, "--router-type", "-t", help="Router type: react, vue, next, vite"
    ),
    base_path: str = typer.Option("", "--base-path", "-b", help="Base path prefix (e.g., /admin)"),
    frameworks: Optional[str] = typer.Option(
        None, "--frameworks", "-f", help="Frameworks to enable: antd,react,element (comma-separated)"
    ),
    auto_discover: bool = typer.Option(
        False, "--auto-discover", "-d", help="Auto-discover routes based on router type"
    ),
    wait_time: float = typer.Option(2.0, "--wait", "-w", help="Seconds to wait after page load"),
    screenshots: bool = typer.Option(False, "--screenshot", "-s", help="Capture screenshots on errors"),
    output_dir: str = typer.Option("./reports", "--output", "-o", help="Output directory for reports"),
    format: str = typer.Option("all", "--format", help="Output format: json, markdown, all"),
    severity: str = typer.Option(
        "P1", "--severity", help="Minimum severity to report: P0, P1, P2"
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose output"),
):
    """
    Scan a web application for console errors and warnings.

    Example:

        console-patrol scan http://localhost:3000 --router-type react --auto-discover
    """
    # Parse routes
    route_list = None
    if routes:
        base = url.rstrip("/")
        route_list = [f"{base}/{r.lstrip('/')}" for r in routes.split(",")]

    # Parse frameworks
    framework_list = None
    if frameworks:
        framework_list = [f.strip() for f in frameworks.split(",")]

    # Validate router type
    router_type_enum = None
    if router_type:
        try:
            router_type_enum = router_type.lower()
        except ValueError:
            console.print(f"[yellow]Warning:[/yellow] Unknown router type '{router_type}'")
            console.print("Available: react, vue, next, vite")

    # Initialize ConsolePatrol
    patrol = ConsolePatrol(
        wait_time=wait_time,
        capture_screenshots=screenshots,
        output_dir=output_dir,
        frameworks=framework_list,
    )

    # Print scan info
    console.print(Panel.fit(
        f"[bold cyan]ConsolePatrol Scan[/bold cyan]\n"
        f"URL: {url}\n"
        f"Routes: {len(route_list) if route_list else 'auto' if auto_discover else 'single'}\n"
        f"Frameworks: {', '.join(framework_list) if framework_list else 'auto-detect'}",
        border_style="blue",
    ))

    # Run scan
    try:
        result = asyncio.run(patrol.scan_async(
            url=url,
            routes=route_list,
            router_type=router_type_enum,
            base_path=base_path,
            auto_discover=auto_discover,
        ))
    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(1)

    # Filter by severity
    severity_filter = {"P0": 0, "P1": 1, "P2": 2}.get(severity, 1)
    severity_order = {"P0": 0, "P1": 1, "P2": 2}

    filtered_issues = [
        i for i in result.issues
        if severity_order.get(i.severity.value, 99) <= severity_filter
    ]

    # Print summary
    console.print()
    summary_table = Table(title="Summary", show_header=False, box=None)
    summary_table.add_column("Key", style="cyan")
    summary_table.add_column("Value", style="white")

    summary_table.add_row("Pages Scanned", str(result.report.total_pages))
    summary_table.add_row("Duration", f"{result.report.duration:.2f}s")
    summary_table.add_row("P0 (Fatal)", f"[red]{result.report.p0_count}[/red]")
    summary_table.add_row("P1 (Warning)", f"[yellow]{result.report.p1_count}[/yellow]")
    summary_table.add_row("P2 (Hint)", f"[blue]{result.report.p2_count}[/blue]")
    summary_table.add_row("Total Issues", f"[bold]{result.report.total_issues}[/bold]")

    if result.framework_info:
        summary_table.add_row("Framework Detected", result.framework_info.ui_framework or "Unknown")

    console.print(summary_table)

    # Print issues
    if filtered_issues:
        console.print()
        issues_table = Table(title="Detected Issues", show_header=True)
        issues_table.add_column("Severity", style="bold", width=8)
        issues_table.add_column("Rule ID", style="white", width=25)
        issues_table.add_column("Message", style="white")
        issues_table.add_column("Page", style="dim", width=30)

        for issue in sorted(filtered_issues, key=lambda x: severity_order.get(x.severity.value, 99)):
            severity_color = {
                "P0": "red",
                "P1": "yellow",
                "P2": "blue",
            }.get(issue.severity.value, "white")

            issues_table.add_row(
                f"[{severity_color}]{issue.severity.value}[/{severity_color}]",
                issue.rule_id,
                issue.message[:60] + "..." if len(issue.message) > 60 else issue.message,
                issue.page or "-",
            )

        console.print(issues_table)

        # Print suggestions for P0/P1
        p_issues = [i for i in filtered_issues if i.severity.value in ("P0", "P1")]
        if p_issues:
            console.print()
            console.print("[bold]Suggested Fixes:[/bold]")
            for issue in p_issues[:5]:  # Top 5
                console.print(f"\n[yellow]{issue.rule_id}:[/yellow] {issue.suggestion}")
                if issue.documentation:
                    console.print(f"  [dim]Docs:[/dim] {issue.documentation}")

    else:
        console.print()
        console.print(Panel.fit(
            "[bold green]✅ No issues detected![/bold green]",
            border_style="green",
        ))

    # Generate reports
    if format in ("all", "json"):
        json_path = patrol.reporter.generate_json(result.report)
        console.print(f"\n[dim]JSON report:[/dim] {json_path}")

    if format in ("all", "markdown"):
        md_path = patrol.reporter.generate_markdown(result.report)
        console.print(f"[dim]Markdown report:[/dim] {md_path}")

    # Screenshot notice
    if screenshots and any(p.screenshot_path for p in result.crawl_result.pages):
        console.print(f"\n[dim]Screenshots saved to:[/dim] {patrol.screenshot_dir}/")

    # Exit code
    if result.report.p0_count > 0:
        sys.exit(2)  # Fatal issues
    elif result.report.p1_count > 0:
        sys.exit(1)  # Warnings
    else:
        sys.exit(0)


@app.command()
def interact(
    url: str = typer.Argument(..., help="Base URL to interact with"),
    workflow: Optional[str] = typer.Option(
        None, "--workflow", "-w",
        help="Predefined workflow: mes-floor, mes-office (auto if not specified)"
    ),
    login: Optional[str] = typer.Option(
        None, "--login", "-l",
        help="Login selector:value pairs (e.g., 'input#username:test,button:Login')"
    ),
    wait_time: float = typer.Option(1.5, "--wait", help="Seconds to wait after each interaction"),
    max_clicks: int = typer.Option(20, "--max-clicks", help="Maximum clicks per page"),
    output_dir: str = typer.Option("./reports", "--output", "-o"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
):
    """
    Interactively test a web application by simulating user clicks and form inputs.

    Captures console errors at every interaction step - much deeper than passive scanning.

    Example:

        console-patrol interact http://localhost:3000 --workflow mes-floor
        console-patrol interact http://localhost:3000 --login "input#username:admin,button:Login"
    """
    import asyncio
    from playwright.async_api import async_playwright

    console.print(Panel.fit(
        f"[bold cyan]ConsolePatrol Interactive Scan[/bold cyan]\n"
        f"URL: {url}\n"
        f"Workflow: {workflow or 'auto-click'}"
        f"{f' | Login: provided' if login else ''}",
        border_style="blue",
    ))

    all_issues = []
    all_steps = []
    duration = 0.0

    try:
        async def _run():
            nonlocal all_issues, all_steps, duration
            import time
            start = time.time()

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(viewport={"width": 1920, "height": 1080})
                page = await context.new_page()

                interactor = PageInteractor(page, wait_time=wait_time, max_clicks_per_page=max_clicks)

                if workflow == "mes-floor":
                    console.print("[cyan]Running MES Floor Terminal workflow...</cyan>")
                    steps = await MESWorkflow.floor_login_and_workflow(page)
                elif workflow == "mes-office":
                    console.print("[cyan]Running MES Office workflow...</cyan>")
                    steps = await MESWorkflow.office_menu_walkthrough(page)
                else:
                    console.print("[cyan]Running auto-click interaction...</cyan>")
                    steps = await interactor.interact_page()

                all_steps = steps
                duration = time.time() - start

                # Detect issues from all captured messages
                detector = ConsoleDetector()
                all_messages = interactor.get_all_messages()

                for step in steps:
                    page_issues = detector.detect(step.console_messages)
                    for issue in page_issues:
                        issue.page = step.page_url
                        issue.raw_text = step.console_messages[0].text if step.console_messages else ""
                        all_issues.append(issue)

                await browser.close()

        asyncio.run(_run())

    except Exception as e:
        console.print(f"[red]Error:[/red] {e}")
        sys.exit(1)

    # Print results
    console.print()
    error_steps = [s for s in all_steps if not s.success and s.error]
    steps_with_issues = [s for s in all_steps if s.console_messages]

    summary_table = Table(title="Summary", show_header=False, box=None)
    summary_table.add_column("Key", style="cyan")
    summary_table.add_column("Value", style="white")
    summary_table.add_row("Total Steps", str(len(all_steps)))
    summary_table.add_row("Duration", f"{duration:.2f}s")
    summary_table.add_row("Steps with Errors", f"[red]{len(error_steps)}[/red]")
    summary_table.add_row("Steps with Console", f"[yellow]{len(steps_with_issues)}[/yellow]")
    console.print(summary_table)

    # Print issue summary
    if all_issues:
        console.print()
        p0 = [i for i in all_issues if i.severity.value == "P0"]
        p1 = [i for i in all_issues if i.severity.value == "P1"]
        p2 = [i for i in all_issues if i.severity.value == "P2"]

        if p0:
            console.print(f"[red]🚨 P0 Fatal: {len(p0)}[/red]")
        if p1:
            console.print(f"[yellow]⚠️  P1 Warning: {len(p1)}[/yellow]")
        if p2:
            console.print(f"[blue]💡 P2 Hint: {len(p2)}[/blue]")

        issues_table = Table(title="Detected Issues", show_header=True)
        issues_table.add_column("Severity", style="bold", width=8)
        issues_table.add_column("Rule ID", style="white", width=28)
        issues_table.add_column("Message", style="white")
        issues_table.add_column("Page", style="dim", width=30)

        for issue in sorted(all_issues, key=lambda x: ({"P0": 0, "P1": 1, "P2": 2}.get(x.severity.value, 9))):
            severity_color = {"P0": "red", "P1": "yellow", "P2": "blue"}.get(issue.severity.value, "white")
            msg_short = issue.message[:50] + "..." if len(issue.message) > 50 else issue.message
            issues_table.add_row(
                f"[{severity_color}]{issue.severity.value}[/{severity_color}]",
                issue.rule_id,
                msg_short,
                issue.page or "-",
            )

        console.print(issues_table)

        # Show raw console messages that weren't caught by rules
        uncaught = []
        caught_texts = {i.raw_text for i in all_issues}
        for step in steps_with_issues:
            for msg in step.console_messages:
                if msg.type in ("error", "warn") and msg.text not in caught_texts:
                    uncaught.append((step, msg))

        if uncaught and verbose:
            console.print()
            console.print("[bold]Uncaught Console Messages:[/bold]")
            for step, msg in uncaught[:10]:
                console.print(f"  [{msg.type.upper()}] on {step.page_url}")
                console.print(f"    {msg.text[:100]}")

    else:
        console.print(Panel.fit(
            "[bold green]✅ No console issues detected![/bold green]",
            border_style="green",
        ))

    # Exit code
    has_p0 = any(i.severity.value == "P0" for i in all_issues)
    sys.exit(2 if has_p0 else (1 if all_issues else 0))


@app.command()
def routes(
    url: str = typer.Argument(..., help="Base URL"),
    router_type: str = typer.Option("react", "--router-type", "-t", help="Router type"),
    base_path: str = typer.Option("", "--base-path", "-b", help="Base path prefix"),
):
    """
    Preview discovered routes for a URL.

    Example:

        console-patrol routes http://localhost:3000 --router-type react
    """
    discovered = discover_routes(url, router_type, base_path)

    console.print(Panel.fit(
        f"[bold cyan]Discovered Routes[/bold cyan]\n"
        f"Base: {url}\n"
        f"Router: {router_type}\n"
        f"Total: {len(discovered)} routes",
        border_style="blue",
    ))

    for route in discovered:
        console.print(f"  • {route}")


def main():
    """Main entry point."""
    app()


if __name__ == "__main__":
    main()

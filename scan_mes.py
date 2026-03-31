"""MES Demo interactive scan using console-patrol."""
import asyncio
import sys
import time
from console_patrol import PageInteractor, MESWorkflow, ConsoleDetector

# MES Demo base URL
BASE_URL = "http://localhost:60008"

# All pages to scan (office + floor)
PAGES = [
    # Office pages
    f"{BASE_URL}/office/dashboard",
    f"{BASE_URL}/office/production/dispatch",
    f"{BASE_URL}/office/quality/inspection",
    f"{BASE_URL}/office/quality/records",
    f"{BASE_URL}/office/equipment",
    f"{BASE_URL}/office/warehouse",
    f"{BASE_URL}/office/reports",
    f"{BASE_URL}/office/system",
    # Floor pages
    f"{BASE_URL}/floor/login",
    f"{BASE_URL}/floor/dashboard",
    f"{BASE_URL}/floor/production",
    f"{BASE_URL}/floor/report",
    f"{BASE_URL}/floor/quality",
    f"{BASE_URL}/floor/equipment",
    f"{BASE_URL}/floor/warehouse",
    f"{BASE_URL}/floor/mine",
    # Screen
    f"{BASE_URL}/screen/overview",
]


async def scan_page(page, url: str, detector: ConsoleDetector) -> list:
    """Scan a single page with interactions."""
    interactor = PageInteractor(page, wait_time=1.5, max_clicks_per_page=15)
    interactor._setup_console_listener()

    steps = []
    try:
        step = await interactor.navigate_to(url)
        steps.append(step)

        # Interact with page
        page_steps = await interactor.interact_page()
        steps.extend(page_steps)

        # Detect issues from all captured messages
        all_messages = interactor.get_all_messages()
        issues = detector.detect(all_messages)

        for issue in issues:
            issue.page = url

        return steps, issues, all_messages

    except Exception as e:
        print(f"  [ERROR] Failed to scan {url}: {e}")
        return [], [], []


async def main():
    print("=" * 70)
    print("MES Demo Interactive Scan - console-patrol")
    print("=" * 70)
    print(f"Base URL: {BASE_URL}")
    print(f"Pages: {len(PAGES)}")
    print()

    from playwright.async_api import async_playwright

    detector = ConsoleDetector()
    all_issues = []
    all_messages = []
    total_steps = 0
    total_errors = 0
    total_warns = 0

    start_time = time.time()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})

        for url in PAGES:
            page = await context.new_page()
            print(f"Scanning: {url}")

            steps, issues, messages = await scan_page(page, url, detector)

            all_issues.extend(issues)
            all_messages.extend(messages)
            total_steps += len(steps)
            page_errors = sum(1 for m in messages if m.type == "error")
            page_warns = sum(1 for m in messages if m.type == "warn")
            total_errors += page_errors
            total_warns += page_warns

            if issues:
                for issue in issues:
                    print(f"  [{issue.severity.value}] {issue.rule_id}: {issue.message[:60]}")
            elif page_errors:
                print(f"  [RAW ERROR] {page_errors} error(s)")
            elif page_warns:
                print(f"  [RAW WARN] {page_warns} warning(s)")
            else:
                print(f"  ✅ Clean ({len(steps)} steps)")

            await page.close()

        await browser.close()

    duration = time.time() - start_time

    # Summary
    print()
    print("=" * 70)
    print("SCAN SUMMARY")
    print("=" * 70)
    print(f"Pages scanned: {len(PAGES)}")
    print(f"Total interaction steps: {total_steps}")
    print(f"Duration: {duration:.1f}s")
    print(f"Console errors: {total_errors}")
    print(f"Console warnings: {total_warns}")

    p0 = [i for i in all_issues if i.severity.value == "P0"]
    p1 = [i for i in all_issues if i.severity.value == "P1"]
    p2 = [i for i in all_issues if i.severity.value == "P2"]

    print(f"\nDetected Issues: {len(all_issues)}")
    print(f"  P0 (Fatal): {len(p0)}")
    print(f"  P1 (Warning): {len(p1)}")
    print(f"  P2 (Hint): {len(p2)}")

    if all_issues:
        print()
        print("=" * 70)
        print("ISSUES DETAIL")
        print("=" * 70)

        for issue in sorted(all_issues, key=lambda x: ({"P0": 0, "P1": 1, "P2": 2}.get(x.severity.value, 9))):
            print(f"\n[{issue.severity.value}] {issue.rule_id}")
            print(f"  Page: {issue.page}")
            print(f"  Message: {issue.message}")
            print(f"  Raw: {issue.raw_text[:100] if issue.raw_text else 'N/A'}")
            print(f"  Fix: {issue.suggestion}")

        # Uncaught raw errors
        raw_errors = [m for m in all_messages if m.type == "error"]
        if raw_errors:
            print()
            print("=" * 70)
            print(f"UNCAUGHT RAW ERRORS ({len(raw_errors)})")
            print("=" * 70)
            seen = set()
            for msg in raw_errors:
                if msg.text in seen:
                    continue
                seen.add(msg.text)
                print(f"\n  {msg.text[:200]}")
                if msg.location:
                    print(f"  Location: {msg.location[:100]}")

    # Exit code
    if p0:
        sys.exit(2)
    elif all_issues or total_errors:
        sys.exit(1)
    else:
        print()
        print("✅ All pages clean!")
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())

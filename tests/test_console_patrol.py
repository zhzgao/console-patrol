"""Tests for ConsolePatrol core functionality."""

import pytest

from console_patrol.detector import ConsoleDetector, ConsoleMessage
from console_patrol.rules.base import Severity


class TestConsoleDetector:
    """Tests for ConsoleDetector."""

    def setup_method(self):
        """Setup test detector."""
        self.detector = ConsoleDetector(frameworks=["antd", "react"])

    def test_detect_anu_unhooked_warning(self):
        """Test detection of antd useForm unhooked warning."""
        msg = ConsoleMessage(
            type="warn",
            text="Warning: [antd: form] useForm.getFieldValue() ... not been called yet"
        )
        issues = self.detector.detect([msg])

        assert len(issues) == 1
        assert issues[0].rule_id == "antd-useForm-unhooked"
        assert issues[0].severity == Severity.P1

    def test_detect_modal_context_warning(self):
        """Test detection of antd modal context warning."""
        msg = ConsoleMessage(
            type="warn",
            text="[antd: Modal] Static function can not consume context"
        )
        issues = self.detector.detect([msg])

        assert len(issues) == 1
        assert issues[0].rule_id == "antd-modal-context"
        assert issues[0].severity == Severity.P1

    def test_detect_uncaught_error(self):
        """Test detection of uncaught JS errors."""
        msg = ConsoleMessage(
            type="error",
            text="Uncaught TypeError: Cannot read property 'value' of undefined"
        )
        issues = self.detector.detect([msg])

        assert len(issues) == 1
        assert issues[0].rule_id == "react-uncaught-error"
        assert issues[0].severity == Severity.P0

    def test_detect_duplicate_key(self):
        """Test detection of duplicate key warning."""
        msg = ConsoleMessage(
            type="warn",
            text="Warning: Encountered two children with the same key"
        )
        issues = self.detector.detect([msg])

        assert len(issues) == 1
        assert issues[0].rule_id == "antd-table-duplicate-key"
        assert issues[0].severity == Severity.P0

    def test_no_false_positives_on_clean_messages(self):
        """Test that clean messages don't trigger detection."""
        clean_messages = [
            ConsoleMessage(type="log", text="Hello world"),
            ConsoleMessage(type="info", text="Component mounted"),
            ConsoleMessage(type="debug", text="State: {count: 0}"),
        ]
        issues = self.detector.detect(clean_messages)

        assert len(issues) == 0

    def test_framework_filtering(self):
        """Test that frameworks are properly filtered."""
        detector = ConsoleDetector(frameworks=["element"])
        msg = ConsoleMessage(
            type="warn",
            text="Warning: [antd: form] useForm.getFieldValue() ... not been called yet"
        )
        issues = detector.detect([msg])

        # antd rules should be filtered out
        assert len(issues) == 0

    def test_detect_text_shortcut(self):
        """Test detect_text shortcut method."""
        issues = self.detector.detect_text(
            "[antd: Modal] Static function can not consume context"
        )

        assert len(issues) == 1
        assert issues[0].rule_id == "antd-modal-context"


class TestFrameworkDetector:
    """Tests for FrameworkDetector."""

    def test_suggest_frameworks_defaults(self):
        """Test framework suggestion returns defaults."""
        from console_patrol.framework import FrameworkDetector, FrameworkInfo, RouterType

        info = FrameworkInfo(
            router_type=RouterType.UNKNOWN,
            ui_framework=None,
            frontend_framework=None,
        )

        suggestions = FrameworkDetector.suggest_frameworks(info)

        # Should return safe defaults
        assert "react" in suggestions
        assert "antd" in suggestions


class TestRules:
    """Tests for detection rules."""

    def test_all_antd_rules_have_patterns(self):
        """All antd rules should have at least one pattern."""
        from console_patrol.rules.antd import ANTD_RULES

        for rule in ANTD_RULES:
            assert len(rule.patterns) > 0, f"Rule {rule.id} has no patterns"

    def test_all_react_rules_have_patterns(self):
        """All react rules should have at least one pattern."""
        from console_patrol.rules.react import REACT_RULES

        for rule in REACT_RULES:
            assert len(rule.patterns) > 0, f"Rule {rule.id} has no patterns"

    def test_severity_values(self):
        """Test severity enum values."""
        assert Severity.P0.value == "P0"
        assert Severity.P1.value == "P1"
        assert Severity.P2.value == "P2"


class TestReporter:
    """Tests for report generation."""

    def test_report_to_dict(self):
        """Test report serialization."""
        from console_patrol.reporter import Report, PageSummary

        report = Report(
            base_url="http://localhost:3000",
            total_pages=5,
            total_issues=3,
            p0_count=1,
            p1_count=2,
            p2_count=0,
            duration=10.5,
        )

        data = report.to_dict()

        assert data["base_url"] == "http://localhost:3000"
        assert data["total_pages"] == 5
        assert data["summary"]["p0_count"] == 1
        assert data["summary"]["p1_count"] == 2

    def test_generate_json(self, tmp_path):
        """Test JSON report generation."""
        from console_patrol.reporter import Report, Reporter

        reporter = Reporter(output_dir=str(tmp_path))
        report = Report(base_url="http://localhost:3000", total_pages=1)

        path = reporter.generate_json(report, "test_report.json")

        assert path.endswith("test_report.json")
        assert tmp_path.joinpath("test_report.json").exists()


class TestCrawlerRoutes:
    """Tests for route discovery."""

    def test_discover_routes_basic(self):
        """Test basic route discovery."""
        from console_patrol.crawler import discover_routes

        routes = discover_routes("http://localhost:3000", "react", "")

        assert "http://localhost:3000" in routes
        assert "http://localhost:3000/dashboard" in routes

    def test_discover_routes_with_base_path(self):
        """Test route discovery with base path."""
        from console_patrol.crawler import discover_routes

        routes = discover_routes("http://localhost:3000", "react", "/admin")

        assert any("/admin/" in r for r in routes)

    def test_discover_routes_no_duplicates(self):
        """Test that discovered routes have no duplicates."""
        from console_patrol.crawler import discover_routes

        routes = discover_routes("http://localhost:3000", "react", "")

        # Convert to set for comparison (handles trailing slash variations)
        normalized = [r.rstrip("/") for r in routes]
        assert len(normalized) == len(set(normalized))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

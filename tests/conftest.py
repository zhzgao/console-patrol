"""Test fixtures and configuration."""

import pytest


@pytest.fixture
def sample_console_messages():
    """Sample console messages for testing."""
    from console_patrol.detector import ConsoleMessage

    return [
        ConsoleMessage(type="log", text="Application started"),
        ConsoleMessage(type="info", text="User logged in: admin"),
        ConsoleMessage(
            type="warn",
            text="[antd: Modal] Static function can not consume context"
        ),
        ConsoleMessage(
            type="error",
            text="Uncaught TypeError: Cannot read property 'value' of null"
        ),
    ]


@pytest.fixture
def antd_warning_messages():
    """Sample antd warning messages."""
    from console_patrol.detector import ConsoleMessage

    return [
        ConsoleMessage(
            type="warn",
            text="Warning: [antd: form] useForm.getFieldValue() ... not been called yet"
        ),
        ConsoleMessage(
            type="warn",
            text="[antd: Modal] Static function can not consume context"
        ),
        ConsoleMessage(
            type="warn",
            text="[antd: Tree] missing follow keys: '*'"
        ),
    ]

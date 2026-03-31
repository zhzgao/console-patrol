"""
ConsolePatrol - AI-First Console Error & Warning Detector
"""

__version__ = "0.1.0"
__author__ = "zhzgao"

from .detector import ConsoleDetector
from .crawler import PageCrawler
from .framework import FrameworkDetector, RouterType
from .reporter import Report, Issue, Severity
from .patrol import ConsolePatrol
from .interactor import PageInteractor, MESWorkflow

__all__ = [
    "ConsoleDetector",
    "PageCrawler",
    "FrameworkDetector",
    "RouterType",
    "Report",
    "Issue",
    "Severity",
    "ConsolePatrol",
    "PageInteractor",
    "MESWorkflow",
]

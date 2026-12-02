"""Public API for scan orchestration and scope management."""

from core.event_manager import EventManager
from core.scanner_engine import (
    ModuleResult,
    ScanContext,
    ScannerEngine,
    ScanRequest,
    ScanResult,
)
from core.scope_manager import ScanMode, ScanScope, ScopeManager
from core.task_manager import TaskManager

__all__ = [
    "EventManager",
    "ScanMode",
    "ScanScope",
    "ScopeManager",
    "TaskManager",
    "ScannerEngine",
    "ScanRequest",
    "ScanContext",
    "ScanResult",
    "ModuleResult",
]


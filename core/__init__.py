"""Public API for scan orchestration and scope management."""

from core.event_manager import EventManager
from core.scope_manager import ScanMode, ScanScope, ScopeManager
from core.task_manager import TaskManager

from core.scanner_engine import (
    ScannerEngine,
    ScanRequest,
    ScanContext,
    ScanResult,
    ModuleResult,
)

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


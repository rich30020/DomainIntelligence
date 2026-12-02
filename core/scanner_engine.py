"""Core orchestration engine for Domain Intelligence.

This module defines the request, execution context, per-module result, and final
scan result data structures. It also provides the engine that validates a scan's
scope, runs the selected analysis modules, isolates module failures, supports
cooperative cancellation, and emits lifecycle events for the graphical interface.
"""

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import Event
from typing import Any, Protocol, runtime_checkable
from uuid import uuid4

from core.domain_names import is_valid_domain, require_domain
from core.event_manager import EventManager
from core.scope_manager import ScanScope, ScopeManager

logger = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass
class ScanRequest:
    """Describe one scan, including its authorization scope and selected modules."""

    domain: str
    scope: ScanScope
    selected_modules: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ScanContext:
    """Share scan identity and caller-provided metadata with analysis modules."""

    scan_id: str
    domain: str
    scope: ScanScope
    started_at: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ModuleResult:
    """Capture one module execution outcome without failing the whole scan."""

    module_name: str
    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    completed_at: str = field(default_factory=_now)


@dataclass
class ScanResult:
    """Aggregate scan status, timestamps, and ordered module results."""

    scan_id: str
    domain: str
    status: str  # running, completed, cancelled or failed
    results: list[ModuleResult] = field(default_factory=list)
    started_at: str | None = None
    completed_at: str | None = None
    # Human-readable reason when ``status`` is "failed" (invalid domain, scope, ...).
    error: str | None = None


@runtime_checkable
class AnalysisModule(Protocol):
    """Interface every analysis module implements.

    ``run`` returns JSON-serializable data (it is stored in the database and
    exported) and should check ``cancellation_event`` during long operations.
    Modules that contact the target directly set ``requires_active = True``.
    """

    name: str

    def run(self, context: ScanContext, cancellation_event: Event) -> dict[str, Any]: ...


class ScannerEngine:
    """Coordinate validation, scope enforcement, module execution, and events.

    Modules are registered by name and invoked independently. A module-level
    exception is recorded in its result so later modules can still run. Modules
    that require active checks are skipped unless the domain is explicitly
    included in the authorization scope.
    """

    def __init__(self, event_manager: EventManager | None = None) -> None:
        self.events = event_manager or EventManager()
        self.scope_manager = ScopeManager()
        self.modules: dict[str, AnalysisModule] = {}

    def register_module(self, module: AnalysisModule) -> None:
        """Register a module exposing a unique ``name`` and callable ``run``."""
        if not isinstance(getattr(module, "name", None), str):
            raise ValueError("Il modulo deve avere un attributo name.")
        if not callable(getattr(module, "run", None)):
            raise ValueError("Il modulo deve implementare run().")
        self.modules[module.name] = module

    @staticmethod
    def validate_domain(domain: object) -> bool:
        """Return whether the value is a syntactically valid domain name."""
        return is_valid_domain(domain)

    def run_scan(self, request: ScanRequest, cancellation_event: Event | None = None) -> ScanResult:
        """Execute requested modules and return the complete scan outcome.

        Cancellation is cooperative: the engine checks the event between
        modules, while each long-running module should also check it internally.
        """
        cancellation_event = cancellation_event or Event()
        scan_id = str(uuid4())
        result = ScanResult(
            scan_id=scan_id, domain=request.domain, status="running", started_at=_now()
        )

        try:
            context = self._prepare(request, scan_id, result.started_at or _now())
        except (ValueError, PermissionError) as exc:
            logger.warning("Scan %s rejected: %s", scan_id, exc)
            return self._fail(result, exc)

        logger.info("Scan %s started for %s", scan_id, context.domain)
        self.events.emit("scan_started", {"scan_id": scan_id, "domain": context.domain})

        cancelled = False
        try:
            # An empty selection means all registered modules; otherwise keep
            # the user's requested order for predictable output and progress.
            for module_name in request.selected_modules or list(self.modules):
                if cancellation_event.is_set():
                    cancelled = True
                    break
                module_result = self._run_module(module_name, context, cancellation_event)
                if module_result is None:
                    cancelled = True
                    break
                result.results.append(module_result)
        except Exception as exc:
            # Safety net: event listeners and modules are isolated, so reaching
            # this point means a bug in the engine itself.
            logger.exception("Scan %s aborted by an unexpected error", scan_id)
            return self._fail(result, exc)

        result.status = "cancelled" if cancelled else "completed"
        result.completed_at = _now()
        logger.info("Scan %s %s", scan_id, result.status)
        self.events.emit("scan_completed", {"scan_id": scan_id, "status": result.status})
        return result

    def _prepare(self, request: ScanRequest, scan_id: str, started_at: str) -> ScanContext:
        """Validate the domain and the scope; this is the authorization gate."""
        # Normalize once (IDNA, lowercase, no trailing dot) so validation,
        # scope checks and modules all see exactly the same hostname.
        domain = require_domain(request.domain)
        if request.scope.root_domain != domain:
            raise PermissionError("Il dominio richiesto non corrisponde al dominio autorizzato.")
        if not self.scope_manager.validate_scope(request.scope):
            raise PermissionError("Ambito di analisi non valido.")
        return ScanContext(
            scan_id=scan_id,
            domain=domain,
            scope=request.scope,
            started_at=started_at,
            metadata=request.metadata,
        )

    def _run_module(
        self, module_name: str, context: ScanContext, cancellation_event: Event
    ) -> ModuleResult | None:
        """Run one module; return ``None`` when it finished after a cancellation."""
        module = self.modules.get(module_name)
        if module is None:
            return ModuleResult(module_name, success=False, error="Modulo non registrato.")

        self.events.emit("module_started", {"scan_id": context.scan_id, "module": module_name})

        # Passive checks are the default. Active modules must declare this
        # requirement and pass the explicit, exact-host authorization check.
        if getattr(module, "requires_active", False) and not self.scope_manager.is_active_allowed(
            context.domain, context.scope
        ):
            module_result = ModuleResult(
                module_name, success=False, error="Verifica attiva non autorizzata."
            )
        else:
            # Isolate failures per module: a failed source or parser is recorded
            # without discarding the results of the other modules.
            try:
                data = module.run(context, cancellation_event)
            except Exception as exc:
                logger.exception("Module %s failed in scan %s", module_name, context.scan_id)
                module_result = ModuleResult(module_name, success=False, error=str(exc))
            else:
                if cancellation_event.is_set():
                    return None
                module_result = ModuleResult(module_name, success=True, data=data or {})

        self.events.emit(
            "module_completed",
            {
                "scan_id": context.scan_id,
                "module": module_name,
                "success": module_result.success,
            },
        )
        return module_result

    def _fail(self, result: ScanResult, exc: BaseException) -> ScanResult:
        result.status = "failed"
        result.error = str(exc)
        result.completed_at = _now()
        self.events.emit("scan_error", {"scan_id": result.scan_id, "error": str(exc)})
        return result

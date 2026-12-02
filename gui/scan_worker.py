"""Qt worker that runs a scan without blocking the GUI event loop."""

from collections.abc import Iterable
from threading import Event
from typing import Any

from PySide6.QtCore import QObject, Signal, Slot

from core import ScanMode, ScanRequest, ScanScope


class ScanWorker(QObject):
    """Run one scan in a QThread and report its outcome through Qt signals.

    The worker contains no widget logic. Keeping scan execution separate from
    the main thread allows the interface to remain responsive during analysis.
    Progress is forwarded from the engine's event bus: ``module_started`` and
    ``module_finished`` are emitted from the worker thread and delivered to the
    GUI thread by Qt's queued connections.
    """

    completed = Signal(object)
    failed = Signal(str)
    finished = Signal()

    module_started = Signal(str)
    module_finished = Signal(str, bool)

    def __init__(
        self,
        scanner_engine: Any,
        domain: str,
        selected_modules: Iterable[str],
        image_path: str | None = None,
        comparison_image_path: str | None = None,
        cancellation_event: Event | None = None,
    ) -> None:
        """Store scan inputs and create a cooperative cancellation token."""
        super().__init__()
        self.scanner_engine = scanner_engine
        self.domain = domain
        self.selected_modules = list(selected_modules or [])
        self.image_path = image_path
        self.comparison_image_path = comparison_image_path
        self.cancellation_event = cancellation_event or Event()
        self._scan_id: str | None = None

    def cancel(self) -> None:
        """Ask the engine to stop after the module currently running."""
        self.cancellation_event.set()

    @Slot()
    def run(self) -> None:
        """Build a passive request, execute it, and always emit ``finished``.

        The final signal lets the owning window release worker/thread references
        even when request construction or scan execution raises an exception.
        """
        events = getattr(self.scanner_engine, "events", None)
        subscriptions = {
            "scan_started": self._on_scan_started,
            "module_started": self._on_module_started,
            "module_completed": self._on_module_completed,
        }
        try:
            if self.cancellation_event.is_set():
                raise RuntimeError("Scansione annullata prima dell'avvio.")

            if events is not None:
                for name, callback in subscriptions.items():
                    events.subscribe(name, callback)

            # GUI-triggered scans use passive scope by default. Modules that
            # require active checks are therefore rejected by the engine.
            scope = ScanScope(
                root_domain=self.domain,
                mode=ScanMode.PASSIVE,
            )
            # Pass optional image paths as metadata so analysis modules do not
            # need dependencies on GUI widgets or file-picker controls.
            metadata = {}
            if self.image_path:
                metadata["image_path"] = self.image_path
            if self.comparison_image_path:
                metadata["comparison_image_path"] = self.comparison_image_path

            request = ScanRequest(
                domain=self.domain,
                scope=scope,
                selected_modules=self.selected_modules,
                metadata=metadata,
            )
            result = self.scanner_engine.run_scan(
                request,
                cancellation_event=self.cancellation_event,
            )
            self.completed.emit(result)
        except Exception as exc:
            self.failed.emit(f"{type(exc).__name__}: {exc}")
        finally:
            if events is not None:
                for name, callback in subscriptions.items():
                    events.unsubscribe(name, callback)
            # Always notify the QThread owner, on both success and failure.
            self.finished.emit()

    # The engine is shared with scheduled scans: only events belonging to the
    # scan started by this worker are forwarded.
    def _on_scan_started(self, payload: dict[str, Any] | None) -> None:
        if self._scan_id is None:
            self._scan_id = (payload or {}).get("scan_id")

    def _on_module_started(self, payload: dict[str, Any] | None) -> None:
        payload = payload or {}
        if payload.get("scan_id") == self._scan_id:
            self.module_started.emit(str(payload.get("module", "")))

    def _on_module_completed(self, payload: dict[str, Any] | None) -> None:
        payload = payload or {}
        if payload.get("scan_id") == self._scan_id:
            self.module_finished.emit(
                str(payload.get("module", "")), bool(payload.get("success", False))
            )

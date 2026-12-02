"""Tests: Scanner engine, scope rules and module progress events."""

from core import (
    ScanMode,
    ScannerEngine,
    ScanRequest,
    ScanScope,
)


class TestModule:
    name = "test_module"

    def run(self, context, cancellation_event):

        return {
            "domain": context.domain,
            "message": "Modulo eseguito correttamente",
            "scan_id": context.scan_id,
        }


def test_scanner_engine():
    engine = ScannerEngine()

    engine.register_module(TestModule())

    scope = ScanScope(root_domain="example.com", mode=ScanMode.PASSIVE)

    request = ScanRequest(domain="example.com", scope=scope)

    result = engine.run_scan(request)

    assert result.status == "completed"
    assert len(result.results) == 1
    assert result.results[0].success is True


def test_invalid_domain():
    engine = ScannerEngine()

    scope = ScanScope(root_domain="invalid_domain", mode=ScanMode.PASSIVE)

    request = ScanRequest(domain="invalid_domain", scope=scope)

    result = engine.run_scan(request)

    assert result.status == "failed"
    assert result.error == "Il dominio inserito non è valido."


def test_scanner_engine_reports_module_progress_events():
    """Each executed module emits a start and a completion event with the scan ID."""

    engine = ScannerEngine()
    engine.register_module(TestModule())
    received = []
    for name in ("scan_started", "module_started", "module_completed"):
        engine.events.subscribe(name, lambda payload, name=name: received.append((name, payload)))

    scope = ScanScope(root_domain="example.com", mode=ScanMode.PASSIVE)
    result = engine.run_scan(ScanRequest(domain="example.com", scope=scope))

    assert [name for name, _ in received] == ["scan_started", "module_started", "module_completed"]
    assert {payload["scan_id"] for _, payload in received} == {result.scan_id}
    assert result.error is None

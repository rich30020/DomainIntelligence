"""test worker lifecycle.

This file contains test helpers or manual checks for the Domain Intelligence
application. It is kept separate from the production application startup.
"""

from threading import Event

from gui.scan_worker import ScanWorker


class FakeEngine:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.received_event = None

    def run_scan(self, request, cancellation_event=None):
        self.received_event = cancellation_event
        if self.error:
            raise self.error
        return self.result


def test_worker_emits_result_and_finished():
    """Verify expected behavior for worker emits result and finished.
    Arrange the inputs, execute the operation, and assert its observable result.
    """
    result = object()
    engine = FakeEngine(result=result)
    worker = ScanWorker(engine, "example.com", ["domain_scanner"])
    completed, finished = [], []
    worker.completed.connect(completed.append)
    worker.finished.connect(lambda: finished.append(True))
    worker.run()
    assert completed == [result]
    assert finished == [True]
    assert engine.received_event is not None


def test_worker_emits_readable_error_and_finished():
    """Verify expected behavior for worker emits readable error and finished.
    Arrange the inputs, execute the operation, and assert its observable result.
    """
    engine = FakeEngine(error=ValueError("errore simulato"))
    worker = ScanWorker(engine, "example.com", ["domain_scanner"])
    failed, finished = [], []
    worker.failed.connect(failed.append)
    worker.finished.connect(lambda: finished.append(True))
    worker.run()
    assert failed and "ValueError" in failed[0]
    assert "errore simulato" in failed[0]
    assert finished == [True]


def test_worker_respects_pre_cancelled_event():
    """Verify expected behavior for worker respects pre cancelled event.
    Arrange the inputs, execute the operation, and assert its observable result.
    """
    event = Event()
    event.set()
    engine = FakeEngine(result=object())
    worker = ScanWorker(
        engine,
        "example.com",
        ["domain_scanner"],
        cancellation_event=event,
    )
    failed = []
    worker.failed.connect(failed.append)
    worker.run()
    assert failed
    assert "annullata" in failed[0]
    assert engine.received_event is None


def test_worker_forwards_progress_only_for_its_own_scan():
    from core import EventManager

    class EventEngine:
        def __init__(self):
            self.events = EventManager()

        def run_scan(self, request, cancellation_event=None):
            self.events.emit("scan_started", {"scan_id": "mine"})
            self.events.emit("module_started", {"scan_id": "other", "module": "x"})
            self.events.emit("module_started", {"scan_id": "mine", "module": "domain_scanner"})
            self.events.emit(
                "module_completed",
                {"scan_id": "mine", "module": "domain_scanner", "success": True},
            )
            return object()

    engine = EventEngine()
    worker = ScanWorker(engine, "example.com", ["domain_scanner"])
    started, finished = [], []
    worker.module_started.connect(started.append)
    worker.module_finished.connect(lambda name, ok: finished.append((name, ok)))
    worker.run()
    assert started == ["domain_scanner"]
    assert finished == [("domain_scanner", True)]
    # Subscriptions are removed when the scan ends.
    assert not engine.events._listeners["module_started"]

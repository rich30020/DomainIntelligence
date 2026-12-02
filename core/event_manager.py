"""Thread-safe in-process event subscription and dispatch."""

import logging
from collections import defaultdict
from collections.abc import Callable
from threading import RLock
from typing import Any

logger = logging.getLogger(__name__)

Listener = Callable[[Any], None]


class EventManager:
    """Publish named events to registered callbacks.

    The listener list is copied under the lock, then callbacks run outside it.
    This prevents application code from holding internal synchronization and
    allows one failing listener to be isolated from the remaining listeners.
    """

    def __init__(self) -> None:
        self._listeners: defaultdict[str, list[Listener]] = defaultdict(list)
        self._lock = RLock()

    def subscribe(self, event_name: str, callback: Listener) -> None:
        """Register ``callback`` once for the given event name."""
        with self._lock:
            if callback not in self._listeners[event_name]:
                self._listeners[event_name].append(callback)

    def unsubscribe(self, event_name: str, callback: Listener) -> None:
        """Remove ``callback`` from the named event, if registered."""
        with self._lock:
            if callback in self._listeners[event_name]:
                self._listeners[event_name].remove(callback)

    def emit(self, event_name: str, data: Any = None) -> None:
        """Dispatch event data to a snapshot of the current listeners."""
        with self._lock:
            listeners = list(self._listeners[event_name])

        # Invoke callbacks outside the lock; listeners may subscribe or
        # unsubscribe while an event is being handled.
        for callback in listeners:
            try:
                callback(data)
            except Exception:
                # A faulty listener must not stop delivery to the others or
                # break the scan that emitted the event, but it must be visible.
                logger.exception("Listener %r for event %r failed", callback, event_name)

    def clear(self) -> None:
        """Remove every registered listener from the event registry."""
        with self._lock:
            self._listeners.clear()
